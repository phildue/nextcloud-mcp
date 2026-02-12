import uuid

import httpx

from src.tools.common import (
    CreateEventArgs,
    NextcloudConfig,
    build_event_ics,
    compute_start_end,
    ensure_trailing_slash,
    find_calendar_href,
    load_config,
    resolve_credentials,
)
from zoneinfo import ZoneInfo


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

        from src.tools.common import caldav_headers

        event_url = f"{calendar_href}{event_uid}.ics"

        headers = {
            **caldav_headers(username, app_password),
            "Content-Type": "text/calendar; charset=utf-8",
        }

        response = client.put(event_url, headers=headers, content=ics_payload)
        response.raise_for_status()

    return event_url
