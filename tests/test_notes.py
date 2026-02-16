# test_notes.py

import requests
import pytest
from unittest.mock import patch
from src.tools.create_note import CreateNoteTool

@pytest.fixture
def nextcloud_client():
    """Fixture to instantiate the CreateNoteTool."""
    return CreateNoteTool(base_url="https://example.nextcloud.com", username="testuser", password="testpassword")

def test_create_note_success(nextcloud_client):
    """Test successful creation of a note."""
    with patch("src.tools.create_note.requests.post") as mock_post:
        # Mock successful response
        mock_post.return_value.status_code = 201
        mock_post.return_value.json.return_value = {"id": "12345"}

        response = nextcloud_client.handle({"note_title": "Test Note", "note_content": "This is a test note."})
        assert response["success"] is True
        assert response["note_id"] == "12345"
        assert response["message"] == "Note created successfully."

def test_create_note_failure(nextcloud_client):
    """Test failure to create a note due to bad request."""
    with patch("src.tools.create_note.requests.post") as mock_post:
        # Mock failed response
        mock_post.return_value.status_code = 400
        mock_post.return_value.text = "Bad Request"

        response = nextcloud_client.handle({"note_title": "", "note_content": "This is a test note."})
        assert response["success"] is False
        assert "Failed to create note" in response["message"]

def test_create_note_error(nextcloud_client):
    """Test error handling when an exception is raised."""
    with patch("src.tools.create_note.requests.post", side_effect=Exception("Connection error")):
        response = nextcloud_client.handle({"note_title": "Test Note", "note_content": "This is a test note."})
        assert response["success"] is False
        assert "Error occurred: Connection error" in response["message"]