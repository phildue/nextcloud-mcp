# create_note.py

import requests
from .models import CreateNoteArgs
from .common import load_config, resolve_credentials


def create_note(args: CreateNoteArgs) -> dict:
    """
    Create a note in Nextcloud.
    
    Args:
        args (CreateNoteArgs): Arguments containing note_title and note_content
        
    Returns:
        dict: Response indicating success or failure with note_id if successful
    """
    if not args.note_title:
        return {"success": False, "message": "Note title is required."}
    
    config = load_config()
    username, app_password = resolve_credentials(config, args.nextcloud_username)
    
    base_url = config.base_url
    
    # Build the API endpoint for creating a note
    create_endpoint = f"{base_url}/index.php/apps/notes/api/v1/notes"
    
    payload = {
        "title": args.note_title,
        "content": args.note_content,
    }
    
    # Add category if provided
    if args.category:
        payload["category"] = args.category
    
    headers = {'Content-Type': 'application/json'}
    
    try:
        response = requests.post(
            create_endpoint,
            json=payload,
            auth=(username, app_password),
            headers=headers,
            timeout=10
        )
        
        if response.status_code in [200, 201]:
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