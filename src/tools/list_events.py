from datetime import datetime
from typing import Optional

import httpx
from icalendar import Calendar

from src.tools.common import (
    ListEventsArgs,
    NextcloudConfig,
    caldav_headers,
    find_calendar_href,
    load_config,
    resolve_credentials,
)
from xml.etree import ElementTree


def parse_ics_events(ics_data: bytes) -> list[dict]:
    """Parse iCalendar data and extract event details."""
    events = []
    try:
        cal = Calendar.from_ical(ics_data.decode("utf-8"))
        for component in cal.walk():
            if component.name == "VEVENT":
                dtstart = component.get("dtstart")
                dtend = component.get("dtend")
                event = {
                    "uid": str(component.get("uid", "")),
                    "summary": str(component.get("summary", "Untitled")),
                    "dtstart": dtstart.dt.isoformat() if dtstart else "",
                    "dtend": dtend.dt.isoformat() if dtend else "",
                    "description": str(component.get("description", "")),
                    "location": str(component.get("location", "")),
                }
                events.append(event)
    except Exception as e:
        raise ValueError(f"Failed to parse calendar data: {e}")
    return events


def list_calendar_events(args: ListEventsArgs) -> list[dict]:
    """List events in a Nextcloud calendar."""
    config = load_config()

    with httpx.Client(timeout=30.0) as client:
        username, app_password = resolve_credentials(config, args.nextcloud_username)
        calendar_href = find_calendar_href(
            client, config, args.calendar_name, username, app_password
        )

        headers = {
            **caldav_headers(username, app_password),
            "Depth": "1",
            "Content-Type": "application/xml; charset=utf-8",
        }

        body = """
        <c:calendar-query xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav">
          <d:prop>
            <d:getetag />
            <c:calendar-data />
          </d:prop>
          <c:filter>
            <c:comp-filter name="VCALENDAR">
              <c:comp-filter name="VEVENT">
              </c:comp-filter>
            </c:comp-filter>
          </c:filter>
        </c:calendar-query>
        """.strip()

        response = client.request("REPORT", calendar_href, headers=headers, content=body)
        response.raise_for_status()

        tree = ElementTree.fromstring(response.text)
        ns = {
            "d": "DAV:",
            "c": "urn:ietf:params:xml:ns:caldav",
        }

        events = []
        for resp in tree.findall("d:response", ns):
            cal_data = resp.find(".//c:calendar-data", ns)
            if cal_data is not None and cal_data.text:
                parsed_events = parse_ics_events(cal_data.text.encode("utf-8"))
                events.extend(parsed_events)

        return events[: args.limit]
