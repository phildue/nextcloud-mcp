import asyncio
import base64
import json
import os
import uuid
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Iterable
from urllib.parse import urljoin
from zoneinfo import ZoneInfo

import httpx
from icalendar import Calendar, Event, vCalAddress, vText
from mcp import types
from mcp.server import Server
from mcp.server.stdio import stdio_server
from pydantic import BaseModel, Field, model_validator
from xml.etree import ElementTree


@dataclass(frozen=True)
class NextcloudConfig:
    base_url: str
    default_timezone: str
    default_username: str | None
    default_app_password: str | None
    user_app_passwords: dict[str, str]


class CreateEventArgs(BaseModel):
    nextcloud_username: str | None = Field(
        None, description="Nextcloud username (optional when default is set)"
    )
    calendar_name: str = Field(..., description="Display name of the calendar")
    title: str = Field(..., description="Event title")
    start: str = Field(..., description="Start datetime or date (ISO 8601)")
    end: str | None = Field(None, description="End datetime or date (ISO 8601)")
    duration_minutes: int | None = Field(
        None, description="Duration in minutes (timed events)"
    )
    duration_days: int | None = Field(
        None, description="Duration in days (all-day events)"
    )
    timezone: str | None = Field(None, description="IANA timezone name")
    description: str | None = Field(None, description="Event description")
    location: str | None = Field(None, description="Event location")
    attendees: list[str] = Field(default_factory=list, description="Attendee emails")
    all_day: bool = Field(False, description="Treat start/end as all-day dates")

    @model_validator(mode="after")
    def validate_end_or_duration(self) -> "CreateEventArgs":
        if self.end is None and self.duration_minutes is None and self.duration_days is None:
            raise ValueError("Provide either end or duration_minutes/duration_days")

        if self.all_day and self.duration_minutes is not None:
            raise ValueError("duration_minutes is not valid for all-day events")

        if not self.all_day and self.duration_days is not None:
            raise ValueError("duration_days is only valid for all-day events")

        return self


def load_config() -> NextcloudConfig:
    base_url = os.getenv("NEXTCLOUD_URL")
    app_password = os.getenv("NEXTCLOUD_APP_PASSWORD")
    username = os.getenv("NEXTCLOUD_USERNAME")
    default_timezone = os.getenv("DEFAULT_TIMEZONE", "UTC")
    user_passwords_raw = os.getenv("NEXTCLOUD_USER_APP_PASSWORDS", "{}")

    missing = [
        name
        for name, value in [
            ("NEXTCLOUD_URL", base_url),
            ("NEXTCLOUD_USERNAME", username),
            ("NEXTCLOUD_APP_PASSWORD", app_password),
        ]
        if not value
    ]
    if missing and not user_passwords_raw.strip().strip("{}").strip():
        raise RuntimeError(
            "Missing NEXTCLOUD_USERNAME/NEXTCLOUD_APP_PASSWORD and no "
            "NEXTCLOUD_USER_APP_PASSWORDS mapping provided."
        )

    try:
        user_app_passwords = json.loads(user_passwords_raw) if user_passwords_raw else {}
    except json.JSONDecodeError as exc:
        raise RuntimeError("NEXTCLOUD_USER_APP_PASSWORDS must be valid JSON") from exc

    if not isinstance(user_app_passwords, dict):
        raise RuntimeError("NEXTCLOUD_USER_APP_PASSWORDS must be a JSON object")

    assert base_url is not None
    if username is not None and app_password is None:
        raise RuntimeError("NEXTCLOUD_APP_PASSWORD is required when using NEXTCLOUD_USERNAME")

    return NextcloudConfig(
        base_url=base_url.rstrip("/"),
        default_timezone=default_timezone,
        default_username=username,
        default_app_password=app_password,
        user_app_passwords=user_app_passwords,
    )


def normalize_calendar_name(name: str) -> str:
    return " ".join(name.strip().lower().split())


def parse_iso(value: str, tz: ZoneInfo, all_day: bool) -> date | datetime:
    if all_day:
        return date.fromisoformat(value)

    if value.endswith("Z"):
        value = value[:-1] + "+00:00"
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=tz)
    return parsed


def compute_start_end(
    args: CreateEventArgs, tz: ZoneInfo
) -> tuple[date | datetime, date | datetime]:
    start_value = parse_iso(args.start, tz, args.all_day)
    if args.end:
        end_value = parse_iso(args.end, tz, args.all_day)
        return start_value, end_value

    if args.all_day:
        duration = args.duration_days or 1
        if not isinstance(start_value, date) or isinstance(start_value, datetime):
            raise ValueError("Invalid start date for all-day event")
        end_value = date.fromordinal(start_value.toordinal() + duration)
        return start_value, end_value

    if args.duration_minutes is None:
        raise ValueError("duration_minutes is required for timed events without end")
    if not isinstance(start_value, datetime):
        raise ValueError("Invalid start datetime for timed event")
    end_value = start_value + timedelta(minutes=args.duration_minutes)
    return start_value, end_value


def ensure_trailing_slash(value: str) -> str:
    return value if value.endswith("/") else value + "/"


