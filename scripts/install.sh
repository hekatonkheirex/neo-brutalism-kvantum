#!/usr/bin/env bash
set -euo pipefail

destination="${HOME}/.config/Kvantum"
if [[ $# -eq 2 && $1 == "--dest" ]]; then
  destination=$2
elif [[ $# -ne 0 ]]; then
  printf '%s\n' 'Usage: install.sh [--dest PATH]' >&2
  exit 2
fi

root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
python3 "$root/generate.py" --output "$root/dist" --no-install
for theme in Neo-Brutalism Neo-Brutalism-Dark; do
  mkdir -p "$destination"
  rm -rf "$destination/$theme"
  cp -a "$root/dist/$theme" "$destination/$theme"
done
printf 'Installed Neo-Brutalism and Neo-Brutalism-Dark in %s\n' "$destination"
