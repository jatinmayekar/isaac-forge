"""isaac-forge CLI — Typer app with all MVP commands.

Every command accepts --json for agent consumption.
Commands try to connect to a running server first (instant).
If no server is running, SimulationApp is initialized locally (slow).
"""

from __future__ import annotations

from typing import Optional

import typer

app = typer.Typer(
    name="isaac-forge",
    help="Agent-native CLI for NVIDIA Isaac Sim.",
    no_args_is_help=True,
)

# -- Sub-command groups -------------------------------------------------------
scene_app = typer.Typer(help="Scene / World management.")
robot_app = typer.Typer(help="Robot loading and inspection.")
viewport_app = typer.Typer(help="Viewport capture and rendering.")

app.add_typer(scene_app, name="scene")
app.add_typer(robot_app, name="robot")
app.add_typer(viewport_app, name="viewport")


# -- Global callback for version flag ----------------------------------------
def _version_callback(value: bool):
    if value:
        from isaacforge import __version__

        typer.echo(f"isaac-forge {__version__}")
        raise typer.Exit()


@app.callback()
def main(
    version: bool = typer.Option(
        False,
        "--version",
        "-v",
        help="Show version and exit.",
        callback=_version_callback,
        is_eager=True,
    ),
):
    """isaac-forge: Agent-native CLI for NVIDIA Isaac Sim."""


# -- Helper: try server first ------------------------------------------------
def _try_server(command: str, args: dict | None = None) -> dict | None:
    """Attempt to send a command to a running server. Returns response or None."""
    from isaacforge.client import try_server

    return try_server(command, args)


def _respond_from_server(command: str, result: dict, as_json: bool) -> None:
    """Handle a server response: print data or error using the output module."""
    from isaacforge.output import respond, respond_error

    if result["status"] == "error":
        respond_error(command, result["error"], as_json=as_json)
    else:
        respond(command, result["data"], as_json=as_json)


# =============================================================================
# isaac-forge serve
# =============================================================================
@app.command()
def serve(
    gui: bool = typer.Option(False, "--gui", help="Show Isaac Sim GUI viewport."),
    port: str = typer.Option(
        "/tmp/isaac-forge.sock",
        "--socket",
        help="Unix socket path.",
        hidden=True,
    ),
):
    """Start a persistent server (keeps SimulationApp alive)."""
    from isaacforge.server import serve as _serve

    _serve(headless=not gui)


# =============================================================================
# isaac-forge status
# =============================================================================
@app.command()
def status(
    json: bool = typer.Option(False, "--json", help="Output as JSON."),
):
    """Check Isaac Sim connection and version."""
    from isaacforge.output import respond, respond_error

    # Try server first
    result = _try_server("status")
    if result is not None:
        _respond_from_server("status", result, as_json=json)
        return

    # Fallback: local SimulationApp
    from isaacforge.sim import get_sim_status

    info = get_sim_status()

    if not info["connected"] and not json:
        respond_error("status", info.get("error", "Not connected"), as_json=False)

    respond("status", info, as_json=json)


# =============================================================================
# isaac-forge scene create
# =============================================================================
@scene_app.command("create")
def scene_create(
    name: str = typer.Option("default", "--name", "-n", help="Scene/world name."),
    json: bool = typer.Option(False, "--json", help="Output as JSON."),
):
    """Create a new simulation world (USD stage)."""
    from isaacforge.output import respond, respond_error

    # Try server first
    result = _try_server("scene.create", {"name": name})
    if result is not None:
        _respond_from_server("scene.create", result, as_json=json)
        return

    # Fallback: local SimulationApp
    from isaacforge.sim import create_world

    try:
        result = create_world(name)
        respond("scene.create", result, as_json=json)
    except Exception as e:
        respond_error("scene.create", str(e), as_json=json)


