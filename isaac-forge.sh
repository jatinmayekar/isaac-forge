#!/usr/bin/env bash
# isaac-forge launcher — runs the CLI under Isaac Sim's Python environment.
#
# Usage:
#   ./isaac-forge.sh status --json
#   ./isaac-forge.sh scene create --name my_cell
#   ./isaac-forge.sh robot add franka
#
# Set ISAAC_SIM_PATH if Isaac Sim is not at ~/isaacsim.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ISAAC_SIM_PATH="${ISAAC_SIM_PATH:-$HOME/isaacsim}"

if [ ! -f "$ISAAC_SIM_PATH/python.sh" ]; then
    echo "Error: Isaac Sim not found at $ISAAC_SIM_PATH"
    echo "Set ISAAC_SIM_PATH to your Isaac Sim installation directory."
    exit 1
fi

exec "$ISAAC_SIM_PATH/python.sh" -c "
import sys
sys.argv = ['isaac-forge'] + sys.argv[1:]
from isaacforge.cli import app_entry
app_entry()
" "$@"
