#!/usr/bin/env python3
"""Generate standalone dark/light terminal telemetry SVGs from synced 3D contrib data."""

from __future__ import annotations

from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

SVG_NS = "http://www.w3.org/2000/svg"

THEMES = {
    "dark": {
        "filename": "telemetry-dark.svg",
        "bg": "#0d1117",
        "header_bg": "#161b22",
        "border": "#30363d",
        "fg": "#e6edf3",
        "muted": "#8b949e",
        "link": "#58a6ff",
        "ok": "#3fb950",
    },
    "light": {
        "filename": "telemetry-light.svg",
        "bg": "#ffffff",
        "header_bg": "#f6f8fa",
        "border": "#d0d7de",
        "fg": "#1f2328",
        "muted": "#656d76",
        "link": "#0969da",
        "ok": "#1a7f37",
    },
}


def parse_source_metrics(src_path: Path) -> tuple[list[tuple[str, int, str]], str, str]:
    """Read language counts, color hexes, and total contributions from profile-night-rainbow.svg."""
    tree = ET.parse(src_path)
    root = tree.getroot()

    langs: list[tuple[str, int, str]] = []
    for path_el in root.findall(f".//{{{SVG_NS}}}path"):
        title_el = path_el.find(f"{{{SVG_NS}}}title")
        if title_el is None or not title_el.text:
            continue
        m = re.match(r"^(.+?)\s+(\d+)$", title_el.text.strip())
        if not m:
            continue
        name, count = m.group(1), int(m.group(2))
        style = path_el.attrib.get("style", "")
        cm = re.search(r"fill:\s*(#[0-9a-fA-F]{3,6})", style)
        color = cm.group(1) if cm else "#58a6ff"
        langs.append((name, count, color))

    full_text = " ".join(t.strip() for t in root.itertext() if t and t.strip())
    contrib_m = re.search(r"(\d[\d,]*)\s+contributions", full_text)
    contribs = contrib_m.group(1) if contrib_m else "—"
    repo_m = re.search(r"Repo\s+(\d+)", full_text)
    repos = repo_m.group(1) if repo_m else "—"
    return langs, contribs, repos


def render_svg(
    theme: dict[str, str],
    langs: list[tuple[str, int, str]],
    contribs: str,
    repos: str,
) -> str:
    total = sum(c for _, c, _ in langs) or 1
    bar_x = 24.0
    bar_w = 712.0
    gap = 3.0
    usable = bar_w - gap * max(0, len(langs) - 1)

    bar_rects: list[str] = []
    legend_parts: list[str] = []
    cx = bar_x
    for idx, (name, count, color) in enumerate(langs):
        pct = count * 100.0 / total
        seg_w = max(8.0, usable * (count / total))
        if idx == len(langs) - 1:
            seg_w = max(4.0, (bar_x + bar_w) - cx)
        bar_rects.append(
            f'  <rect x="{cx:.1f}" y="128" width="{seg_w:.1f}" height="8" rx="4" fill="{color}"/>'
        )
        cx += seg_w + gap
        if idx < 4:
            legend_parts.append(f"{name} {round(pct)}%")

    legend_str = " · ".join(legend_parts)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="760" height="176" viewBox="0 0 760 176" role="img" aria-label="jh1nresh telemetry card">
  <rect x="0.5" y="0.5" width="759" height="175" rx="10" fill="{theme["bg"]}" stroke="{theme["border"]}" stroke-width="1"/>
  <path d="M1,10 Q1,1 10,1 L750,1 Q759,1 759,10 L759,34 L1,34 Z" fill="{theme["header_bg"]}"/>
  <line x1="1" y1="34" x2="759" y2="34" stroke="{theme["border"]}" stroke-width="1"/>
  <circle cx="20" cy="17.5" r="4.5" fill="{theme["ok"]}"/>
  <text x="34" y="21.5" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="12" font-weight="600" fill="{theme["fg"]}">jh1nresh://telemetry</text>
  <text x="738" y="21.5" text-anchor="end" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="12" fill="{theme["muted"]}">UTC+8 · auto-synced daily</text>

  <text x="24" y="60" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="12" fill="{theme["muted"]}">SHIPPING</text>
  <text x="24" y="85" font-family="-apple-system, BlinkMacSystemFont, Segoe UI, Helvetica, Arial, sans-serif" font-size="16" font-weight="600" fill="{theme["fg"]}">Savvy iOS + Web</text>
  <text x="24" y="105" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="12" fill="{theme["link"]}">savvy.jeezlabs.io</text>

  <line x1="254" y1="48" x2="254" y2="112" stroke="{theme["border"]}" stroke-width="1"/>
  <text x="274" y="60" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="12" fill="{theme["muted"]}">12M CONTRIBUTIONS</text>
  <text x="274" y="85" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="18" font-weight="600" fill="{theme["fg"]}">{contribs}</text>
  <text x="274" y="105" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="12" fill="{theme["muted"]}">across {repos} indexed repos</text>

  <line x1="510" y1="48" x2="510" y2="112" stroke="{theme["border"]}" stroke-width="1"/>
  <text x="530" y="60" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="12" fill="{theme["muted"]}">OPERATING RULE</text>
  <text x="530" y="85" font-family="-apple-system, BlinkMacSystemFont, Segoe UI, Helvetica, Arial, sans-serif" font-size="16" font-weight="600" fill="{theme["fg"]}">Proof-Gated</text>
  <text x="530" y="105" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="12" fill="{theme["muted"]}">tests &amp; receipts first</text>

{chr(10).join(bar_rects)}
  <text x="24" y="156" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="12" fill="{theme["muted"]}">{legend_str}</text>
</svg>
"""


def main() -> int:
    root_dir = Path(__file__).resolve().parent.parent
    src_path = root_dir / "profile-3d-contrib" / "profile-night-rainbow.svg"
    out_dir = root_dir / "profile-telemetry"
    out_dir.mkdir(parents=True, exist_ok=True)

    langs, contribs, repos = parse_source_metrics(src_path)
    for theme in THEMES.values():
        svg = render_svg(theme, langs, contribs, repos)
        out_path = out_dir / theme["filename"]
        out_path.write_text(svg, encoding="utf-8")
        print(f"wrote {out_path.relative_to(root_dir)} ({len(svg)} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
