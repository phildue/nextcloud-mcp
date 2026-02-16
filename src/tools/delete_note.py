# delete_note.py

import requests
from .models import DeleteNoteArgs
from .common import load_config, resolve_credentials


def delete_note(args: DeleteNoteArgs) -> dict:
    """
    Delete a note from Nextcloud.
    
    Args:
        args (DeleteNoteArgs): Arguments containing note_id and optional username
        
    Returns:
        dict: Response indicating success or failure of the deletion
    """
    config = load_config()
    username, app_password = resolve_credentials(config, args.nextcloud_username)
    
    base_url = config.base_url
    note_id = args.note_id
    
    # Build the API endpoint for deleting a note
    delete_endpoint = f"{base_url}/index.php/apps/notes/api/v1/notes/{note_id}"
    
    headers = {'Content-Type': 'application/json'}
    
    try:
        response = requests.delete(
            delete_endpoint,
            auth=(username, app_password),
            headers=headers,
            timeout=10
        )
        
        if response.status_code in [200, 204]:
            return {
                "success": True,
                "message": f"Note {note_id} deleted successfully."
            }
        else:
            return {
                "success": False,
                "message": f"Failed to delete note (HTTP {response.status_code}): {response.text}"
            }
    except Exception as e:
        return {
            "success": False,
            "message": f"Error occurred while deleting note: {str(e)}"
        }
