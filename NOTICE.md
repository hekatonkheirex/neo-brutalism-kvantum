# Material 3 Expressive Kvantum baseline notice

Neo Brutalism Kvantum derives its widget layout and SVG asset baseline from
the local `material3-expressive-kvantum` project, specifically its `KvGnome`
and `KvGnomeDark` templates (themselves a Gnome-style Kvantum baseline,
GPL-3.0 licensed by Tsu Jan).

`scripts/squarify.py` was run once against that upstream baseline to square
every rounded widget corner and thicken border strokes; the result is
checked into `templates/` as this project's own build input. `generate.py`
then recolors those squared templates per wallpaper the same way
`material3-expressive-kvantum` recolors its rounded ones: a Matugen-derived
Material 3 palette (`accent_dict(get_matugen_palette())`, the single
"Dynamic" accent) plus a hue shift on the template's hardcoded highlight
blues. It does not use a fixed brand palette and does not read a wallpaper
directly -- `~/Projects/material3-expressive-shared/palette.py` owns that.
