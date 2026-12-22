#!/usr/bin/env python3
"""Render and update the 12x6 Issue-driven community pixel wall SVGs (dark & light)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys

PALETTE = {
    "cyan": "#38bdf8",
    "coral": "#fb7185",
    "emerald": "#34d399",
    "amber": "#fbbf24",
    "violet": "#a78bfa",
    "white": "#f8fafc",
}

THEMES = {
    "dark": {
        "filename": "wall-dark.svg",
        "bg": "#0d1117",
        "border": "#30363d",
        "empty": "#161b22",
        "fg": "#e6edf3",
        "muted": "#8b949e",
    },
    "light": {
        "filename": "wall-light.svg",
        "bg": "#ffffff",
        "border": "#d0d7de",
        "empty": "#f6f8fa",
        "fg": "#1f2328",
        "muted": "#656d76",
    },
}

TITLE_RE = re.compile(r"^pixel:(\d{1,2}),(\d{1,2}),([a-z]+)$")


def render_wall(state: dict, theme: dict[str, str]) -> str:
    cols = int(state["cols"])
    rows = int(state["rows"])
    pixels: dict[str, str] = state.get("pixels", {})
    last_painter = re.sub(r"[^a-zA-Z0-9_-]", "", str(state.get("last_painter", "jh1nresh")))[:32] or "jh1nresh"

    cell = 34
    gap = 6
    ox = 36
    oy = 44
    w = ox + cols * (cell + gap) + 20
    h = oy + rows * (cell + gap) + 34

    parts: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Community 12x6 pixel wall">',
        f'  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="10" fill="{theme["bg"]}" stroke="{theme["border"]}" stroke-width="1"/>',
        f'  <text x="16" y="24" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="12" font-weight="600" fill="{theme["fg"]}">COMMUNITY PIXEL WALL ({cols}x{rows})</text>',
        f'  <text x="{w - 16}" y="24" text-anchor="end" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="12" fill="{theme["muted"]}">last painted by @{last_painter}</text>',
    ]

    for c in range(cols):
        cx = ox + c * (cell + gap) + cell / 2
        parts.append(
            f'  <text x="{cx:.1f}" y="{oy - 6}" text-anchor="middle" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="11" fill="{theme["muted"]}">{c}</text>'
        )

    for r in range(rows):
        ry = oy + r * (cell + gap)
        parts.append(
            f'  <text x="{ox - 12}" y="{ry + cell / 2 + 4:.1f}" text-anchor="end" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="11" fill="{theme["muted"]}">{r}</text>'
        )
        for c in range(cols):
            rx = ox + c * (cell + gap)
            color_name = pixels.get(f"{c},{r}")
            fill = PALETTE.get(color_name, theme["empty"]) if color_name else theme["empty"]
            parts.append(
                f'  <rect x="{rx}" y="{ry}" width="{cell}" height="{cell}" rx="5" fill="{fill}" stroke="{theme["border"]}" stroke-width="1"/>'
            )

    parts.append(
        f'  <text x="16" y="{h - 12}" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="11" fill="{theme["muted"]}">colors: cyan · coral · emerald · amber · violet · white · clear</text>'
    )
    parts.append("</svg>\n")
    return "\n".join(parts)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply-title", help="Issue title formatted as pixel:<x>,<y>,<color>")
    parser.add_argument("--actor", default="visitor", help="GitHub username of painter")
    args = parser.parse_args()

    root_dir = Path(__file__).resolve().parent.parent
    wall_dir = root_dir / "profile-pixel-wall"
    state_path = wall_dir / "wall-state.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))

    if args.apply_title is not None:
        m = TITLE_RE.match(args.apply_title.strip().lower())
        if not m:
            print("Invalid format. Expected: pixel:<x>,<y>,<color> (e.g. pixel:4,2,cyan)", file=sys.stderr)
            return 2
        x, y, color = int(m.group(1)), int(m.group(2)), m.group(3)
        cols, rows = int(state["cols"]), int(state["rows"])
        if not (0 <= x < cols and 0 <= y < rows):
            print(f"Coordinates out of bounds: x must be 0..{cols - 1}, y must be 0..{rows - 1}", file=sys.stderr)
            return 2
        if color != "clear" and color not in PALETTE:
            allowed = ", ".join(list(PALETTE.keys()) + ["clear"])
            print(f"Unknown color '{color}'. Allowed: {allowed}", file=sys.stderr)
            return 2

        pixels = state.setdefault("pixels", {})
        if color == "clear":
            pixels.pop(f"{x},{y}", None)
        else:
            pixels[f"{x},{y}"] = color
        state["last_painter"] = re.sub(r"[^a-zA-Z0-9_-]", "", args.actor)[:32] or "visitor"
        state_path.write_text(json.dumps(state, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    for theme in THEMES.values():
        svg = render_wall(state, theme)
        out_path = wall_dir / theme["filename"]
        out_path.write_text(svg, encoding="utf-8")
        print(f"wrote {out_path.relative_to(root_dir)} ({len(svg)} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
