# Nextcloud MCP Server

This repository provides an MCP (Machine Control Protocol) server for seamless integration with Nextcloud. It enables interaction with Nextcloud functionalities, including event management and more, using the MCP framework.

## Structure
- **Dockerfile**: Defines the Docker image for the MCP server.
- **docker-compose.yml**: Configuration for orchestrating Docker containers.
- **pytest.ini**: Configuration for running tests with pytest.
- **requirements.txt**: Python dependencies for the project.
- **requirements-dev.txt**: Development-specific Python dependencies.
- **src/**: Contains the main source code.
  - **server.py**: The main server script for the MCP integration.
  - **tools/**: A suite of tools for managing Nextcloud events, such as:
    - `create_event.py`: Script to create events.
    - `list_events.py`: Script to list events.
    - `delete_event.py`: Script to delete events.
    - `models.py`: Includes data models or schemas.
- **tests/**: Contains test files.
  - `test_http_requests.py`: Unit tests for HTTP requests.
  - `test_integration.py`: Integration tests for the MCP Nextcloud server.

## Features
- Event creation, deletion, and listing within Nextcloud.
- Ready-to-use Docker configuration for easy deployment.

## Getting Started
1. Clone the repository:
   ```bash
   git clone git@github.com:phildue/nextcloud-mcp.git
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Run the MCP server:
   ```bash
   python src/server.py
   ```

## License
This project is licensed under [appropriate license, specify here].