# =============================================================================
# isaac-forge scene list-prims
# =============================================================================
@scene_app.command("list-prims")
def scene_list_prims(
    json: bool = typer.Option(False, "--json", help="Output as JSON."),
):
    """List all USD prims in the current stage."""
    from isaacforge.output import respond, respond_error

    # Try server first
    result = _try_server("scene.list-prims")
    if result is not None:
        _respond_from_server("scene.list-prims", result, as_json=json)
        return

    # Fallback: local SimulationApp
    from isaacforge.sim import list_prims

    try:
        prims = list_prims()
        respond("scene.list-prims", prims, as_json=json)
    except Exception as e:
        respond_error("scene.list-prims", str(e), as_json=json)


# =============================================================================
# isaac-forge robot add
# =============================================================================
@robot_app.command("add")
def robot_add(
    model: str = typer.Argument(help="Robot model ID (e.g. franka)."),
    name: Optional[str] = typer.Option(None, "--name", "-n", help="Scene name for the robot."),
    position: str = typer.Option(
        "0,0,0",
        "--position",
        "-p",
        help='World position as "x,y,z" in meters.',
    ),
    json: bool = typer.Option(False, "--json", help="Output as JSON."),
):
    """Load a robot USD into the scene."""
    from isaacforge.output import respond, respond_error

    try:
        pos = tuple(float(v.strip()) for v in position.split(","))
        if len(pos) != 3:
            raise ValueError("Position must have exactly 3 values (x,y,z).")
    except ValueError as e:
        respond_error("robot.add", f"Invalid position: {e}", as_json=json)
        return

    # Try server first
    result = _try_server("robot.add", {"model": model, "name": name, "position": list(pos)})
    if result is not None:
        _respond_from_server("robot.add", result, as_json=json)
        return

    # Fallback: local SimulationApp
    from isaacforge.robots import add_robot

    try:
        result = add_robot(model, name=name, position=pos)
        respond("robot.add", result, as_json=json)
    except Exception as e:
        respond_error("robot.add", str(e), as_json=json)


# =============================================================================
# isaac-forge robot list
# =============================================================================
@robot_app.command("list")
def robot_list(
    json: bool = typer.Option(False, "--json", help="Output as JSON."),
):
    """List all robots in the current scene."""
    from isaacforge.output import respond, respond_error

    # Try server first
    result = _try_server("robot.list")
    if result is not None:
        _respond_from_server("robot.list", result, as_json=json)
        return

    # Fallback: local SimulationApp
    from isaacforge.robots import list_robots

    try:
        robots = list_robots()
        respond("robot.list", robots, as_json=json)
    except Exception as e:
        respond_error("robot.list", str(e), as_json=json)


# =============================================================================
# isaac-forge robot inspect
# =============================================================================
@robot_app.command("inspect")
def robot_inspect(
    name: str = typer.Argument(help="Robot name in the scene."),
    json: bool = typer.Option(False, "--json", help="Output as JSON."),
):
    """Inspect a robot's joint states and kinematic chain."""
    from isaacforge.output import respond, respond_error

    # Try server first
    result = _try_server("robot.inspect", {"name": name})
    if result is not None:
        _respond_from_server("robot.inspect", result, as_json=json)
        return

    # Fallback: local SimulationApp
    from isaacforge.robots import inspect_robot

    try:
        result = inspect_robot(name)
        respond("robot.inspect", result, as_json=json)
    except Exception as e:
        respond_error("robot.inspect", str(e), as_json=json)


