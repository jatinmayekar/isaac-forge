"""SimulationApp lifecycle and World management.

CRITICAL: SimulationApp must be instantiated BEFORE any omni.* imports.
All omni imports in this module are inside functions, never at module level.
"""

from __future__ import annotations

import os
import sys

_app = None
_world = None
_headless = True

# Default Isaac Sim install location
_ISAAC_SIM_DEFAULT = os.path.expanduser("~/isaacsim")
_ISAAC_SIM_PATH = os.environ.get("ISAAC_SIM_PATH", _ISAAC_SIM_DEFAULT)


def _ensure_isaac_env():
    """Set ISAAC_PATH, EXP_PATH, and PYTHONPATH if not already configured.

    This allows running `isaac-forge` from any Python as long as Isaac Sim
    is installed at ISAAC_SIM_PATH (default: ~/isaacsim).
    """
    isaac_path = _ISAAC_SIM_PATH

    if not os.path.isdir(isaac_path):
        raise RuntimeError(
            f"Isaac Sim not found at '{isaac_path}'. "
            "Set ISAAC_SIM_PATH to your Isaac Sim installation directory."
        )

    # Set env vars that isaacsim.__init__.bootstrap_kernel() expects
    if not os.environ.get("ISAAC_PATH"):
        os.environ["ISAAC_PATH"] = isaac_path
    if not os.environ.get("EXP_PATH"):
        os.environ["EXP_PATH"] = os.path.join(isaac_path, "apps")
    if not os.environ.get("CARB_APP_PATH"):
        kit_path = os.path.join(isaac_path, "kit")
        os.environ["CARB_APP_PATH"] = kit_path

    # Add Isaac Sim's PYTHONPATH entries if not already present
    extra_paths = [
        os.path.join(isaac_path, "python_packages"),
        os.path.join(isaac_path, "exts", "isaacsim.simulation_app"),
        os.path.join(isaac_path, "extsDeprecated", "omni.isaac.kit"),
        os.path.join(isaac_path, "kit", "python", "lib", "python3.11"),
        os.path.join(isaac_path, "kit", "python", "lib", "python3.11", "site-packages"),
        os.path.join(isaac_path, "kit", "kernel", "py"),
        os.path.join(isaac_path, "kit", "plugins", "bindings-python"),
        os.path.join(isaac_path, "exts", "isaacsim.robot_motion.lula", "pip_prebundle"),
        os.path.join(isaac_path, "exts", "isaacsim.asset.exporter.urdf", "pip_prebundle"),
        os.path.join(isaac_path, "exts", "omni.isaac.core_archive", "pip_prebundle"),
        os.path.join(isaac_path, "exts", "omni.isaac.ml_archive", "pip_prebundle"),
        os.path.join(isaac_path, "exts", "omni.pip.compute", "pip_prebundle"),
        os.path.join(isaac_path, "exts", "omni.pip.cloud", "pip_prebundle"),
    ]
    # Also find pip_archive extscache path
    extscache = os.path.join(isaac_path, "extscache")
    if os.path.isdir(extscache):
        for entry in os.listdir(extscache):
            if entry.startswith("omni.kit.pip_archive"):
                pip_path = os.path.join(extscache, entry, "pip_prebundle")
                if os.path.isdir(pip_path):
                    extra_paths.append(pip_path)

    for p in extra_paths:
        if os.path.exists(p) and p not in sys.path:
            sys.path.insert(0, p)

    # LD_LIBRARY_PATH for native libs
    ld_paths = [
        isaac_path,
        os.path.join(isaac_path, "kit"),
        os.path.join(isaac_path, "kit", "kernel", "plugins"),
        os.path.join(isaac_path, "kit", "libs", "iray"),
        os.path.join(isaac_path, "kit", "plugins"),
        os.path.join(isaac_path, "kit", "plugins", "bindings-python"),
        os.path.join(isaac_path, "kit", "plugins", "carb_gfx"),
        os.path.join(isaac_path, "kit", "plugins", "rtx"),
        os.path.join(isaac_path, "kit", "plugins", "gpu.foundation"),
    ]
    current_ld = os.environ.get("LD_LIBRARY_PATH", "")
    for p in ld_paths:
        if os.path.exists(p) and p not in current_ld:
            current_ld = p + ":" + current_ld
    os.environ["LD_LIBRARY_PATH"] = current_ld