def caldav_headers(username: str, app_password: str) -> dict[str, str]:
    token = base64.b64encode(f"{username}:{app_password}".encode("utf-8")).decode(
        "ascii"
    )
    return {
        "Authorization": f"Basic {token}",
        "User-Agent": "nextcloud-mcp",
    }


def resolve_credentials(
    config: NextcloudConfig, requested_username: str | None
) -> tuple[str, str]:
    if requested_username:
        password = config.user_app_passwords.get(requested_username)
        if not password:
            raise ValueError(
                f"No app password configured for user '{requested_username}'."
            )
        return requested_username, password

    if config.default_username and config.default_app_password:
        return config.default_username, config.default_app_password

    raise ValueError(
        "No default Nextcloud credentials configured. Provide nextcloud_username."
    )


def find_calendar_href(
    client: httpx.Client,
    config: NextcloudConfig,
    calendar_name: str,
    username: str,
    app_password: str,
) -> str:
    calendars_url = f"{config.base_url}/remote.php/dav/calendars/{username}/"
    headers = {
        **caldav_headers(username, app_password),
        "Depth": "1",
        "Content-Type": "application/xml; charset=utf-8",
    }
    body = """
    <d:propfind xmlns:d="DAV:" xmlns:cs="http://calendarserver.org/ns/">
      <d:prop>
        <d:displayname />
        <d:resourcetype />
      </d:prop>
    </d:propfind>
    """.strip()

    response = client.request("PROPFIND", calendars_url, headers=headers, content=body)
    response.raise_for_status()

    tree = ElementTree.fromstring(response.text)
    ns = {"d": "DAV:"}
    target_name = normalize_calendar_name(calendar_name)

    for resp in tree.findall("d:response", ns):
        display = resp.find(".//d:displayname", ns)
        href = resp.find("d:href", ns)
        if display is None or href is None:
            continue
        display_text = display.text or ""
        if normalize_calendar_name(display_text) == target_name:
            href_text = href.text or ""
            return urljoin(config.base_url + "/", href_text)

    raise ValueError(f"Calendar '{calendar_name}' not found for user '{username}'.")


def build_event_ics(
    args: CreateEventArgs,
    tz: ZoneInfo,
    attendees: Iterable[str],
    event_uid: str,
    start_value: date | datetime,
    end_value: date | datetime,
) -> bytes:
    calendar = Calendar()
    calendar.add("prodid", "-//nextcloud-mcp//EN")
    calendar.add("version", "2.0")

    event = Event()
    event.add("uid", event_uid)
    event.add("summary", args.title)
    event.add("dtstart", start_value)
    event.add("dtend", end_value)
    event.add("dtstamp", datetime.now(tz=ZoneInfo("UTC")))

    if args.description:
        event.add("description", args.description)
    if args.location:
        event.add("location", args.location)

    for email in attendees:
        attendee = vCalAddress(f"mailto:{email}")
        attendee.params["ROLE"] = vText("REQ-PARTICIPANT")
        event.add("attendee", attendee, encode=False)

    calendar.add_component(event)
    return calendar.to_ical()


server = Server("nextcloud-mcp")


def create_calendar_event(args: CreateEventArgs) -> str:
    config = load_config()
    timezone_name = args.timezone or config.default_timezone
    tz = ZoneInfo(timezone_name)

    with httpx.Client(timeout=30.0) as client:
        username, app_password = resolve_credentials(config, args.nextcloud_username)
        calendar_href = find_calendar_href(
            client, config, args.calendar_name, username, app_password
        )
        calendar_href = ensure_trailing_slash(calendar_href)

        start_value, end_value = compute_start_end(args, tz)
        event_uid = str(uuid.uuid4())
        ics_payload = build_event_ics(
            args, tz, args.attendees, event_uid, start_value, end_value
        )
        event_url = f"{calendar_href}{event_uid}.ics"

        headers = {
            **caldav_headers(username, app_password),
            "Content-Type": "text/calendar; charset=utf-8",
        }

        response = client.put(event_url, headers=headers, content=ics_payload)
        response.raise_for_status()

    return event_url


@server.list_tools()
async def list_tools() -> list[types.Tool]:
    return [
        types.Tool(
            name="create_calendar_event",
            description="Create a calendar event in Nextcloud.",
            inputSchema=CreateEventArgs.model_json_schema(),
            outputSchema={
                "type": "object",
                "properties": {
                    "event_url": {"type": "string", "description": "Created event URL"}
                },
                "required": ["event_url"],
            },
        )
    ]


@server.call_tool()
async def call_tool(name: str, arguments: dict) -> tuple[list[types.TextContent], dict]:
    if name != "create_calendar_event":
        raise ValueError(f"Unknown tool: {name}")

    args = CreateEventArgs(**arguments)
    event_url = create_calendar_event(args)
    return (
        [types.TextContent(type="text", text=f"Event created: {event_url}")],
        {"event_url": event_url},
    )


async def main() -> None:
    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream)


if __name__ == "__main__":
    asyncio.run(main())
