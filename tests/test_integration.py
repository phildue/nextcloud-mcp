import os
from datetime import datetime, timedelta, timezone

import pytest

from src.server import CreateEventArgs, create_calendar_event


@pytest.mark.integration
def test_create_calendar_event_integration() -> None:
    if not os.getenv("NEXTCLOUD_URL"):
        pytest.skip("NEXTCLOUD_URL not set")

    calendar_name = "Family"
    start_dt = datetime.now(timezone.utc).replace(hour=10, minute=0, second=0, microsecond=0)
    start_dt = start_dt + timedelta(days=1)
    end_dt = start_dt + timedelta(hours=1)

    args = CreateEventArgs(
        nextcloud_username=os.getenv("TEST_NEXTCLOUD_USERNAME"),
        calendar_name=calendar_name,
        title="MCP Integration Test",
        start=start_dt.isoformat(),
        end=end_dt.isoformat(),
        timezone="UTC",
        description="Created by MCP integration test",
        attendees=[],
        all_day=False,
    )

    result = create_calendar_event(args)
