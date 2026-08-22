# Neo Brutalism Kvantum Theme

A Qt6 Kvantum theme matching Quickshell's `themeStyle: "neo-brutalism"` and
its GTK companion, [`../neo-brutalism-theme`](../neo-brutalism-theme): squared
widget corners, thicker ink borders, and flatter shadows on top of Material 3
roles. Colors are matugen-derived, same as Material 3 -- Neo Brutalism isn't
a fixed brand palette like Nothing, it's the same wallpaper-driven M3 roles
rendered with hard-edged geometry instead of soft rounded corners.

Built on [`../material3-expressive-kvantum`](../material3-expressive-kvantum)'s
`KvGnome`/`KvGnomeDark` templates and its `generate.py` color pipeline
(`accent_dict(get_matugen_palette())`, the single "Dynamic" accent) -- see
[NOTICE.md](NOTICE.md). The hard-edged geometry is a one-time transform
(`scripts/squarify.py`) baked into `templates/` up front, the same way
`neo-brutalism-theme` layers its geometry on as a CSS overlay: color is
regenerated per wallpaper, geometry is not.

- `Neo-Brutalism` (light)
- `Neo-Brutalism-Dark` (dark)

## Build and validate

Requires Python 3 and `ripgrep` (`rg`).

```sh
make build
make test
make eval
```

`make test` is the fast deterministic gate: it rebuilds the theme and asserts
the Kvantum config contract, valid SVG, and squared corner geometry (no
curve commands survive inside any corner group). `make eval` checks text and
highlight contrast ratios against the live wallpaper-derived palette.

## Install

```sh
make install
```

Builds and installs both themes to `~/.config/Kvantum/`. To install
elsewhere:

```sh
make build
./scripts/install.sh --dest ~/.local/share/Kvantum
```

Select `Neo-Brutalism` or `Neo-Brutalism-Dark` in Kvantum Manager
(`kvantummanager --set Neo-Brutalism-Dark`), or switch Quickshell's
Appearance tab to Neo Brutalism and let `sync-theme-mode.sh` do it --
`~/.local/bin/sync-theme-mode.sh` already looks for exactly these two names
under `UI_STYLE=neo-brutalism` and will stop degrading to the Material 3 Qt
style once this theme is installed. Wire this project into
`~/.local/bin/generate-all-themes.sh` alongside the other theme generators
(`--no-install` + explicit `--output`, or the default install-in-place call)
so a wallpaper change regenerates it automatically.

Qt applications must use the Kvantum style, e.g. `QT_STYLE_OVERRIDE=kvantum`,
or via `qt6ct` (already set by `sync-theme-mode.sh` when Neo Brutalism is
selected).

## How the geometry transform works

`scripts/squarify.py` runs once against upstream `KvGnome`/`KvGnomeDark` and
its output is what's checked into `templates/` here (not re-run at build
time -- geometry is static, only color changes per wallpaper):

- **Corners.** Kvantum draws each rounded corner as a curved `<path>` inside
  a canonical `<g id="*-topleft">` / `<g id="*-bottomleft">` group; the
  top-right/bottom-right counterparts are `<use>` mirrors of those same two
  groups, so squaring the two canonical corners squares all four for free.
  Each corner group stacks 2-3 layered paths (fill, inner highlight, border
  edge); the script replaces every path's `d` with a solid rectangle over
  its own bounding box, which removes exactly the rounded notch and leaves
  the layered highlight/border showing through as nested flat squares
  instead of nested curves.
- **Checkboxes.** Small square-ish `<rect rx="...">` elements (checkbox
  indicators) get `rx="0"`. Genuinely round shapes -- radio button ellipses,
  the dial knob, the splitter grip pill -- are left alone: the script only
  zeroes `rx` when it's under ~40% of the shorter side, i.e. a rounded
  corner rather than a semicircular cap.
- **Borders.** All `stroke-width` values (attribute and CSS-style) are
  multiplied by 1.8 for a visibly thicker ink border.

Verified by rendering individual corner/checkbox elements with
`rsvg-convert -i <id>` before and after -- see `tests/gate.sh` for the
scripted version of that check (asserts no `C`/`c` curve command survives
inside a corner group).

## Notes

- **Shadows are flattened, not made hard-offset.** Kvantum's menu/tooltip
  shadow softness comes from radial-gradient opacity fades baked into the
  shadow SVG assets, not an SVG blur filter -- there's no filter to strip.
  `generate.py` turns `menu_shadow_depth`/`tooltip_shadow_depth` down from
  the base engine's 6 to 2, which crops the fade shorter and reads flatter,
  but it is not the true hard, no-blur offset shadow that
  `neo-brutalism-theme`'s GTK CSS overlay achieves. Getting a real offset
  shadow would mean hand-building new shadow SVG assets (solid fill,
  translated, no gradient) -- out of scope here, same tradeoff
  `nothing-kvantum` already documented for its own corner radii. If wanted
  later, the shadow pieces live at `*-shadow-{top,bottom}{,left,right}` in
  each template SVG.
- **Interior edge bars keep a faint gradient.** Only corners are flattened
  to solid fills; the straight edge/interior pieces (`btn-normal-left`,
  `-top`, etc.) still use KvGnome's original subtle linear-gradient bevel.
  Rendered side by side (`tests/gate.sh`'s corner check plus a manual
  `rsvg-convert` crop) the two blend without a visible seam, so this was
  left as-is rather than flattening gradients theme-wide.
- **Font is handled outside this project**, same as the GTK companion:
  `sync-theme-mode.sh` sets JetBrains Mono in `qt6ct.conf` when
  `UI_STYLE=neo-brutalism`, independent of which Kvantum theme is active.

## Source layout

- `templates/`: squared KvGnome/KvGnomeDark geometry (build input).
- `scripts/squarify.py`: the one-time geometry transform (rerun only if
  upstream `material3-expressive-kvantum` templates change).
- `generate.py`: matugen-derived color compiler, mirrors
  `material3-expressive-kvantum`'s pipeline.
- `scripts/install.sh`: builds and installs to `~/.config/Kvantum` (or
  `--dest`).
- `tests/gate.sh`: local build gate.
- `evals/theme-contract.sh`: contrast eval against the live palette.

See [NOTICE.md](NOTICE.md) for the derivative-work notice and
[LICENSE](LICENSE) (GPL-3.0, inherited from the Kvantum `KvGnome` baseline).