# =============================================================================
# isaac-forge viewport capture
# =============================================================================
@viewport_app.command("capture")
def viewport_capture(
    camera: str = typer.Option("iso", "--camera", "-c", help="Camera preset or prim path."),
    output: str = typer.Option("capture.png", "--output", "-o", help="Output PNG path."),
    width: int = typer.Option(1024, "--width", help="Image width."),
    height: int = typer.Option(1024, "--height", help="Image height."),
    json: bool = typer.Option(False, "--json", help="Output as JSON."),
):
    """Capture a viewport frame as PNG."""
    from isaacforge.output import respond, respond_error

    result = _try_server("viewport.capture", {
        "camera": camera, "output": output,
        "width": width, "height": height,
    })
    if result is not None:
        _respond_from_server("viewport.capture", result, as_json=json)
        return

    from isaacforge.viewport import capture as _capture

    try:
        data = _capture(camera=camera, output=output, width=width, height=height)
        respond("viewport.capture", data, as_json=json)
    except Exception as e:
        respond_error("viewport.capture", str(e), as_json=json)


# =============================================================================
# isaac-forge viewport sequence
# =============================================================================
@viewport_app.command("sequence")
def viewport_sequence(
    camera: str = typer.Option("iso", "--camera", "-c", help="Camera preset or prim path."),
    output_dir: str = typer.Option("./frames", "--output-dir", "-o", help="Directory for frame PNGs."),
    steps: int = typer.Option(60, "--steps", help="Simulation steps to run."),
    fps: int = typer.Option(10, "--fps", help="Frames to capture per second."),
    width: int = typer.Option(1024, "--width", help="Image width."),
    height: int = typer.Option(1024, "--height", help="Image height."),
    json: bool = typer.Option(False, "--json", help="Output as JSON."),
):
    """Capture a sequence of frames during simulation."""
    from isaacforge.output import respond, respond_error

    result = _try_server("viewport.sequence", {
        "camera": camera, "output_dir": output_dir,
        "steps": steps, "fps": fps,
        "width": width, "height": height,
    })
    if result is not None:
        _respond_from_server("viewport.sequence", result, as_json=json)
        return

    from isaacforge.viewport import capture_sequence as _capture_sequence

    try:
        data = _capture_sequence(
            camera=camera, output_dir=output_dir,
            steps=steps, fps=fps, width=width, height=height,
        )
        respond("viewport.sequence", data, as_json=json)
    except Exception as e:
        respond_error("viewport.sequence", str(e), as_json=json)


# =============================================================================
# Entrypoint
# =============================================================================
def _reexec_under_isaac_python():
    """Re-launch this process under Isaac Sim's bundled Python if needed.

    The system Python doesn't have Isaac Sim's native libs (carb, omni).
    We detect this and re-exec via python.sh transparently so that
    `isaac-forge status` just works from any terminal.
    """
    import os
    import sys

    isaac_path = os.environ.get("ISAAC_SIM_PATH", os.path.expanduser("~/isaacsim"))
    python_sh = os.path.join(isaac_path, "python.sh")

    # Already running under Isaac Sim's Python — nothing to do
    if os.path.join("kit", "python") in sys.executable:
        return False

    # --help and --version don't need Isaac Sim
    if set(sys.argv[1:]) & {"--help", "-h", "--version", "-v"}:
        return False

    if not os.path.isfile(python_sh):
        return False

    # Re-exec: python.sh -c "from isaacforge.cli import app_entry; ..."
    # Suppress Isaac Sim's verbose startup logs by redirecting carb logging
    os.environ["CARB_LOG_LEVEL"] = os.environ.get("CARB_LOG_LEVEL", "error")

    os.execvp(
        python_sh,
        [
            python_sh,
            "-c",
            (
                "import sys, os; "
                f"sys.argv = {sys.argv!r}; "
                "from isaacforge.cli import app_entry; "
                "app_entry()"
            ),
        ],
    )


def app_entry():
    """CLI entrypoint — called by the `isaac-forge` console script."""
    # If we're on system Python, re-launch under Isaac Sim's Python
    _reexec_under_isaac_python()

    try:
        app()
    finally:
        # Don't shut down SimulationApp if we're running the server
        # (the server manages its own lifecycle)
        import sys

        if "serve" not in sys.argv:
            from isaacforge.sim import shutdown

            shutdown()
