# list_notes.py

import requests
from typing import Optional
from .models import ListNotesArgs


def list_notes(args: Optional[ListNotesArgs] = None) -> list[dict]:
    """
    List notes from Nextcloud.
    
    Args:
        args (ListNotesArgs): Arguments containing optional username and limit
        
    Returns:
        list[dict]: List of notes with their metadata
    """
    from .common import load_config, resolve_credentials
    
    config = load_config()
    
    # Handle case where no args provided
    if args is None:
        username, app_password = config.default_username, config.default_app_password
    else:
        username, app_password = resolve_credentials(config, args.nextcloud_username)
    
    if not username or not app_password:
        raise ValueError("NEXTCLOUD_USERNAME and NEXTCLOUD_APP_PASSWORD must be set")
    
    base_url = config.base_url
    
    # Build the API endpoint for listing notes
    list_endpoint = f"{base_url}/index.php/apps/notes/api/v1/notes"
    
    headers = {'Content-Type': 'application/json'}
    
    try:
        response = requests.get(
            list_endpoint,
            auth=(username, app_password),
            headers=headers,
            timeout=10
        )
        response.raise_for_status()
        
        notes = response.json()
        
        # Apply limit if provided
        if args and args.limit:
            notes = notes[:args.limit]
        
        return notes
        
    except Exception as e:
        raise ValueError(f"Failed to list notes: {str(e)}")
