"""Client for the persistent isaac-forge server.

Connects to the Unix domain socket, sends JSON commands, receives responses.
Used by CLI commands to skip SimulationApp init when a server is running.
"""

from __future__ import annotations

import json
import socket

from isaacforge.server import SOCKET_PATH

TIMEOUT = 30  # seconds — robot loading from S3 can be slow


def is_server_running() -> bool:
    """Check if an isaac-forge server is listening."""
    sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    try:
        sock.connect(SOCKET_PATH)
        sock.close()
        return True
    except (ConnectionRefusedError, FileNotFoundError, OSError):
        return False
    finally:
        sock.close()


def send_command(command: str, args: dict | None = None) -> dict:
    """Send a command to the server and return the response dict.

    Raises ConnectionError if the server is not reachable.
    """
    sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    sock.settimeout(TIMEOUT)
    try:
        sock.connect(SOCKET_PATH)
    except (ConnectionRefusedError, FileNotFoundError, OSError) as e:
        sock.close()
        raise ConnectionError(f"Cannot connect to server: {e}") from e

    request = json.dumps({"command": command, "args": args or {}}) + "\n"
    sock.sendall(request.encode("utf-8"))

    # Read response (newline-delimited JSON)
    data = b""
    while True:
        chunk = sock.recv(65536)
        if not chunk:
            break
        data += chunk
        if b"\n" in data:
            break

    sock.close()
    return json.loads(data.decode("utf-8").strip())


def try_server(command: str, args: dict | None = None) -> dict | None:
    """Try sending a command to the server. Returns response dict or None."""
    if not is_server_running():
        return None
    try:
        return send_command(command, args)
    except (ConnectionError, OSError, json.JSONDecodeError):
        return None
