#!/usr/bin/env python3
"""Extract the language donut chart from github-profile-3d-contrib SVG into standalone dark/light SVGs."""

from __future__ import annotations

import copy
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

SVG_NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", SVG_NS)

THEMES = {
    "dark": {
        "filename": "languages-dark.svg",
        "fg": "#e6edf3",
        "stroke_bg": "#0d1117",
    },
    "light": {
        "filename": "languages-light.svg",
        "fg": "#1f2328",
        "stroke_bg": "#ffffff",
    },
}


def find_language_group(root: ET.Element) -> ET.Element:
    for child in root:
        if child.tag != f"{{{SVG_NS}}}g":
            continue
        has_slices = child.find(f".//{{{SVG_NS}}}path/{{{SVG_NS}}}title") is not None
        has_legend = child.find(f".//{{{SVG_NS}}}rect") is not None and child.find(
            f".//{{{SVG_NS}}}text"
        ) is not None
        if has_slices and has_legend:
            return child
    raise RuntimeError("Could not locate language donut group in source SVG")


def build_standalone_svg(group: ET.Element, fg: str, stroke_bg: str) -> str:
    svg = ET.Element(
        f"{{{SVG_NS}}}svg",
        {
            "width": "460",
            "height": "284",
            "viewBox": "0 0 460 284",
        },
    )
    style = ET.SubElement(svg, f"{{{SVG_NS}}}style")
    style.text = (
        '* { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Ubuntu", "Helvetica", "Arial", sans-serif; }\n'
        f".fill-fg {{ fill: {fg}; }}\n"
        f".stroke-bg {{ stroke: {stroke_bg}; }}\n"
    )
    cloned = copy.deepcopy(group)
    cloned.set("transform", "translate(12, 12)")
    svg.append(cloned)
    return ET.tostring(svg, encoding="unicode") + "\n"


def main() -> int:
    root_dir = Path(__file__).resolve().parent.parent
    src_path = root_dir / "profile-3d-contrib" / "profile-night-rainbow.svg"
    out_dir = root_dir / "profile-languages"
    out_dir.mkdir(parents=True, exist_ok=True)

    tree = ET.parse(src_path)
    group = find_language_group(tree.getroot())

    for theme in THEMES.values():
        content = build_standalone_svg(group, theme["fg"], theme["stroke_bg"])
        out_path = out_dir / theme["filename"]
        out_path.write_text(content, encoding="utf-8")
        print(f"wrote {out_path.relative_to(root_dir)} ({len(content)} bytes)")

    return 0


if __name__ == "__main__":
    sys.exit(main())
