"""Viewport capture — headless-compatible camera rendering.

Uses isaacsim.sensors.camera.Camera for rendering in both headless and GUI modes.
All isaacsim imports are inside functions (SimulationApp must init first).
"""

from __future__ import annotations

import os

# Camera presets: name -> {position, target}
CAMERA_PRESETS = {
    "front": {"position": [2.0, 0.0, 1.0], "target": [0, 0, 0.5]},
    "top":   {"position": [0.0, 0.0, 4.0], "target": [0, 0, 0]},
    "iso":   {"position": [2.5, -2.5, 2.0], "target": [0, 0, 0.5]},
    "right": {"position": [0.0, -3.0, 1.0], "target": [0, 0, 0.5]},
}


def _look_at_orientation(position, target):
    """Compute orientation quaternion (w,x,y,z) for camera looking at target.

    Isaac Sim Camera sensor convention: default forward is +X, up is +Z.
    """
    import numpy as np
    from scipy.spatial.transform import Rotation

    forward = np.array(target, dtype=float) - np.array(position, dtype=float)
    forward /= np.linalg.norm(forward)

    world_up = np.array([0.0, 0.0, 1.0])
    right = np.cross(forward, world_up)
    if np.linalg.norm(right) < 1e-6:
        world_up = np.array([0.0, 1.0, 0.0])
        right = np.cross(forward, world_up)
    right /= np.linalg.norm(right)

    up = np.cross(right, forward)

    # Rotation matrix: maps default axes (+X=fwd, -Y=right, +Z=up) to desired
    R = np.column_stack([forward, -right, up])
    xyzw = Rotation.from_matrix(R).as_quat()  # scipy returns [x,y,z,w]
    return np.array([xyzw[3], xyzw[0], xyzw[1], xyzw[2]])  # → [w,x,y,z]


# Module-level camera cache (avoids world.scene which resets camera pose)
_cameras: dict = {}


def _get_or_create_camera(camera, width, height):
    """Get or create a Camera sensor. Returns the Camera object."""
    import numpy as np
    from isaacforge.sim import get_app, get_world
    from isaacsim.sensors.camera import Camera
    from isaacsim.core.utils.stage import get_current_stage

    app = get_app()
    world = get_world()
    if world is None:
        raise RuntimeError("No world active. Run 'isaac-forge scene create' first.")

    stage = get_current_stage()

    if camera.startswith("/"):
        # User supplied a prim path — use existing camera prim
        if not stage.GetPrimAtPath(camera).IsValid():
            raise RuntimeError(f"Camera prim not found: {camera}")
        prim_path = camera
        cam_name = f"_forge_cam_{prim_path.replace('/', '_')}"
    else:
        # Preset name
        preset = CAMERA_PRESETS.get(camera)
        if preset is None:
            available = ", ".join(CAMERA_PRESETS.keys())
            raise RuntimeError(
                f"Unknown camera preset '{camera}'. Available: {available}"
            )
        prim_path = f"/World/_forge_cam_{camera}"
        cam_name = f"_forge_cam_{camera}"

    # Check module-level cache for reuse
    if cam_name in _cameras:
        for _ in range(3):
            world.step(render=True)
        return _cameras[cam_name]

    # Build constructor kwargs — position/orientation set upfront (not after reset)
    kwargs = dict(prim_path=prim_path, name=cam_name, resolution=(width, height))
    if not camera.startswith("/"):
        kwargs["position"] = np.array(preset["position"], dtype=float)
        kwargs["orientation"] = _look_at_orientation(
            preset["position"], preset["target"]
        )

    cam = Camera(**kwargs)

    # Official pattern: reset world, then initialize (creates render product)
    # Do NOT add camera to world.scene — it interferes with pose management
    world.reset()
    cam.initialize()

    # RTX renderer needs ~100 warmup frames in headless mode
    for _ in range(100):
        world.step(render=True)

    _cameras[cam_name] = cam
    return cam


def capture(camera="iso", output="capture.png", width=1024, height=1024):
    """Capture a single frame and save as PNG.

    Args:
        camera: Preset name ("front", "top", "iso", "right") or prim path.
        output: Output PNG file path.
        width: Image width in pixels.
        height: Image height in pixels.

    Returns:
        Dict with path, dimensions, and camera info.
    """
    from PIL import Image

    cam = _get_or_create_camera(camera, width, height)
    rgba = cam.get_rgba()

    img = Image.fromarray(rgba[:, :, :3])
    output = os.path.abspath(output)
    os.makedirs(os.path.dirname(output) or ".", exist_ok=True)
    img.save(output)

    return {
        "path": output,
        "width": width,
        "height": height,
        "camera": camera,
    }


def capture_sequence(
    camera="iso",
    output_dir="./frames",
    steps=60,
    fps=10,
    width=1024,
    height=1024,
):
    """Run simulation and capture frames at the specified FPS.

    Args:
        camera: Preset name or prim path.
        output_dir: Directory for output PNGs.
        steps: Total simulation steps to run.
        fps: Frames to capture per simulation second (sim runs at 60 Hz).
        width: Image width in pixels.
        height: Image height in pixels.

    Returns:
        Dict with output directory, frame count, and frame list.
    """
    from PIL import Image
    from isaacforge.sim import get_world

    cam = _get_or_create_camera(camera, width, height)
    world = get_world()

    output_dir = os.path.abspath(output_dir)
    os.makedirs(output_dir, exist_ok=True)

    # Physics runs at 60 Hz by default; capture every N steps
    sim_fps = 60
    capture_interval = max(1, sim_fps // fps)

    frames = []
    for step in range(steps):
        should_capture = (step % capture_interval == 0)
        world.step(render=should_capture)

        if should_capture:
            rgba = cam.get_rgba()
            frame_name = f"frame_{len(frames) + 1:04d}.png"
            frame_path = os.path.join(output_dir, frame_name)
            Image.fromarray(rgba[:, :, :3]).save(frame_path)
            frames.append(frame_name)

    return {
        "output_dir": output_dir,
        "frame_count": len(frames),
        "fps": fps,
        "frames": frames,
    }
