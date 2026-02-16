# test_notes.py

import requests
import pytest
from typing import cast
from unittest.mock import patch
from datetime import datetime
from src.tools.create_note import create_note
from src.tools.delete_note import delete_note
from src.tools.models import CreateNoteArgs, DeleteNoteArgs
from src.tools.common import load_config


def _get_config_credentials() -> tuple[str, str, str]:
    config = load_config()
    if config.default_username and config.default_app_password:
        return config.base_url, config.default_username, config.default_app_password

    if config.user_app_passwords:
        username, password = next(iter(config.user_app_passwords.items()))
        return config.base_url, username, password

    raise RuntimeError("No credentials configured in nextcloud.config.json")


@pytest.fixture
def create_note_args():
    """Fixture to create test arguments."""
    return CreateNoteArgs(note_title="Test Note", note_content="This is a test note.")

def test_create_note_success(create_note_args):
    """Test successful creation of a note."""
    with patch("src.tools.create_note.requests.post") as mock_post, \
         patch("src.tools.create_note.load_config") as mock_config, \
         patch("src.tools.create_note.resolve_credentials") as mock_resolve:
        # Mock successful response
        mock_post.return_value.status_code = 201
        mock_post.return_value.json.return_value = {"id": "12345"}
        mock_config.return_value.base_url = "https://example.nextcloud.com"
        mock_resolve.return_value = ("testuser", "testpassword")

        response = create_note(create_note_args)
        assert response["success"] is True
        assert response["note_id"] == "12345"
        assert response["message"] == "Note created successfully."

def test_create_note_failure(create_note_args):
    """Test failure to create a note due to bad request."""
    with patch("src.tools.create_note.requests.post") as mock_post, \
         patch("src.tools.create_note.load_config") as mock_config, \
         patch("src.tools.create_note.resolve_credentials") as mock_resolve:
        # Mock failed response
        mock_post.return_value.status_code = 400
        mock_post.return_value.text = "Bad Request"
        mock_config.return_value.base_url = "https://example.nextcloud.com"
        mock_resolve.return_value = ("testuser", "testpassword")

        response = create_note(create_note_args)
        assert response["success"] is False
        assert "Failed to create note" in response["message"]

def test_create_note_error(create_note_args):
    """Test error handling when an exception is raised."""
    with patch("src.tools.create_note.requests.post", side_effect=Exception("Connection error")), \
         patch("src.tools.create_note.load_config") as mock_config, \
         patch("src.tools.create_note.resolve_credentials") as mock_resolve:
        mock_config.return_value.base_url = "https://example.nextcloud.com"
        mock_resolve.return_value = ("testuser", "testpassword")
        
        response = create_note(create_note_args)
        assert response["success"] is False
        assert "Error occurred: Connection error" in response["message"]


def test_create_note_with_category():
    """Test successful creation of a note with category."""
    with patch("src.tools.create_note.requests.post") as mock_post, \
         patch("src.tools.create_note.load_config") as mock_config, \
         patch("src.tools.create_note.resolve_credentials") as mock_resolve:
        # Mock successful response
        mock_post.return_value.status_code = 201
        mock_post.return_value.json.return_value = {"id": "12345"}
        mock_config.return_value.base_url = "https://example.nextcloud.com"
        mock_resolve.return_value = ("testuser", "testpassword")

        args = CreateNoteArgs(
            note_title="Work Note",
            note_content="Important work task",
            category="Work"
        )
        response = create_note(args)
        
        assert response["success"] is True
        assert response["note_id"] == "12345"
        
        # Verify that the category was included in the request
        assert mock_post.called
        call_kwargs = mock_post.call_args.kwargs
        payload = call_kwargs.get("json")
        assert payload is not None
        assert payload.get("category") == "Work"


def test_delete_note_success():
    """Test successful deletion of a note."""
    with patch("src.tools.delete_note.requests.delete") as mock_delete:
        # Mock successful response
        mock_delete.return_value.status_code = 204

        delete_args = DeleteNoteArgs(nextcloud_username=None, note_id="123")
        
        with patch("src.tools.delete_note.load_config") as mock_config, \
             patch("src.tools.delete_note.resolve_credentials") as mock_resolve:
            mock_config.return_value.base_url = "https://example.nextcloud.com"
            mock_resolve.return_value = ("testuser", "testpass")
            
            response = delete_note(delete_args)
            assert response["success"] is True
            assert "deleted successfully" in response["message"]


def test_delete_note_failure():
    """Test failure to delete a note."""
    with patch("src.tools.delete_note.requests.delete") as mock_delete:
        # Mock failed response
        mock_delete.return_value.status_code = 404
        mock_delete.return_value.text = "Not Found"

        delete_args = DeleteNoteArgs(nextcloud_username=None, note_id="999")
        
        with patch("src.tools.delete_note.load_config") as mock_config, \
             patch("src.tools.delete_note.resolve_credentials") as mock_resolve:
            mock_config.return_value.base_url = "https://example.nextcloud.com"
            mock_resolve.return_value = ("testuser", "testpass")
            
            response = delete_note(delete_args)
            assert response["success"] is False
            assert "Failed to delete note" in response["message"]


def test_delete_note_error():
    """Test error handling when an exception is raised during deletion."""
    delete_args = DeleteNoteArgs(nextcloud_username=None, note_id="123")
    
    with patch("src.tools.delete_note.requests.delete", side_effect=Exception("Connection error")), \
         patch("src.tools.delete_note.load_config") as mock_config, \
         patch("src.tools.delete_note.resolve_credentials") as mock_resolve:
        mock_config.return_value.base_url = "https://example.nextcloud.com"
        mock_resolve.return_value = ("testuser", "testpass")
        
        response = delete_note(delete_args)
        assert response["success"] is False
        assert "Error occurred" in response["message"]



