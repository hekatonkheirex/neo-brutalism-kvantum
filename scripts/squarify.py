#!/usr/bin/env python3
"""Square off Kvantum KvGnome corner geometry for the Neo Brutalism theme.

KvGnome draws every rounded widget corner as a small curved <path> living
inside a canonical `<g id="*-topleft">` or `<g id="*-bottomleft">` group; the
top-right/bottom-right counterparts are `<use>` mirrors of those same groups
(matrix-flipped), so squaring the two canonical corners squares all four for
free. Each corner group stacks 2-3 paths (base fill, inner highlight, border
edge) that curve within a small bounding box. Replacing each path's `d` with
a solid rectangle over its own bounding box removes exactly the rounded
notch and nothing else -- the layered highlight/border still shows through
as nested flat squares instead of nested curves, which is the hard-edged
look Neo Brutalism wants.

Run once against upstream KvGnome/KvGnomeDark templates; the output is
checked into templates/ as this project's actual build input (geometry is
static, only color is regenerated per wallpaper by generate.py).
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

CORNER_GROUP_RE = re.compile(
    r'(<g[^>]*\bid="[a-zA-Z0-9_.-]+-(?:topleft|bottomleft|topright|bottomright)"[^>]*>)(.*?)(</g>)',
    re.DOTALL,
)
PATH_D_RE = re.compile(r'(<path\b[^>]*\bd=")([^"]*)(")')

NUMBER_RE = re.compile(r'[-+]?\d*\.?\d+(?:e[-+]?\d+)?', re.IGNORECASE)


def _numbers(s: str) -> list[float]:
    return [float(n) for n in NUMBER_RE.findall(s)]


def path_bbox(d: str) -> tuple[float, float, float, float] | None:
    """Loose (control-polygon) bounding box of a single-subpath M/L/H/V/C/Z path."""
    tokens = re.findall(r'[MLHVCZmlhvcz]|[-+]?\d*\.?\d+(?:e[-+]?\d+)?', d)
    if not tokens:
        return None

    xs: list[float] = []
    ys: list[float] = []
    cx = cy = 0.0
    sx = sy = 0.0
    cmd = None
    i = 0

    def take(n: int) -> list[float]:
        nonlocal i
        vals = [float(tokens[i + k]) for k in range(n)]
        i += n
        return vals

    while i < len(tokens):
        tok = tokens[i]
        if tok in "MLHVCZmlhvcz":
            cmd = tok
            i += 1
        if cmd in ("M", "m"):
            x, y = take(2)
            if cmd == "m":
                x, y = cx + x, cy + y
            cx, cy, sx, sy = x, y, x, y
            xs.append(x)
            ys.append(y)
            cmd = "L" if cmd == "M" else "l"
        elif cmd in ("L", "l"):
            x, y = take(2)
            if cmd == "l":
                x, y = cx + x, cy + y
            cx, cy = x, y
            xs.append(x)
            ys.append(y)
        elif cmd in ("H", "h"):
            (x,) = take(1)
            if cmd == "h":
                x = cx + x
            cx = x
            xs.append(x)
            ys.append(cy)
        elif cmd in ("V", "v"):
            (y,) = take(1)
            if cmd == "v":
                y = cy + y
            cy = y
            xs.append(cx)
            ys.append(y)
        elif cmd in ("C", "c"):
            x1, y1, x2, y2, x, y = take(6)
            if cmd == "c":
                x1, y1, x2, y2, x, y = cx + x1, cy + y1, cx + x2, cy + y2, cx + x, cy + y
            xs.extend([x1, x2, x])
            ys.extend([y1, y2, y])
            cx, cy = x, y
        elif cmd in ("Z", "z"):
            cx, cy = sx, sy
        else:
            return None

    if not xs:
        return None
    return min(xs), min(ys), max(xs), max(ys)


def squared_path_d(d: str) -> str | None:
    bbox = path_bbox(d)
    if bbox is None:
        return None
    x0, y0, x1, y1 = bbox
    if x1 - x0 < 1e-6 or y1 - y0 < 1e-6:
        return None
    return f"M {x0:.4f},{y0:.4f} H {x1:.4f} V {y1:.4f} H {x0:.4f} Z"


def squarify_svg(text: str) -> tuple[str, int]:
    replaced = 0

    def replace_group(match: re.Match[str]) -> str:
        nonlocal replaced
        open_tag, body, close_tag = match.group(1), match.group(2), match.group(3)

        def replace_path(pm: re.Match[str]) -> str:
            nonlocal replaced
            prefix, d, suffix = pm.group(1), pm.group(2), pm.group(3)
            squared = squared_path_d(d)
            if squared is None:
                return pm.group(0)
            replaced += 1
            return f"{prefix}{squared}{suffix}"

        new_body = PATH_D_RE.sub(replace_path, body)
        return f"{open_tag}{new_body}{close_tag}"

    new_text = CORNER_GROUP_RE.sub(replace_group, text)
    return new_text, replaced


CHECKBOX_RECT_RE = re.compile(
    r'(<rect\b[^>]*\bwidth="([\d.]+)"[^>]*\brx="([\d.]+)"[^>]*\bheight="([\d.]+)"[^>]*/>)'
)


def square_checkbox_rects(text: str) -> tuple[str, int]:
    """Zero out rx/ry on small square-ish rects (checkboxes) but leave
    genuine circles/pills alone (rx >= ~half the shorter side)."""
    squared = 0

    def repl(m: re.Match[str]) -> str:
        nonlocal squared
        whole, width, rx, height = m.group(1), float(m.group(2)), float(m.group(3)), float(m.group(4))
        shorter = min(width, height)
        if rx >= shorter * 0.4:
            return whole  # circle or pill end-cap, leave it round
        squared += 1
        new = re.sub(r'\brx="[\d.]+"', 'rx="0"', whole)
        if 'ry="' in new:
            new = re.sub(r'\bry="[\d.]+"', 'ry="0"', new)
        return new

    return CHECKBOX_RECT_RE.sub(repl, text), squared


STROKE_WIDTH_RE = re.compile(r'stroke-width:([\d.]+)')
STROKE_WIDTH_ATTR_RE = re.compile(r'\bstroke-width="([\d.]+)"')


def thicken_strokes(text: str, multiplier: float) -> tuple[str, int]:
    count = 0

    def repl(m: re.Match[str]) -> str:
        nonlocal count
        count += 1
        return f"stroke-width:{float(m.group(1)) * multiplier:.4f}"

    text = STROKE_WIDTH_RE.sub(repl, text)

    def repl_attr(m: re.Match[str]) -> str:
        nonlocal count
        count += 1
        return f'stroke-width="{float(m.group(1)) * multiplier:.4f}"'

    text = STROKE_WIDTH_ATTR_RE.sub(repl_attr, text)
    return text, count


def process(path: Path, stroke_multiplier: float) -> None:
    text = path.read_text()
    text, corners = squarify_svg(text)
    text, checkboxes = square_checkbox_rects(text)
    text, strokes = thicken_strokes(text, stroke_multiplier)
    path.write_text(text)
    print(f"{path.name}: squared {corners} corner paths, {checkboxes} checkbox rects, "
          f"thickened {strokes} strokes")


def main() -> None:
    if len(sys.argv) != 2:
        print("usage: squarify.py <templates-dir>", file=sys.stderr)
        raise SystemExit(2)
    templates_dir = Path(sys.argv[1])
    for svg_path in sorted(templates_dir.glob("*/*.svg")):
        process(svg_path, stroke_multiplier=1.8)


if __name__ == "__main__":
    main()
