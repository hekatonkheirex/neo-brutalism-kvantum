#!/usr/bin/env python3
"""Build the Neo Brutalism Kvantum theme pair: Neo-Brutalism (light) and
Neo-Brutalism-Dark (dark).

Colors are matugen-derived, same pipeline as ../material3-expressive-kvantum
(accent_dict(get_matugen_palette()) with the single "Dynamic" accent) --
Neo Brutalism isn't a fixed brand palette, it's the same wallpaper-driven
M3 roles rendered on hard-edged geometry. The geometry itself (squared
corners, thicker ink borders) is baked once into templates/KvGnome{,Dark}
by scripts/squarify.py and is not touched here; this script only recolors.
"""
from __future__ import annotations

import argparse
import colorsys
import os
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, os.path.expanduser("~/Projects/material3-expressive-shared"))
from palette import get_matugen_palette, accent_dict  # noqa: E402

ROOT = Path(__file__).resolve().parent
TEMPLATES = ROOT / "templates"

# Kvantum shadow SVG assets fade via gradient opacity, not a blur filter, so
# depth is the only lever this repo has over shadow softness without a full
# rebuild of the shadow assets themselves (see README Notes). Cut it down
# from the base engine's 6 to keep menus/tooltips crisp instead of hazy.
SHADOW_DEPTH = 2


def hex_to_rgb(hex_str: str) -> tuple[int, ...]:
    hex_str = hex_str.lstrip("#")
    if len(hex_str) == 3:
        hex_str = "".join(c * 2 for c in hex_str)
    if len(hex_str) == 8:
        return tuple(int(hex_str[i:i + 2], 16) for i in (0, 2, 4)) + (int(hex_str[6:8], 16),)
    return tuple(int(hex_str[i:i + 2], 16) for i in (0, 2, 4))


def rgb_to_hex(rgb: tuple[float, ...]) -> str:
    if len(rgb) == 4:
        return "#{:02x}{:02x}{:02x}{:02x}".format(*(int(round(x)) for x in rgb))
    return "#{:02x}{:02x}{:02x}".format(*(int(round(x)) for x in rgb))


def shift_hue(hex_color: str, target_hue_degrees: float) -> str:
    """Rotate a hex color onto target_hue if it's in KvGnome's highlight-blue range."""
    try:
        rgb_tup = hex_to_rgb(hex_color)
    except ValueError:
        return hex_color

    rgb = rgb_tup[:3]
    alpha = rgb_tup[3] if len(rgb_tup) == 4 else None

    r, g, b = (x / 255.0 for x in rgb)
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    h_deg = h * 360.0

    known_blues = {
        "#3daee9", "#3f67a5", "#1688c6", "#7ddcff", "#1687a7", "#2d82ad",
        "#517bbb", "#5f86c1", "#345588", "#395e97", "#35588d", "#0057ae",
    }
    if (180 <= h_deg <= 245 and s > 0.1) or hex_color.lower() in known_blues:
        new_h = target_hue_degrees / 360.0
        new_r, new_g, new_b = colorsys.hls_to_rgb(new_h, l, s)
        new_rgb = (new_r * 255.0, new_g * 255.0, new_b * 255.0)
        if alpha is not None:
            new_rgb += (alpha,)
        return rgb_to_hex(new_rgb)

    return hex_color


HEX_RE = re.compile(r"#([a-fA-F0-9]{8}|[a-fA-F0-9]{6}|[a-fA-F0-9]{3})")


def recolor_text(text: str, target_hue_degrees: float) -> str:
    return HEX_RE.sub(lambda m: shift_hue(m.group(0), target_hue_degrees), text)


