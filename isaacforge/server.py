"""Persistent server — keeps SimulationApp alive across CLI calls.

Listens on a Unix domain socket for JSON commands, dispatches them
to existing isaacforge functions, and returns JSON responses.
The render loop keeps the sim (and optional GUI viewport) alive.
"""

from __future__ import annotations

import json
import os
import select
import signal
import socket
import sys
import traceback

SOCKET_PATH = "/tmp/isaac-forge.sock"
RECV_BUF = 65536


def _dispatch(command: str, args: dict) -> dict:
    """Route a command string to the appropriate isaacforge function."""
    from isaacforge import sim, robots, viewport

    dispatch_table = {
        "status": lambda a: sim.get_sim_status(),
        "scene.create": lambda a: sim.create_world(a.get("name", "default")),
        "scene.list-prims": lambda a: sim.list_prims(),
        "robot.add": lambda a: robots.add_robot(
            a["model"],
            name=a.get("name"),
            position=tuple(a.get("position", [0, 0, 0])),
        ),
        "robot.list": lambda a: robots.list_robots(),
        "robot.inspect": lambda a: robots.inspect_robot(a["name"]),
        "viewport.capture": lambda a: viewport.capture(
            camera=a.get("camera", "iso"),
            output=a.get("output", "capture.png"),
            width=a.get("width", 1024),
            height=a.get("height", 1024),
        ),
        "viewport.sequence": lambda a: viewport.capture_sequence(
            camera=a.get("camera", "iso"),
            output_dir=a.get("output_dir", "./frames"),
            steps=a.get("steps", 60),
            fps=a.get("fps", 10),
            width=a.get("width", 1024),
            height=a.get("height", 1024),
        ),
    }

    handler = dispatch_table.get(command)
    if handler is None:
        return {
            "status": "error",
            "command": command,
            "data": None,
            "error": f"Unknown command: {command}",
        }

    try:
        data = handler(args)
        return {
            "status": "ok",
            "command": command,
            "data": data,
            "error": None,
        }
    except Exception as e:
        return {
            "status": "error",
            "command": command,
            "data": None,
            "error": str(e),
        }


def _cleanup_socket():
    """Remove the socket file if it exists."""
    try:
        os.unlink(SOCKET_PATH)
    except OSError:
        pass


def serve(headless: bool = True):
    """Start the persistent isaac-forge server.

    Args:
        headless: If False, show the Isaac Sim GUI viewport.
    """
    # Clean up stale socket
    if os.path.exists(SOCKET_PATH):
        # Check if another server is running
        test_sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        try:
            test_sock.connect(SOCKET_PATH)
            test_sock.close()
            print("Error: isaac-forge server is already running.")
            sys.exit(1)
        except ConnectionRefusedError:
            # Stale socket, clean it up
            _cleanup_socket()
        finally:
            test_sock.close()

    # Initialize SimulationApp
    from isaacforge.sim import get_app

    print(f"Starting isaac-forge server (headless={headless})...")
    app = get_app(headless=headless)
    print(f"SimulationApp ready. Listening on {SOCKET_PATH}")

    # Create Unix socket
    server_sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    server_sock.bind(SOCKET_PATH)
    server_sock.listen(5)
    server_sock.setblocking(False)

    running = True

    def _signal_handler(signum, frame):
        nonlocal running
        print("\nShutting down...")
        running = False

    signal.signal(signal.SIGINT, _signal_handler)
    signal.signal(signal.SIGTERM, _signal_handler)

    try:
        while running and app.is_running():
            # Poll for incoming connections (non-blocking, 10ms timeout)
            readable, _, _ = select.select([server_sock], [], [], 0.01)

            for sock in readable:
                conn, _ = sock.accept()
                try:
                    _handle_connection(conn)
                except Exception:
                    traceback.print_exc()
                finally:
                    conn.close()

            # Keep the sim alive — renders viewport if GUI mode
            app.update()

    finally:
        server_sock.close()
        _cleanup_socket()
        from isaacforge.sim import shutdown

        shutdown()
        print("Server stopped.")


def _handle_connection(conn: socket.socket):
    """Read a JSON command from conn, dispatch it, send the response."""
    conn.settimeout(5.0)

    # Read until we have complete JSON (newline-delimited)
    data = b""
    while True:
        chunk = conn.recv(RECV_BUF)
        if not chunk:
            break
        data += chunk
        if b"\n" in data:
            break

    if not data:
        return

    request = json.loads(data.decode("utf-8").strip())
    command = request.get("command", "")
    args = request.get("args", {})

    response = _dispatch(command, args)

    response_bytes = json.dumps(response).encode("utf-8") + b"\n"
    conn.sendall(response_bytes)
