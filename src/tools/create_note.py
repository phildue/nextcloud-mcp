# create_note.py

from .common import NextcloudClient

class CreateNoteTool:
    def __init__(self, client: NextcloudClient):
        self.client = client

    def create_note(self, note_title: str, note_content: str) -> dict:
        """
        Create a new note in Nextcloud with the specified title and content.

        Args:
            note_title (str): Title of the note
            note_content (str): Content of the note

        Returns:
            dict: A dictionary containing the response from Nextcloud
        """
        try:
            response = self.client.create_note(note_title, note_content)
            return {
                'success': True,
                'message': 'Note created successfully.',
                'note_id': response.get('id', None)
            }
        except Exception as e:
            return {
                'success': False,
                'message': f'Failed to create note: {str(e)}'
            }