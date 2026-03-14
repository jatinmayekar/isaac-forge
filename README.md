# isaac-forge

**Make Isaac Sim agent-native.** A CLI that lets AI agents set up robots, run simulations, and see what happened — so you don't have to click through it yourself.

---

## A Simple Example

Your boss says: *"Simulate our Franka picking boxes off a conveyor and placing them on a pallet. Try three different grippers and tell me which one drops the fewest parts."*

**Today, without isaac-forge:**

You open Isaac Sim. You spend 45 minutes clicking through menus to load the robot, attach a gripper, place a conveyor, add box parts, configure the motion planner, and hit play. You watch it run. You take notes. Then you delete the gripper, attach a different one, re-tune the grasp parameters, and run it again. Then a third time. Half your day is gone.

**With isaac-forge:**

You tell an AI agent:

> *"Test a parallel jaw, vacuum, and soft finger gripper on a Franka Panda picking boxes off a 2-meter conveyor. Run 50 cycles each. Report drop rates."*

The agent calls isaac-forge. Sets up the cell. Swaps grippers. Runs the simulation. Captures viewport frames to check if parts are dropping. Reads the physics state. Does this 150 times across three configurations. Comes back with a comparison table.

**A full day of manual simulation work becomes a 5-minute conversation.**

---

## How It Works

isaac-forge wraps Isaac Sim's Python API into CLI commands with `--json` output. Every command is consumable by both humans and AI agents.

The CLI handles **act**. Viewport capture handles **see**. The AI model handles **reason**. Together: **act → see → reason → repeat.**

```
Agent: "Add a Franka and verify it loaded correctly"
  |
  |-- calls: isaac-forge robot add franka --json
  |   \-- returns: {"name": "franka", "dof": 9, "prim_path": "/World/franka"}
  |
  |-- calls: isaac-forge viewport capture --camera iso --json
  |   \-- returns: {"path": "capture.png", "width": 1024, "height": 1024}
  |
  |-- [Agent views capture.png]
  |
  \-- Agent: "Robot loaded at origin, 9 DOF, all joints at zero.
              Proceeding to gripper setup."
```

---

## Commands

### Scene & Status
```bash
isaac-forge status --json                          # Isaac Sim version, headless mode
isaac-forge scene create --json                    # World with ground plane + lighting
isaac-forge scene list-prims --json                # Full USD stage traversal
```

### Robot Management
```bash
isaac-forge robot add franka --json                # Load Franka Panda from Isaac Sim assets
isaac-forge robot list --json                      # List all articulations with DOF
isaac-forge robot inspect franka --json            # Joint names, positions, limits
```

### Viewport Capture
```bash
# Single frame from preset camera (front, top, iso, right)
isaac-forge viewport capture --camera iso --output scene.png --json

# Frame sequence during simulation stepping
isaac-forge viewport sequence --camera front --steps 60 --fps 5 --output-dir ./frames --json
```

Any robot with a USD asset in Isaac Sim works with isaac-forge.

---

## Quick Start

### Prerequisites
- NVIDIA Isaac Sim 5.1+ — [Installation Guide](https://github.com/isaac-sim/IsaacSim)
- NVIDIA GPU with RTX support

### Install from source
```bash
git clone https://github.com/jatinmayekar/isaac-forge.git
cd isaac-forge
```

### First run
```bash
isaac-forge status --json
isaac-forge scene create --json
isaac-forge robot add franka --json
isaac-forge viewport capture --camera iso --output my_robot.png --json
```

---

## Architecture

```
isaacforge/
  cli.py          # Typer CLI entrypoint
  sim.py          # SimulationApp lifecycle, World management
  robots.py       # Robot loading and inspection
  viewport.py     # Camera sensor -> PNG (headless-compatible)
  server.py       # Persistent server (Unix socket, keeps SimulationApp alive)
  client.py       # Server client for instant CLI responses
  output.py       # Structured JSON output formatting
```

**Design decisions:**
- **`--json` on every command** — structured output makes every command agent-consumable
- **Key frames over video** — 3-5 PNGs at 1024x1024 (~1,400 tokens each) beat continuous video for agent reasoning
- **Persistent server** — Unix socket keeps SimulationApp alive; CLI commands are instant after first boot
- **Isaac Sim Python API underneath** — wraps `isaacsim.core.api`, no custom physics

---

## Roadmap

- [x] Phase 1 — CLI: `status`, `scene create`, `scene list-prims`, `robot add`, `robot list`, `robot inspect`
- [x] Phase 1.1 — Persistent server mode (`serve`), instant CLI via Unix socket
- [x] Phase 2 — Viewport: `viewport capture`, `viewport sequence` (headless camera rendering)
- [ ] Phase 3 — MCP server, end-to-end autonomous agent demos

---

## Why This Matters

The robotics industry is at an inflection point. Foundation models can reason about physical tasks. Simulation is becoming the primary development environment. But the gap between "AI can think about robots" and "AI can actually configure robot simulations" is massive.

isaac-forge closes that gap. Every robot integrator configuring workcells by hand — clicking through simulation GUIs, manually tuning grasps, trial-and-erroring layouts — is doing work that an AI agent could do in minutes, if it had the right interface.

This is that interface.

---

## License

AGPL-3.0

## Citation

```bibtex
@software{mayekar2026isaacforge,
  author = {Mayekar, Jatin},
  title = {isaac-forge: Agent-native CLI for NVIDIA Isaac Sim},
  license = {AGPL-3.0},
  year = {2026},
  url = {https://github.com/jatinmayekar/isaac-forge}
}
```