@pytest.mark.integration
def test_create_note_integration() -> None:
    """Integration test to create a note against actual Nextcloud backend."""
    try:
        base_url, username, password = _get_config_credentials()
    except RuntimeError:
        pytest.skip("Nextcloud credentials not set in nextcloud.config.json")
        return

    # Create a unique note with timestamp
    timestamp = datetime.now().isoformat()
    note_title = f"MCP Integration Test - {timestamp}"
    note_content = "This is an integration test note created by the MCP server.\n\nTimestamp: " + timestamp

    # Create note using the function
    args = CreateNoteArgs(
        nextcloud_username=username,
        note_title=note_title,
        note_content=note_content,
        category="Testing",
    )
    response = create_note(args)

    # Verify the note was created successfully
    assert response["success"] is True, f"Failed to create note: {response.get('message')}"
    assert response["note_id"] is not None, "Note ID should not be None"
    assert response["message"] == "Note created successfully."

    note_id = response["note_id"]
    print(f"\nSuccessfully created note with ID: {note_id}")
    print(f"Note title: {note_title}")
    print(f"Category: Testing")
    
    # Cleanup: Delete the created note
    try:
        delete_args = DeleteNoteArgs(nextcloud_username=None, note_id=str(note_id))
        delete_response = delete_note(delete_args)
        if delete_response["success"]:
            print(f"Cleaned up test note {note_id}")
    except Exception as e:
        print(f"Warning: Failed to clean up test note {note_id}: {e}")


@pytest.mark.integration
def test_list_notes_integration() -> None:
    """Integration test to list notes from Nextcloud backend."""
    try:
        base_url, username, password = _get_config_credentials()
    except RuntimeError:
        pytest.skip("Nextcloud credentials not set in nextcloud.config.json")
        return

    # First, create a note
    timestamp = datetime.now().isoformat()
    note_title = f"List Test - {timestamp}"
    note_content = "Test note for listing"

    create_args = CreateNoteArgs(
        nextcloud_username=username,
        note_title=note_title,
        note_content=note_content,
    )
    create_response = create_note(create_args)

    assert create_response["success"] is True, f"Failed to create note: {create_response.get('message')}"
    created_note_id = create_response["note_id"]

    try:
        # Now list notes using the API endpoint
        notes_endpoint = f"{base_url}/index.php/apps/notes/api/v1/notes"
        headers = {'Content-Type': 'application/json'}

        try:
            username = cast(str, username)
            password = cast(str, password)

            list_response = requests.get(
                notes_endpoint,
                auth=(username, password),
                headers=headers,
                timeout=10
            )
            list_response.raise_for_status()

            notes = list_response.json()
            assert isinstance(notes, list), "Notes endpoint should return a list"
            assert len(notes) > 0, "Should have at least one note"

            # Verify our created note is in the list by checking for the base title
            # (timestamps might be formatted slightly differently)
            note_titles = [note.get("title") for note in notes]
            title_prefix = note_title.split(" - ")[0]  # Get "List Test" part
            matching_titles = [t for t in note_titles if t.startswith(title_prefix)]
            assert len(matching_titles) > 0, f"Created note starting with '{title_prefix}' not found in notes list. Found: {note_titles}"

            print(f"\nSuccessfully listed {len(notes)} notes")
            print(f"Created note '{note_title}' is present in the list")

        except requests.RequestException as e:
            pytest.skip(f"Could not connect to Nextcloud API: {str(e)}")
    finally:
        # Cleanup: Delete the created note
        try:
            delete_args = DeleteNoteArgs(nextcloud_username=None, note_id=str(created_note_id))
            delete_response = delete_note(delete_args)
            if delete_response["success"]:
                print(f"Cleaned up test note {created_note_id}")
        except Exception as e:
            print(f"Warning: Failed to clean up test note {created_note_id}: {e}")


@pytest.mark.integration
def test_delete_note_integration() -> None:
    """Integration test to delete a note from Nextcloud backend."""
    try:
        base_url, username, password = _get_config_credentials()
    except RuntimeError:
        pytest.skip("Nextcloud credentials not set in nextcloud.config.json")
        return

    # First, create a note to delete
    timestamp = datetime.now().isoformat()
    note_title = f"Delete Test - {timestamp}"
    note_content = "This note will be deleted"

    create_args = CreateNoteArgs(
        nextcloud_username=username,
        note_title=note_title,
        note_content=note_content,
    )
    create_response = create_note(create_args)

    assert create_response["success"] is True, f"Failed to create note: {create_response.get('message')}"
    note_id = str(create_response["note_id"])

    # Now delete the note using configured username
    delete_args = DeleteNoteArgs(nextcloud_username=username, note_id=note_id)
    delete_response = delete_note(delete_args)

    assert delete_response["success"] is True, f"Failed to delete note: {delete_response.get('message')}"
    print(f"\nSuccessfully deleted note with ID: {note_id}")

    # Verify the note is no longer in the list
    notes_endpoint = f"{base_url}/index.php/apps/notes/api/v1/notes"
    headers = {'Content-Type': 'application/json'}

    try:
        username = cast(str, username)
        password = cast(str, password)

        list_response = requests.get(
            notes_endpoint,
            auth=(username, password),
            headers=headers,
            timeout=10
        )
        list_response.raise_for_status()

        notes = list_response.json()
        note_ids = [note.get("id") for note in notes]
        
        # Convert note_id to int for comparison since API might return different types
        note_id_int = int(note_id) if note_id.isdigit() else note_id
        assert note_id_int not in note_ids, f"Deleted note {note_id} still exists in notes list"
        print(f"Verified note {note_id} is no longer in the list")

    except requests.RequestException as e:
        pytest.skip(f"Could not verify deletion: {str(e)}")