def update_kvconfig_colors(content: str, palette: dict, is_dark: bool) -> str:
    mode = "dark" if is_dark else "light"
    p = palette[mode]

    color_map = {
        "window.color": p["background"],
        "base.color": p["surface_container_lowest"],
        "alt.base.color": p["surface_container_low"],
        "button.color": p["surface_container_high"],
        "light.color": p["surface_container_highest"],
        "mid.light.color": p["surface_container_high"],
        "dark.color": p["outline"],
        "mid.color": p["outline_variant"],
        "highlight.color": p["primary"],
        "inactive.highlight.color": p["primary_container"],
        "text.color": p["on_surface"],
        "window.text.color": p["on_surface"],
        "button.text.color": p["on_surface"],
        "disabled.text.color": p["outline"] + "73",
        "tooltip.text.color": p["surface"],
        "highlight.text.color": p["on_primary"],
        "link.color": p["primary"],
        "link.visited.color": p["tertiary"],
        "inactive.window.color": p["background"],
        "inactive.base.color": p["surface_container_lowest"],
        "inactive.alt.base.color": p["surface_container_low"],
        "inactive.highlight.color": p["primary_container"],
        "inactive.text.color": p["on_surface"] + "8c",
        "inactive.window.text.color": p["on_surface"] + "78",
        "progress.indicator.text.color": "#FFFFFF" if is_dark else "#000000",
    }

    lines = content.split("\n")
    in_general_colors = False
    for i, line in enumerate(lines):
        stripped = line.strip()
        if stripped == "[GeneralColors]":
            in_general_colors = True
            continue
        elif stripped.startswith("[") and in_general_colors:
            in_general_colors = False

        if in_general_colors and "=" in line:
            key, _ = line.split("=", 1)
            key = key.strip()
            if key in color_map:
                lines[i] = f"{key}={color_map[key]}"
        elif stripped.startswith("menu_shadow_depth="):
            lines[i] = f"menu_shadow_depth={SHADOW_DEPTH}"
        elif stripped.startswith("tooltip_shadow_depth="):
            lines[i] = f"tooltip_shadow_depth={SHADOW_DEPTH}"

    return "\n".join(lines)


def build_theme(name: str, template_dir: Path, palette: dict, hue: float, is_dark: bool, output: Path) -> None:
    config_path = template_dir / f"{template_dir.name}.kvconfig"
    svg_path = template_dir / f"{template_dir.name}.svg"
    if not config_path.is_file() or not svg_path.is_file():
        raise FileNotFoundError(f"Missing Kvantum template: {template_dir}")

    destination = output / name
    destination.mkdir(parents=True, exist_ok=True)

    cfg = update_kvconfig_colors(config_path.read_text(), palette, is_dark=is_dark)
    cfg = recolor_text(cfg, hue)
    svg = recolor_text(svg_path.read_text(), hue)

    (destination / f"{name}.kvconfig").write_text(cfg)
    (destination / f"{name}.svg").write_text(svg)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    parser.add_argument("--no-install", action="store_true",
                         help="Skip copying the build into ~/.config/Kvantum")
    args = parser.parse_args()

    if not (TEMPLATES / "KvGnome").is_dir() or not (TEMPLATES / "KvGnomeDark").is_dir():
        print("Error: Could not find Kvantum templates KvGnome or KvGnomeDark!", file=sys.stderr)
        raise SystemExit(1)

    dynamic = accent_dict(get_matugen_palette())["Dynamic"]
    hue = dynamic["hue"]

    if args.output.exists():
        shutil.rmtree(args.output)
    args.output.mkdir(parents=True)

    print(f"Generating Neo Brutalism Kvantum theme (Hue {hue}°)...")
    build_theme("Neo-Brutalism", TEMPLATES / "KvGnome", dynamic, hue, is_dark=False, output=args.output)
    build_theme("Neo-Brutalism-Dark", TEMPLATES / "KvGnomeDark", dynamic, hue, is_dark=True, output=args.output)

    if args.no_install:
        print(f"Built Neo-Brutalism and Neo-Brutalism-Dark in {args.output}.")
        return

    kvantum_user_dir = Path(os.path.expanduser("~/.config/Kvantum"))
    kvantum_user_dir.mkdir(parents=True, exist_ok=True)
    print(f"Installing generated Kvantum themes to {kvantum_user_dir}...")
    for item in os.listdir(args.output):
        src_path = args.output / item
        dest_path = kvantum_user_dir / item
        if dest_path.exists():
            shutil.rmtree(dest_path)
        shutil.copytree(src_path, dest_path)
        print(f" - Installed {item}")

    print("Neo Brutalism Kvantum theme generation complete!")


if __name__ == "__main__":
    main()
