import respx

from src.tools.common import NextcloudConfig
from src.tools.models import CreateEventArgs
from src.tools.create_event import create_calendar_event


def test_create_calendar_event_requests() -> None:
    config = NextcloudConfig(
        base_url="https://nextcloud.example.com",
        default_timezone="UTC",
        default_username="alice",
        default_app_password="app-password",
        user_app_passwords={},
    )

    args = CreateEventArgs(
        calendar_name="Personal",
        title="Test Event",
        start="2026-02-12T10:00:00+00:00",
        duration_minutes=30,
        timezone="UTC",
    )

    propfind_body = """<?xml version="1.0"?>
<d:multistatus xmlns:d="DAV:">
  <d:response>
    <d:href>/remote.php/dav/calendars/alice/personal/</d:href>
    <d:propstat>
      <d:prop>
        <d:displayname>Personal</d:displayname>
      </d:prop>
    </d:propstat>
  </d:response>
</d:multistatus>
"""

    with respx.mock(base_url="https://nextcloud.example.com") as mock:
        mock.request(
            "PROPFIND", "/remote.php/dav/calendars/alice/"
        ).respond(207, text=propfind_body)

        put_route = mock.route(
          method="PUT",
          url__regex=r"/remote\.php/dav/calendars/alice/personal/.+\.ics$",
        ).respond(201, text="")

        from unittest.mock import patch

        with patch("src.tools.create_event.load_config", return_value=config):
            result = create_calendar_event(args)

        assert result.startswith("https://nextcloud.example.com/")
        assert put_route.called

        request = put_route.calls[0].request
        assert request.headers.get("Content-Type") == "text/calendar; charset=utf-8"
        assert "BEGIN:VCALENDAR" in request.content.decode("utf-8")
        assert "SUMMARY:Test Event" in request.content.decode("utf-8")
