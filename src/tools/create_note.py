# create_note.py

import requests
from .common import MCPHandler

class CreateNoteTool(MCPHandler):
    def __init__(self, base_url: str, username: str, password: str):
        """
        Initialize the CreateNoteTool with authentication details.

        Args:
            base_url (str): Base URL of the Nextcloud instance
            username (str): Username for authentication
            password (str): Password for authentication
        """
        self.base_url = base_url
        self.auth = (username, password)

    def create_note_endpoint(self):
        """Returns the API endpoint for creating notes."""
        return f"{self.base_url}/index.php/apps/notes/api/v1/notes"

    def create_note_request(self, note_title: str, note_content: str):
        """Send HTTP POST request to create a note."""
        payload = {
            "title": note_title,
            "content": note_content,
        }
        headers = {'Content-Type': 'application/json'}
        return requests.post(
            self.create_note_endpoint(), json=payload, auth=self.auth, headers=headers
        )

    def handle(self, params):
        """
        Handle an MCP request to create a note.

        Args:
            params (dict): Parameters including `note_title` and `note_content`

        Returns:
            dict: A response indicating success or error details of the operation
        """
        note_title = params.get("note_title")
        note_content = params.get("note_content")

        if not note_title:
            return {"success": False, "message": "Note title is required."}

        try:
            response = self.create_note_request(note_title, note_content)
            if response.status_code == 201:
                return {
                    "success": True,
                    "message": "Note created successfully.",
                    "note_id": response.json().get("id", None)
                }
            else:
                return {
                    "success": False,
                    "message": f"Failed to create note (HTTP {response.status_code}): {response.text}"
                }
        except Exception as e:
            return {
                "success": False,
                "message": f"Error occurred: {str(e)}"
            }