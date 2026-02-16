from datetime import datetime, timedelta, timezone

import pytest

from src.tools.models import CreateEventArgs, ListEventsArgs, DeleteEventArgs
from src.tools.create_event import create_calendar_event
from src.tools.list_events import list_calendar_events
from src.tools.delete_event import delete_calendar_event
from src.tools.common import load_config


def _get_test_username() -> str:
    config = load_config()
    if config.default_username and config.default_app_password:
        return config.default_username
    if config.user_app_passwords:
        return next(iter(config.user_app_passwords.keys()))
    raise RuntimeError("No credentials configured in nextcloud.config.json")


@pytest.mark.integration
def test_create_and_list_calendar_events() -> None:
    try:
        username = _get_test_username()
    except RuntimeError:
        pytest.skip("Nextcloud credentials not set in nextcloud.config.json")
        return

    calendar_name = "Family"
    start_dt = datetime.now(timezone.utc).replace(hour=10, minute=0, second=0, microsecond=0)
    start_dt = start_dt + timedelta(days=1)
    end_dt = start_dt + timedelta(hours=1)
    event_title = "MCP Integration Test"

    # Create event
    create_args = CreateEventArgs(
        nextcloud_username=username,
        calendar_name=calendar_name,
        title=event_title,
        start=start_dt.isoformat(),
        end=end_dt.isoformat(),
        timezone="UTC",
        description="Created by MCP integration test",
        attendees=[],
        all_day=False,
    )

    created_url = create_calendar_event(create_args)
    assert created_url.startswith("http")

    # List events
    list_args = ListEventsArgs(
        nextcloud_username=username,
        calendar_name=calendar_name,
        limit=100,
    )

    events = list_calendar_events(list_args)
    assert len(events) > 0

    print(f"\nFound {len(events)} events in calendar:")
    for event in events:
        dtstart = str(event['dtstart'])
        dtend = str(event['dtend'])
        print(f"  - {event['summary']} ({dtstart} to {dtend})")

    # Verify created event is in the list
    event_titles = [event["summary"] for event in events]
    assert event_title in event_titles, (
        f"Created event '{event_title}' not found in calendar events. "
        f"Found: {event_titles}"
    )

    # Find the UID of the created event
    created_event_uid = None
    for event in events:
        if event["summary"] == event_title:
            created_event_uid = event["uid"]
            break

    assert created_event_uid, "Could not find created event UID"

    # Delete the event
    delete_args = DeleteEventArgs(
        nextcloud_username=username,
        calendar_name=calendar_name,
        event_uid=created_event_uid,
    )

    deleted_url = delete_calendar_event(delete_args)
    assert deleted_url.startswith("http")

    # List events again to verify deletion
    events_after_delete = list_calendar_events(list_args)

    print(f"\nAfter deletion, found {len(events_after_delete)} events in calendar:")
    for event in events_after_delete:
        dtstart = str(event['dtstart'])
        dtend = str(event['dtend'])
        print(f"  - {event['summary']} ({dtstart} to {dtend})")

    # Verify the event is no longer in the list
    remaining_titles = [event["summary"] for event in events_after_delete]
    matching_events = [t for t in remaining_titles if t == event_title and event_titles.count(t) > 1]
    assert created_event_uid not in [e["uid"] for e in events_after_delete], (
        f"Deleted event '{created_event_uid}' still found in calendar"
    )
