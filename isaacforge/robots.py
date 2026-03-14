"""Robot loading and inspection — wraps Isaac Sim APIs.

All isaacsim/omni imports are inside functions (SimulationApp must init first).
Uses the isaacsim.core.api namespace (Isaac Sim 5.1+).
"""

from __future__ import annotations

# Known robot asset paths relative to Isaac Sim's asset root.
# Maps model aliases to their USD sub-paths under /Isaac/Robots/.
KNOWN_MODELS = {
    # Franka Emika Panda (bundled, always available)
    "franka": "FrankaRobotics/FrankaPanda/franka.usd",
    "panda": "FrankaRobotics/FrankaPanda/franka.usd",
}


def resolve_usd_path(model_id: str) -> str:
    """Resolve a model identifier to a full USD asset path."""
    from isaacforge.sim import get_app

    get_app()

    from isaacsim.storage.native import get_assets_root_path

    assets_root = get_assets_root_path()
    if assets_root is None:
        raise RuntimeError("Cannot find Isaac Sim assets. Check Nucleus connection.")

    key = model_id.lower().replace("-", "").replace("_", "")
    if key in KNOWN_MODELS:
        return f"{assets_root}/Isaac/Robots/{KNOWN_MODELS[key]}"

    # Fallback: assume the user supplied a direct sub-path
    return f"{assets_root}/Isaac/Robots/{model_id}/{model_id}.usd"


def add_robot(
    model_id: str,
    name: str | None = None,
    position: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> dict:
    """Load a robot USD into the current stage.

    Args:
        model_id: Robot model identifier (e.g. "franka").
        name: Prim name in the scene. Defaults to model_id.
        position: (x, y, z) world position in meters.

    Returns:
        Dict with loaded robot metadata.
    """
    from isaacforge.sim import get_app, get_world

    app = get_app()

    if get_world() is None:
        raise RuntimeError("No world active. Run 'isaac-forge scene create' first.")

    from isaacsim.core.utils.stage import add_reference_to_stage
    from isaacsim.core.api.robots import Robot

    name = name or model_id
    usd_path = resolve_usd_path(model_id)
    prim_path = f"/World/{name}"

    add_reference_to_stage(usd_path=usd_path, prim_path=prim_path)

    # Let the stage settle (asset may be loading from S3)
    app.update()

    world = get_world()
    robot = world.scene.add(Robot(prim_path=prim_path, name=name))
    world.reset()

    dof = robot.num_dof

    return {
        "name": name,
        "model": model_id,
        "prim_path": prim_path,
        "usd_path": usd_path,
        "position": list(position),
        "dof": dof,
    }


def list_robots() -> list[dict]:
    """List all Articulation prims currently in the scene."""
    from isaacforge.sim import get_app, get_world

    get_app()

    world = get_world()
    if world is None:
        return []

    from isaacsim.core.utils.stage import get_current_stage
    from pxr import UsdPhysics

    stage = get_current_stage()
    if stage is None:
        return []

    robots = []
    for prim in stage.Traverse():
        if prim.HasAPI(UsdPhysics.ArticulationRootAPI):
            path = str(prim.GetPath())
            name = prim.GetName()

            dof = None
            try:
                art = world.scene.get_object(name)
                if art is not None:
                    dof = art.num_dof
            except Exception:
                pass

            robots.append(
                {
                    "name": name,
                    "prim_path": path,
                    "dof": dof,
                }
            )

    return robots


def inspect_robot(name: str) -> dict:
    """Get detailed info about a robot: joint names, positions, limits."""
    from isaacforge.sim import get_app, get_world

    get_app()

    world = get_world()
    if world is None:
        raise RuntimeError("No world active.")

    robot = world.scene.get_object(name)
    if robot is None:
        raise RuntimeError(f"Robot '{name}' not found in scene.")

    joint_positions = robot.get_joint_positions().tolist()
    dof_names = robot.dof_names

    joint_limits = None
    try:
        limits = robot.get_joint_limits()
        joint_limits = [
            {"lower": float(limits[i][0]), "upper": float(limits[i][1])}
            for i in range(len(limits))
        ]
    except Exception:
        pass

    joints = []
    for i, jname in enumerate(dof_names):
        joint_info = {
            "index": i,
            "name": jname,
            "position": joint_positions[i],
        }
        if joint_limits and i < len(joint_limits):
            joint_info["limits"] = joint_limits[i]
        joints.append(joint_info)

    return {
        "name": name,
        "prim_path": f"/World/{name}",
        "dof": robot.num_dof,
        "joints": joints,
    }
