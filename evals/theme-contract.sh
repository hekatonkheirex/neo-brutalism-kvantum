#!/usr/bin/env bash
set -euo pipefail

root_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
tmp_dir=$(mktemp -d)
trap 'rm -rf "$tmp_dir"' EXIT

python3 "$root_dir/generate.py" --output "$tmp_dir/dist" --no-install >/dev/null

python3 - "$tmp_dir/dist" <<'PY'
import re
import sys

dist = sys.argv[1]


def read_colors(theme):
    path = f"{dist}/{theme}/{theme}.kvconfig"
    text = open(path).read()
    colors = {}
    in_section = False
    for line in text.splitlines():
        stripped = line.strip()
        if stripped == "[GeneralColors]":
            in_section = True
            continue
        if stripped.startswith("[") and in_section:
            in_section = False
        if in_section and "=" in line:
            key, val = line.split("=", 1)
            colors[key.strip()] = val.strip()
    return colors


def luminance(hexvalue):
    hexvalue = hexvalue.lstrip("#")[:6]
    channels = [int(hexvalue[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(fg, bg):
    a, b = sorted((luminance(fg), luminance(bg)), reverse=True)
    return (a + 0.05) / (b + 0.05)


failures = 0
for theme in ("Neo-Brutalism", "Neo-Brutalism-Dark"):
    colors = read_colors(theme)
    text_ratio = contrast(colors["text.color"], colors["window.color"])
    highlight_ratio = contrast(colors["highlight.text.color"], colors["highlight.color"])

    if text_ratio < 4.5:
        print(f"FAIL: {theme} text.color on window.color is {text_ratio:.2f}:1, expected >= 4.5:1")
        failures += 1
    else:
        print(f"PASS: {theme} text.color on window.color is {text_ratio:.2f}:1")

    if highlight_ratio < 3.0:
        print(f"FAIL: {theme} highlight.text.color on highlight.color is {highlight_ratio:.2f}:1, expected >= 3.0:1")
        failures += 1
    else:
        print(f"PASS: {theme} highlight.text.color on highlight.color is {highlight_ratio:.2f}:1")

if failures:
    raise SystemExit(1)
PY

printf 'eval: dynamic palette contrast contract passed\n'