def get_app(headless: bool = True):
    """Get or create the SimulationApp singleton.

    Args:
        headless: If True (default), no GUI window. If False, show viewport.
                  Only matters on the first call (creates the app).
    """
    global _app, _headless
    if _app is None:
        _headless = headless
        _ensure_isaac_env()
        from isaacsim import SimulationApp

        # Suppress Isaac Sim's verbose startup logs (extension loading, GPU info).
        # Isaac Sim logs via C-level writes, so we must redirect OS file descriptors.
        # Set ISAAC_FORGE_VERBOSE=1 to see them.
        verbose = os.environ.get("ISAAC_FORGE_VERBOSE", "0") == "1"
        if not verbose:
            # Redirect both OS-level fds (for C libs) and Python streams (for print)
            _devnull_fd = os.open(os.devnull, os.O_WRONLY)
            _saved_stdout_fd = os.dup(1)
            _saved_stderr_fd = os.dup(2)
            os.dup2(_devnull_fd, 1)
            os.dup2(_devnull_fd, 2)
            _saved_sys_stdout = sys.stdout
            _saved_sys_stderr = sys.stderr
            _devnull_py = open(os.devnull, "w")
            sys.stdout = _devnull_py
            sys.stderr = _devnull_py

        try:
            _app = SimulationApp({"headless": headless})
            # Run updates + trigger lazy inits while suppressed
            if not verbose:
                for _ in range(5):
                    _app.update()
                # Force Warp + carb lazy init while output is suppressed
                try:
                    import warp
                    warp.init()  # Force synchronous Warp init
                except (ImportError, Exception):
                    pass
                import carb
                carb.settings.get_settings().get("/app/version")
        finally:
            if not verbose:
                sys.stdout = _saved_sys_stdout
                sys.stderr = _saved_sys_stderr
                _devnull_py.close()
                os.dup2(_saved_stdout_fd, 1)
                os.dup2(_saved_stderr_fd, 2)
                os.close(_saved_stdout_fd)
                os.close(_saved_stderr_fd)
                os.close(_devnull_fd)
    return _app


def shutdown():
    """Close the SimulationApp if running."""
    global _app, _world
    if _app is not None:
        verbose = os.environ.get("ISAAC_FORGE_VERBOSE", "0") == "1"
        if not verbose:
            _devnull_fd = os.open(os.devnull, os.O_WRONLY)
            _saved_out = os.dup(1)
            _saved_err = os.dup(2)
            os.dup2(_devnull_fd, 1)
            os.dup2(_devnull_fd, 2)
        try:
            _app.close()
        finally:
            _app = None
            _world = None
            if not verbose:
                os.dup2(_saved_out, 1)
                os.dup2(_saved_err, 2)
                os.close(_saved_out)
                os.close(_saved_err)
                os.close(_devnull_fd)


def get_world():
    """Get the current World instance, or None if not created."""
    return _world


def create_world(name: str = "default") -> dict:
    """Create a new World (USD stage). Returns metadata about the created world."""
    global _world

    get_app()

    from isaacsim.core.api import World

    _world = World(stage_units_in_meters=1.0)
    _world.scene.add_default_ground_plane()

    from isaacsim.core.utils.stage import get_current_stage

    stage = get_current_stage()

    return {
        "name": name,
        "stage_units": "meters",
        "up_axis": "Z",
        "default_prim": "/World",
        "stage_id": str(stage.GetRootLayer().identifier) if stage else None,
    }


def get_sim_status() -> dict:
    """Return Isaac Sim connection/version status."""
    try:
        app = get_app()

        import carb

        version = carb.settings.get_settings().get("/app/version") or "unknown"

        return {
            "connected": True,
            "version": version,
            "headless": _headless,
            "world_active": _world is not None,
        }
    except Exception as e:
        return {
            "connected": False,
            "version": None,
            "headless": None,
            "world_active": False,
            "error": str(e),
        }


def list_prims() -> list[dict]:
    """Traverse the USD stage and return all prims as a flat list."""
    get_app()

    from isaacsim.core.utils.stage import get_current_stage

    stage = get_current_stage()
    if stage is None:
        return []

    prims = []
    for prim in stage.Traverse():
        prims.append(
            {
                "path": str(prim.GetPath()),
                "type": str(prim.GetTypeName()),
                "has_children": bool(prim.GetChildren()),
            }
        )

    return prims
