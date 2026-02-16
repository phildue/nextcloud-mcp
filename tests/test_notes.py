# test_notes.py

import pytest
from src.tools.create_note import CreateNoteTool
from src.tools.list_events import ListEventsTool
from src.tools.delete_event import DeleteEventTool
from .common import NextcloudClientStub

def test_create_and_list_notes():
    """Test to create a note and verify it's listed"""
    client = NextcloudClientStub()
    create_tool = CreateNoteTool(client)
    list_tool = ListEventsTool(client)

    # Create a note
    note_title = "Test Note"
    note_content = "This is a test note."
    response = create_tool.create_note(note_title, note_content)

    assert response['success'] is True
    assert 'note_id' in response

    # List notes and find created note
    notes = list_tool.list_events()
    note_ids = [note['id'] for note in notes]
    assert response['note_id'] in note_ids

def test_create_and_delete_note():
    """Test to create and delete a note"""
    client = NextcloudClientStub()
    create_tool = CreateNoteTool(client)
    delete_tool = DeleteEventTool(client)

    # Create a note
    note_title = "Note for Deletion"
    note_content = "This note will be deleted."
    create_response = create_tool.create_note(note_title, note_content)

    assert create_response['success'] is True
    note_id = create_response['note_id']

    # Delete the note
    delete_response = delete_tool.delete_event(note_id)
    assert delete_response['success'] is True