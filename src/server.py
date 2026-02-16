import asyncio

from mcp import types
from mcp.server import Server
from mcp.server.stdio import stdio_server

from src.tools.models import CreateEventArgs, ListEventsArgs, DeleteEventArgs, CreateNoteArgs, DeleteNoteArgs, ListNotesArgs
from src.tools.create_event import create_calendar_event
from src.tools.list_events import list_calendar_events
from src.tools.delete_event import delete_calendar_event
from src.tools.create_note import create_note
from src.tools.delete_note import delete_note
from src.tools.list_notes import list_notes

server = Server("nextcloud-mcp")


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
        ),
        types.Tool(
            name="list_calendar_events",
            description="List events in a Nextcloud calendar.",
            inputSchema=ListEventsArgs.model_json_schema(),
            outputSchema={
                "type": "object",
                "properties": {
                    "events": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "uid": {"type": "string"},
                                "summary": {"type": "string"},
                                "dtstart": {"type": "string"},
                                "dtend": {"type": "string"},
                                "description": {"type": "string"},
                                "location": {"type": "string"},
                            },
                        },
                        "description": "List of calendar events",
                    }
                },
                "required": ["events"],
            },
        ),
        types.Tool(
            name="delete_calendar_event",
            description="Delete a calendar event from Nextcloud.",
            inputSchema=DeleteEventArgs.model_json_schema(),
            outputSchema={
                "type": "object",
                "properties": {
                    "event_url": {"type": "string", "description": "Deleted event URL"}
                },
                "required": ["event_url"],
            },
        ),
        types.Tool(
            name="create_note",
            description="Create a note in Nextcloud.",
            inputSchema=CreateNoteArgs.model_json_schema(),
            outputSchema={
                "type": "object",
                "properties": {
                    "success": {"type": "boolean", "description": "Whether the note was created successfully"},
                    "message": {"type": "string", "description": "Status message"},
                    "note_id": {"type": "integer", "description": "ID of the created note"},
                },
                "required": ["success", "message"],
            },
        ),
        types.Tool(
            name="list_notes",
            description="List notes from Nextcloud.",
            inputSchema=ListNotesArgs.model_json_schema(),
            outputSchema={
                "type": "object",
                "properties": {
                    "notes": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "id": {"type": "integer"},
                                "title": {"type": "string"},
                                "content": {"type": "string"},
                                "category": {"type": "string"},
                                "modified": {"type": "integer"},
                            },
                        },
                        "description": "List of notes",
                    }
                },
                "required": ["notes"],
            },
        ),
        types.Tool(
            name="delete_note",
            description="Delete a note from Nextcloud.",
            inputSchema=DeleteNoteArgs.model_json_schema(),
            outputSchema={
                "type": "object",
                "properties": {
                    "success": {"type": "boolean", "description": "Whether the note was deleted successfully"},
                    "message": {"type": "string", "description": "Status message"},
                },
                "required": ["success", "message"],
            },
        ),
    ]


@server.call_tool()
async def call_tool(name: str, arguments: dict) -> tuple[list[types.TextContent], dict]:
    if name == "create_calendar_event":
        args = CreateEventArgs(**arguments)
        event_url = create_calendar_event(args)
        return (
            [types.TextContent(type="text", text=f"Event created: {event_url}")],
            {"event_url": event_url},
        )
    elif name == "list_calendar_events":
        args = ListEventsArgs(**arguments)
        events = list_calendar_events(args)
        return (
            [
                types.TextContent(
                    type="text", text=f"Found {len(events)} events in calendar"
                )
            ],
            {"events": events},
        )
    elif name == "delete_calendar_event":
        args = DeleteEventArgs(**arguments)
        event_url = delete_calendar_event(args)
        return (
            [types.TextContent(type="text", text=f"Event deleted: {event_url}")],
            {"event_url": event_url},
        )
    elif name == "create_note":
        args = CreateNoteArgs(**arguments)
        result = create_note(args)
        return (
            [types.TextContent(type="text", text=result["message"])],
            result,
        )
    elif name == "list_notes":
        args = ListNotesArgs(**arguments)
        notes = list_notes(args)
        return (
            [
                types.TextContent(
                    type="text", text=f"Found {len(notes)} notes"
                )
            ],
            {"notes": notes},
        )
    elif name == "delete_note":
        args = DeleteNoteArgs(**arguments)
        result = delete_note(args)
        return (
            [types.TextContent(type="text", text=result["message"])],
            result,
        )
    else:
        raise ValueError(f"Unknown tool: {name}")


async def main() -> None:
    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream)


if __name__ == "__main__":
    asyncio.run(main())

