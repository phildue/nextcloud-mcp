import httpx

from src.tools.common import (
    DeleteEventArgs,
    NextcloudConfig,
    caldav_headers,
    ensure_trailing_slash,
    find_calendar_href,
    load_config,
    resolve_credentials,
)


def delete_calendar_event(args: DeleteEventArgs) -> str:
    """Delete a calendar event from Nextcloud."""
    config = load_config()

    with httpx.Client(timeout=30.0) as client:
        username, app_password = resolve_credentials(config, args.nextcloud_username)
        calendar_href = find_calendar_href(
            client, config, args.calendar_name, username, app_password
        )
        calendar_href = ensure_trailing_slash(calendar_href)

        event_url = f"{calendar_href}{args.event_uid}.ics"

        headers = caldav_headers(username, app_password)

        response = client.delete(event_url, headers=headers)
        response.raise_for_status()

    return event_url
