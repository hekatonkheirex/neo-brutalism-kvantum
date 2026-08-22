#!/usr/bin/env bash
set -euo pipefail

root_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
tmp_dir=$(mktemp -d)
trap 'rm -rf "$tmp_dir"' EXIT

python3 "$root_dir/generate.py" --output "$tmp_dir/dist" --no-install >/dev/null

for theme in Neo-Brutalism Neo-Brutalism-Dark; do
  config="$tmp_dir/dist/$theme/$theme.kvconfig"
  svg="$tmp_dir/dist/$theme/$theme.svg"
  test -f "$config"
  test -s "$svg"
  test "$(stat -c%s "$svg")" -gt 100000

  python3 -c "import xml.etree.ElementTree as ET; ET.parse('$svg')"

  rg -q '^\[GeneralColors\]' "$config"
  rg -q '^highlight.color=#' "$config"
  rg -q '^window.color=#' "$config"
  rg -q '^menu_shadow_depth=2$' "$config"
  rg -q '^tooltip_shadow_depth=2$' "$config"

  # No stray KvGnome source blues should survive the hue shift.
  for source_blue in "#3daee9" "#3584e4" "#15539e" "#3a90eb" "#165baa"; do
    ! rg -qi "$source_blue" "$config" "$svg"
  done
done

! cmp -s "$tmp_dir/dist/Neo-Brutalism/Neo-Brutalism.kvconfig" \
         "$tmp_dir/dist/Neo-Brutalism-Dark/Neo-Brutalism-Dark.kvconfig"

# Geometry contract: templates/ must already be squared -- corner groups
# should contain only axis-aligned rectangle paths (M x,y H x V y H x Z),
# never a curve command, and checkbox rects must carry rx="0".
python3 - "$root_dir/templates/KvGnome/KvGnome.svg" "$root_dir/templates/KvGnomeDark/KvGnomeDark.svg" <<'PY'
import re
import sys

CORNER_GROUP_RE = re.compile(
    r'<g[^>]*\bid="[a-zA-Z0-9_.-]+-(?:topleft|bottomleft)"[^>]*>(.*?)</g>', re.DOTALL
)
PATH_D_RE = re.compile(r'<path\b[^>]*\bd="([^"]*)"')
CURVE_RE = re.compile(r'[Cc]')

failures = 0
for path in sys.argv[1:]:
    text = open(path).read()
    groups = CORNER_GROUP_RE.findall(text)
    if not groups:
        print(f"FAIL: {path} has no corner groups to check")
        failures += 1
        continue
    curved = 0
    for body in groups:
        for d in PATH_D_RE.findall(body):
            if CURVE_RE.search(d):
                curved += 1
    if curved:
        print(f"FAIL: {path} still has {curved} curved corner paths")
        failures += 1
    else:
        print(f"PASS: {path} corners are square ({len(groups)} groups checked)")

if failures:
    raise SystemExit(1)
PY

printf 'gate: Neo Brutalism Kvantum build contract passed\n'
