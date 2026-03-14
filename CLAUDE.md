# CLAUDE.md — isaac-forge

## Project Context

This project is built by Jatin Mayekar to help get an O-1A visa (extraordinary ability) while riding the wave of AI agents and Physical AI. The goal is to be first-to-market with an agent-native interface for robotics simulation — "Cursor for robotics."

## License

**AGPL-3.0** — not MIT. All README, LICENSE files, and citations must reference AGPL-3.0.

## Isaac Sim Camera Sensor Convention

The `isaacsim.sensors.camera.Camera` class uses a **non-standard coordinate convention**:

- **Default forward: +X** (NOT -Z like standard USD/OpenGL cameras)
- **Default up: +Z**
- **Default right: -Y**

When computing look-at orientation quaternions, build the rotation matrix as:
```python
R = np.column_stack([forward, -right, up])  # +X=fwd, -Y=right, +Z=up
```

NOT the standard USD convention `[right, up, -forward]`.

Use `scipy.spatial.transform.Rotation.from_matrix(R).as_quat()` for quaternion extraction — returns `[x,y,z,w]`, reorder to `[w,x,y,z]` for Isaac Sim's `set_world_pose()`.

## Headless Rendering

- Camera needs `world.reset()` + ~100 warmup `world.step(render=True)` before `get_rgba()` produces converged images
- `world.scene.add(Robot(...))` is fine — does NOT break rendering (earlier misdiagnosis)
- The SphereLight from `add_default_ground_plane()` is sufficient for PBR materials
- Grid lines are emissive — they show up even without lighting (misleading when debugging)

## Running Tests

All tests must run via Isaac Sim's bundled Python:
```bash
~/isaacsim/python.sh -u -c "
import sys; sys.path.insert(0, '/home/fanuc/Documents/isaac_forge')
from isaacforge.sim import get_app, create_world
app = get_app(headless=True)
# ... test code ...
from isaacforge.sim import shutdown; shutdown()
"
```

## Public Repo Rules

- NEVER mention specific robot brands (FANUC, UR, ABB, KUKA) in `isaac-forge-public`
- Only Franka Emika Panda by name (bundled with Isaac Sim)
- Both repos (`isaac_forge` and `isaac-forge-public`) must have identical `isaacforge/` source
