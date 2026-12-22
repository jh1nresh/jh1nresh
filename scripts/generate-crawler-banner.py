#!/usr/bin/env python3
r"""Generate pure-SVG animated /[•]\ web-crawler hero banners (dark & light) for GitHub README.

Inspired by @rybinfx's procedural DOM crawler aesthetic:
- Rectangular cyan body with [•] eye dot following a smooth closed path across profile copy
- 8 articulated 2-bone IK legs (cyan segments + coral-pink knee/foot nodes) with alternating gait
- Synchronized word-level glitch boxes & highlight pulses triggered when feet plant near tokens
- 100% pure SVG SMIL (<animate> / <animateTransform>), zero JS, seamless infinite loop
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path
import sys
import xml.sax.saxutils as sax

W = 880
H = 236
DURATION = 10.0  # seconds per seamless loop
SAMPLES = 64     # keyframes around the closed loop (index 0 == index SAMPLES)

# Editorial profile lines (verified against facts.md & README.md)
LINES: list[list[tuple[str, str]]] = [
    # (token_text, style_kind: "title" | "accent" | "body" | "mono")
    [
        ("Jerry Chen", "title"),
        ("—", "muted"),
        ("Founder Engineer", "title"),
        ("/[•]\\", "mono"),
        ("Originally from Taiwan", "muted"),
    ],
    [
        ("Founder of", "body"),
        ("Savvy", "accent"),
        ("(private place-memory iOS app)", "body"),
        ("·", "muted"),
        ("Co-founder of", "body"),
        ("JeezLabs", "accent"),
    ],
    [
        ("Building", "body"),
        ("verifiable agent workflows", "accent"),
        ("with", "body"),
        ("clear permissions,", "body"),
        ("inspectable receipts,", "accent"),
        ("and", "body"),
        ("deterministic checks.", "accent"),
    ],
    [
        ("Native iOS", "mono"),
        ("SwiftUI", "body"),
        ("·", "muted"),
        ("Full-stack", "mono"),
        ("TypeScript", "body"),
        ("Next.js", "body"),
        ("·", "muted"),
        ("Onchain", "mono"),
        ("Solidity", "body"),
        ("Solana", "body"),
        ("Rust", "body"),
        ("Python", "body"),
    ],
    [
        ("Operating principle:", "muted"),
        ("model output remains a proposal", "body"),
        ("until", "muted"),
        ("tests, logs, code, or user evidence", "accent"),
        ("verifies it.", "body"),
    ],
]

THEMES = {
    "dark": {
        "filename": "crawler-dark.svg",
        "bg": "#0d1117",
        "border": "#21262d",
        "rule": "#1f2937",
        "title": "#f0f6fc",
        "body": "#8b949e",
        "muted": "#6e7681",
        "accent_text": "#79c0ff",
        "mono_text": "#58a6ff",
        "leg": "#56d8f5",
        "body_fill": "#0d1117",
        "body_stroke": "#56d8f5",
        "joint": "#ff4f7b",
        "glitch_cyan": "#56d8f5",
        "glitch_cyan_bg": "rgba(86,216,245,0.10)",
        "glitch_pink": "#ff4f7b",
        "glitch_pink_bg": "rgba(255,79,123,0.12)",
        "glitch_pill": "#3b82f6",
        "glitch_pill_text": "#f8fafc",
        "dot_grid": "#1b2230",
    },
    "light": {
        "filename": "crawler-light.svg",
        "bg": "#ffffff",
        "border": "#d0d7de",
        "rule": "#e5e7eb",
        "title": "#1f2328",
        "body": "#57606a",
        "muted": "#8c959f",
        "accent_text": "#0969da",
        "mono_text": "#0550ae",
        "leg": "#0284c7",
        "body_fill": "#ffffff",
        "body_stroke": "#0284c7",
        "joint": "#e11d48",
        "glitch_cyan": "#0284c7",
        "glitch_cyan_bg": "rgba(2,132,199,0.10)",
        "glitch_pink": "#e11d48",
        "glitch_pink_bg": "rgba(225,29,72,0.10)",
        "glitch_pill": "#2563eb",
        "glitch_pill_text": "#ffffff",
        "dot_grid": "#e8edf2",
    },
}


@dataclass
class Token:
    text: str
    kind: str
    x: float
    y: float  # baseline y
    w: float
    h: float
    glitch_style: str  # "cyan" | "pink" | "pill"
    hits: list[float]  # normalized times [0, 1) when spider foot lands near token


def estimate_width(text: str, font_size: float, mono: bool, bold: bool = False) -> float:
    if mono:
        return len(text) * font_size * 0.61
    narrow = set("ilI1.,·:;/|()[]'\"")
    wide = set("mwMW—")
    total = 0.0
    for ch in text:
        if ch in narrow:
            total += 0.30
        elif ch in wide:
            total += 0.78
        elif ch.isupper():
            total += 0.63
        elif ch == " ":
            total += 0.28
        else:
            total += 0.51
    return total * font_size * (1.04 if bold else 1.0)


def layout_tokens() -> list[Token]:
    tokens: list[Token] = []
    row_ys = [48.0, 92.0, 130.0, 168.0, 206.0]
    glitch_cycle = ["cyan", "pink", "pill", "cyan", "pill", "pink"]
    idx = 0

    for row_i, row in enumerate(LINES):
        x = 34.0
        y = row_ys[row_i]
        for text, kind in row:
            bold = False
            if row_i == 0 and kind == "title":
                fs = 19.0
                mono = False
                bold = True
            elif kind == "mono":
                fs = 12.5
                mono = True
            else:
                fs = 14.0
                mono = False
            w = estimate_width(text, fs, mono, bold)
            h = fs * 1.25
            gstyle = glitch_cycle[idx % len(glitch_cycle)]
            tokens.append(Token(text=text, kind=kind, x=x, y=y, w=w, h=h, glitch_style=gstyle, hits=[]))
            idx += 1
            x += w + (13.0 if row_i == 0 else 8.5)
    return tokens


def body_pose(u: float) -> tuple[float, float, float]:
    """Closed figure-8 / Lissajous cruise path across the text area. Returns (cx, cy, heading_rad)."""
    a = 2.0 * math.pi * u
    cx = 435.0 + 300.0 * math.sin(a)
    cy = 126.0 + 50.0 * math.sin(2.0 * a)
    dx = 300.0 * 2.0 * math.pi * math.cos(a)
    dy = 50.0 * 4.0 * math.pi * math.cos(2.0 * a)
    heading = math.atan2(dy, dx)
    return cx, cy, heading


def solve_ik_2bone(
    hx: float,
    hy: float,
    fx: float,
    fy: float,
    l1: float,
    l2: float,
    bend_sign: float,
) -> tuple[float, float, float, float]:
    """Analytical 2-bone IK from hip (hx, hy) to target foot (fx, fy). Returns (kx, ky, fx_clamped, fy_clamped)."""
    dx = fx - hx
    dy = fy - hy
    dist = math.hypot(dx, dy)
    max_reach = l1 + l2 - 0.5
    min_reach = abs(l1 - l2) + 2.0
    if dist < 1e-6:
        dist = 1e-6
    clamped = max(min_reach, min(max_reach, dist))
    ux, uy = dx / dist, dy / dist
    fx_c = hx + ux * clamped
    fy_c = hy + uy * clamped

    cos_a = (l1 * l1 + clamped * clamped - l2 * l2) / (2.0 * l1 * clamped)
    cos_a = max(-1.0, min(1.0, cos_a))
    sin_a = math.sqrt(max(0.0, 1.0 - cos_a * cos_a))

    # Perpendicular rotated by bend_sign
    px, py = -uy * bend_sign, ux * bend_sign
    kx = hx + (ux * cos_a + px * sin_a) * l1
    ky = hy + (uy * cos_a + py * sin_a) * l1
    return kx, ky, fx_c, fy_c


def fmt(v: float) -> str:
    return f"{v:.1f}"


def generate_animation_data(tokens: list[Token]):
    """Compute body trajectory, 8-leg alternating-gait IK tracks, and token contact windows."""
    # 8 legs: (side: -1 left / +1 right, local_x along body, local_y across body, target_x, target_y, phase_group)
    # Body local axes: +x forward (head), +y right
    leg_specs = [
        # Front pair (longest forward reach)
        (-1, 10.0, -7.0, 32.0, -44.0, 0),
        (1, 10.0, 7.0, 32.0, 44.0, 1),
        # Mid-front pair
        (-1, 3.5, -7.5, 10.0, -56.0, 1),
        (1, 3.5, 7.5, 10.0, 56.0, 0),
        # Mid-rear pair
        (-1, -3.5, -7.5, -14.0, -54.0, 0),
        (1, -3.5, 7.5, -14.0, 54.0, 1),
        # Rear pair
        (-1, -10.0, -7.0, -34.0, -42.0, 1),
        (1, -10.0, 7.0, -34.0, 42.0, 0),
    ]

    l1, l2 = 36.0, 40.0
    cycles = 8  # 8 full gait cycles per 10s loop -> crisp natural stepping speed

    # Precompute continuous unwrapped body poses (figure-8 has winding number 0 -> exact seamless loop!)
    body_xy: list[tuple[float, float]] = []
    body_deg: list[float] = []
    hips_per_leg: list[list[tuple[float, float]]] = [[] for _ in leg_specs]
    ideal_foots_per_leg: list[list[tuple[float, float]]] = [[] for _ in leg_specs]

    prev_heading: float | None = None
    for i in range(SAMPLES + 1):
        u = (i % SAMPLES) / SAMPLES
        cx, cy, raw_heading = body_pose(u)
        if prev_heading is None:
            heading = raw_heading
        else:
            diff = raw_heading - prev_heading
            while diff > math.pi:
                diff -= 2.0 * math.pi
            while diff < -math.pi:
                diff += 2.0 * math.pi
            heading = prev_heading + diff
        prev_heading = heading

        body_xy.append((cx, cy))
        body_deg.append(math.degrees(heading))
        ch, sh = math.cos(heading), math.sin(heading)
        for li, (side, lx, ly, tx, ty, _grp) in enumerate(leg_specs):
            hx = cx + lx * ch - ly * sh
            hy = cy + lx * sh + ly * ch
            fx = cx + tx * ch - ty * sh
            fy = cy + tx * sh + ty * ch
            hips_per_leg[li].append((hx, hy))
            ideal_foots_per_leg[li].append((fx, fy))

    assert abs(body_deg[-1] - body_deg[0]) < 1e-6, f"Non-zero winding: {body_deg[0]} vs {body_deg[-1]}"

    # Build cyclic alternating-gait foot trajectories:
    # Each cycle has 2 half-phases: stance (foot planted on ground!) and swing (foot steps to next anchor).
    # Because SAMPLES=64 and cycles=8, each cycle is exactly 8 frames (4 stance, 4 swing) -> exact periodic loop!
    frames_per_cycle = SAMPLES // cycles  # 8
    half = frames_per_cycle // 2          # 4

    leg_paths: list[list[str]] = [[] for _ in leg_specs]
    knee_x_vals: list[list[str]] = [[] for _ in leg_specs]
    knee_y_vals: list[list[str]] = [[] for _ in leg_specs]
    foot_x_vals: list[list[str]] = [[] for _ in leg_specs]
    foot_y_vals: list[list[str]] = [[] for _ in leg_specs]

    # Snap anchors gently onto nearby token centers when close so legs visibly land on words
    def snap_to_text(fx: float, fy: float) -> tuple[float, float, Token | None]:
        best_tok: Token | None = None
        best_d = 34.0
        best_pt = (fx, fy)
        for tok in tokens:
            if tok.kind == "muted" and len(tok.text) <= 2:
                continue
            tx = max(tok.x + 4.0, min(tok.x + tok.w - 4.0, fx))
            ty = tok.y - tok.h * 0.35
            d = math.hypot(tx - fx, ty - fy)
            if d < best_d:
                best_d = d
                best_tok = tok
                best_pt = (tx, ty)
        return best_pt[0], best_pt[1], best_tok

    for li, (side, _lx, _ly, _tx, _ty, grp) in enumerate(leg_specs):
        # Compute 8 planted anchor points for this leg (one per cycle)
        anchors: list[tuple[float, float, Token | None, int]] = []
        for c in range(cycles):
            # Midpoint of this leg's stance phase
            stance_start = (c * frames_per_cycle + grp * half) % SAMPLES
            stance_mid = (stance_start + half // 2) % SAMPLES
            ix, iy = ideal_foots_per_leg[li][stance_mid]
            ax, ay, tok = snap_to_text(ix, iy)
            anchors.append((ax, ay, tok, stance_start))
            if tok is not None:
                tok.hits.append(stance_start / SAMPLES)

        # Interpolate foot position for every frame i in 0..SAMPLES
        for i in range(SAMPLES + 1):
            frame = i % SAMPLES
            shifted = (frame - grp * half) % SAMPLES
            c = shifted // frames_per_cycle
            local = shifted % frames_per_cycle

            ax0, ay0, _, _ = anchors[c]
            ax1, ay1, _, _ = anchors[(c + 1) % cycles]

            if local < half:
                # Planted firmly on the text anchor!
                fx, fy = ax0, ay0
            else:
                # Smooth ease-in-out swing with slight outward lift
                p = (local - half) / half
                ease = 0.5 - 0.5 * math.cos(math.pi * p)
                arc = math.sin(math.pi * p) * 9.0
                fx = ax0 + (ax1 - ax0) * ease
                fy = ay0 + (ay1 - ay0) * ease - arc

            hx, hy = hips_per_leg[li][i]
            # Bend knee outward relative to side
            bend = -1.0 if side < 0 else 1.0
            kx, ky, fx_c, fy_c = solve_ik_2bone(hx, hy, fx, fy, l1, l2, bend)
            leg_paths[li].append(f"M{fmt(hx)},{fmt(hy)} L{fmt(kx)},{fmt(ky)} L{fmt(fx_c)},{fmt(fy_c)}")
            knee_x_vals[li].append(fmt(kx))
            knee_y_vals[li].append(fmt(ky))
            foot_x_vals[li].append(fmt(fx_c))
            foot_y_vals[li].append(fmt(fy_c))

    return body_xy, body_deg, leg_paths, knee_x_vals, knee_y_vals, foot_x_vals, foot_y_vals


def build_opacity_pulse(hits: list[float]) -> tuple[str, str] | None:
    """Build SMIL keyTimes + values for crisp temporary glitch boxes synchronized to foot hits."""
    if not hits:
        return None
    # Deduplicate hits that are very close
    sorted_hits = sorted(set(round(h % 1.0, 4) for h in hits))
    merged: list[float] = []
    for h in sorted_hits:
        if not merged or h - merged[-1] >= 0.08:
            merged.append(h)

    # Sample pulse curve across 64 uniform bins for crisp ~0.45s flash per footstep
    bins = 64
    times: list[str] = []
    vals: list[str] = []
    for b in range(bins + 1):
        t = b / bins
        active = False
        for h in merged:
            dt = (t - h) % 1.0
            if dt <= 0.045:
                active = True
                break
        times.append(f"{t:.3f}".rstrip("0").rstrip(".") or "0")
        vals.append("1" if active else "0")
    return ";".join(times), ";".join(vals)


def render_svg(theme: dict[str, str], tokens: list[Token], anim_data) -> str:
    body_xy, body_deg, leg_paths, knee_x, knee_y, foot_x, foot_y = anim_data
    dur = f"{DURATION:.1f}s"

    parts: list[str] = []
    parts.append(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
        f'aria-label="Jerry Chen — Founder Engineer web crawler header animation">'
    )
    parts.append("<defs>")
    parts.append(
        f'  <pattern id="dotgrid" width="24" height="24" patternUnits="userSpaceOnUse">'
        f'<circle cx="1" cy="1" r="0.8" fill="{theme["dot_grid"]}"/></pattern>'
    )
    parts.append("</defs>")
    parts.append(
        "<style>\n"
        '  .t-title { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; font-size: 19px; font-weight: 600; }\n'
        '  .t-body  { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; font-size: 14px; font-weight: 400; }\n'
        '  .t-mono  { font-family: ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, monospace; font-size: 12.5px; font-weight: 500; }\n'
        "</style>"
    )

    # Card background + subtle dot grid + header rule
    parts.append(
        f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="10" fill="{theme["bg"]}" stroke="{theme["border"]}" stroke-width="1"/>'
    )
    parts.append(f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="9.5" fill="url(#dotgrid)"/>')
    parts.append(f'<line x1="34" y1="64" x2="{W - 34}" y2="64" stroke="{theme["rule"]}" stroke-width="1"/>')

    # Render editorial text + synchronized glitch overlays
    parts.append('<g id="copy">')
    for tok in tokens:
        escaped = sax.escape(tok.text)
        if tok.kind == "title":
            cls, fill = "t-title", theme["title"]
        elif tok.kind == "accent":
            cls, fill = "t-body", theme["accent_text"]
        elif tok.kind == "mono":
            cls, fill = "t-mono", theme["mono_text"]
        else:
            cls, fill = "t-body", theme["muted"] if tok.kind == "muted" else theme["body"]

        pulse = build_opacity_pulse(tok.hits)
        if pulse is not None:
            kt, kv = pulse
            rx = tok.x - 4.0
            ry = tok.y - tok.h * 0.80
            rw = tok.w + 8.0
            rh = tok.h * 1.06
            if tok.glitch_style == "cyan":
                parts.append(
                    f'  <rect x="{fmt(rx)}" y="{fmt(ry)}" width="{fmt(rw)}" height="{fmt(rh)}" rx="2" '
                    f'fill="{theme["glitch_cyan_bg"]}" stroke="{theme["glitch_cyan"]}" stroke-width="1.2" opacity="0">'
                    f'<animate attributeName="opacity" values="{kv}" keyTimes="{kt}" dur="{dur}" calcMode="discrete" repeatCount="indefinite"/></rect>'
                )
            elif tok.glitch_style == "pink":
                parts.append(
                    f'  <rect x="{fmt(rx)}" y="{fmt(ry)}" width="{fmt(rw)}" height="{fmt(rh)}" rx="2" '
                    f'fill="{theme["glitch_pink_bg"]}" stroke="{theme["glitch_pink"]}" stroke-width="1.2" opacity="0">'
                    f'<animate attributeName="opacity" values="{kv}" keyTimes="{kt}" dur="{dur}" calcMode="discrete" repeatCount="indefinite"/></rect>'
                )
            else:
                parts.append(
                    f'  <rect x="{fmt(rx)}" y="{fmt(ry)}" width="{fmt(rw)}" height="{fmt(rh)}" rx="3" '
                    f'fill="{theme["glitch_pill"]}" opacity="0">'
                    f'<animate attributeName="opacity" values="{kv}" keyTimes="{kt}" dur="{dur}" calcMode="discrete" repeatCount="indefinite"/></rect>'
                )

        parts.append(f'  <text x="{fmt(tok.x)}" y="{fmt(tok.y)}" class="{cls}" fill="{fill}">{escaped}</text>')

        if pulse is not None and tok.glitch_style == "pill":
            kt, kv = pulse
            parts.append(
                f'  <text x="{fmt(tok.x)}" y="{fmt(tok.y)}" class="{cls}" fill="{theme["glitch_pill_text"]}" opacity="0">{escaped}'
                f'<animate attributeName="opacity" values="{kv}" keyTimes="{kt}" dur="{dur}" calcMode="discrete" repeatCount="indefinite"/></text>'
            )
    parts.append("</g>")

    # Render procedural IK spider /[•]\
    parts.append('<g id="crawler">')
    for li in range(len(leg_paths)):
        d_vals = ";".join(leg_paths[li])
        parts.append(
            f'  <path d="{leg_paths[li][0]}" fill="none" stroke="{theme["leg"]}" stroke-width="1.75" '
            f'stroke-linecap="round" stroke-linejoin="round">'
            f'<animate attributeName="d" values="{d_vals}" dur="{dur}" repeatCount="indefinite"/></path>'
        )

    # Spider body: sleek cyan-outlined rectangle with [•] eye dot
    parts.append(f'  <g transform="translate({fmt(body_xy[0][0])} {fmt(body_xy[0][1])})">')
    parts.append(
        f'    <animateTransform attributeName="transform" type="translate" '
        f'values="{";".join(f"{fmt(x)} {fmt(y)}" for x, y in body_xy)}" '
        f'dur="{dur}" repeatCount="indefinite"/>'
    )
    parts.append(f'    <g transform="rotate({fmt(body_deg[0])})">')
    parts.append(
        f'      <animateTransform attributeName="transform" type="rotate" '
        f'values="{";".join(fmt(d) for d in body_deg)}" '
        f'dur="{dur}" repeatCount="indefinite"/>'
    )
    parts.append(
        f'      <rect x="-13" y="-8.5" width="26" height="17" rx="1.5" '
        f'fill="{theme["body_fill"]}" stroke="{theme["body_stroke"]}" stroke-width="1.8"/>'
    )
    parts.append(f'      <circle cx="5.5" cy="0" r="2.7" fill="{theme["body_stroke"]}"/>')
    parts.append("    </g>")
    parts.append("  </g>")

    # Coral-pink knee and foot joints (drawn on top of cyan legs for crisp rybinfx contrast)
    for li in range(len(leg_paths)):
        kx_vals = ";".join(knee_x[li])
        ky_vals = ";".join(knee_y[li])
        fx_vals = ";".join(foot_x[li])
        fy_vals = ";".join(foot_y[li])
        parts.append(
            f'  <circle cx="{knee_x[li][0]}" cy="{knee_y[li][0]}" r="2.1" fill="{theme["joint"]}">'
            f'<animate attributeName="cx" values="{kx_vals}" dur="{dur}" repeatCount="indefinite"/>'
            f'<animate attributeName="cy" values="{ky_vals}" dur="{dur}" repeatCount="indefinite"/></circle>'
        )
        parts.append(
            f'  <circle cx="{foot_x[li][0]}" cy="{foot_y[li][0]}" r="2.6" fill="{theme["joint"]}">'
            f'<animate attributeName="cx" values="{fx_vals}" dur="{dur}" repeatCount="indefinite"/>'
            f'<animate attributeName="cy" values="{fy_vals}" dur="{dur}" repeatCount="indefinite"/></circle>'
        )
    parts.append("</g>")
    parts.append("</svg>\n")
    return "\n".join(parts)


def main() -> int:
    root_dir = Path(__file__).resolve().parent.parent
    out_dir = root_dir / "profile-banner"
    out_dir.mkdir(parents=True, exist_ok=True)

    tokens = layout_tokens()
    anim_data = generate_animation_data(tokens)

    hit_count = sum(1 for t in tokens if t.hits)
    print(f"tokens={len(tokens)} touched_tokens={hit_count}")

    for name, theme in THEMES.items():
        svg = render_svg(theme, tokens, anim_data)
        out_path = out_dir / theme["filename"]
        out_path.write_text(svg, encoding="utf-8")
        print(f"wrote {out_path.relative_to(root_dir)} ({len(svg)} bytes)")

    return 0


if __name__ == "__main__":
    sys.exit(main())
