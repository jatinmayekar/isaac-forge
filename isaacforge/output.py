"""Unified output formatting with --json support.

JSON contract:
{
    "status": "ok" | "error",
    "command": "robot.list",
    "data": <any>,
    "error": null | "message"
}
"""

from __future__ import annotations

import json
import sys

from rich.console import Console
from rich.table import Table

console = Console()


def respond(command: str, data, *, as_json: bool = False) -> None:
    """Emit a successful response, either as JSON or rich table/text."""
    if as_json:
        payload = {
            "status": "ok",
            "command": command,
            "data": data,
            "error": None,
        }
        console.print_json(json.dumps(payload))
    else:
        _print_human(command, data)


def respond_error(command: str, message: str, *, as_json: bool = False) -> None:
    """Emit an error response."""
    if as_json:
        payload = {
            "status": "error",
            "command": command,
            "data": None,
            "error": message,
        }
        console.print_json(json.dumps(payload))
    else:
        console.print(f"[red]Error:[/red] {message}")
    sys.exit(1)


def _print_human(command: str, data) -> None:
    """Pretty-print data for human consumption."""
    if isinstance(data, list) and len(data) > 0 and isinstance(data[0], dict):
        _print_table(data)
    elif isinstance(data, dict):
        _print_dict(data)
    else:
        console.print(data)


def _print_table(rows: list[dict]) -> None:
    """Render a list of dicts as a rich table."""
    if not rows:
        console.print("[dim]No results.[/dim]")
        return

    table = Table(show_header=True, header_style="bold cyan")
    for key in rows[0]:
        table.add_column(key)
    for row in rows:
        table.add_row(*[str(v) for v in row.values()])
    console.print(table)


def _print_dict(d: dict) -> None:
    """Render a dict as key: value lines."""
    for k, v in d.items():
        console.print(f"[bold]{k}:[/bold] {v}")
