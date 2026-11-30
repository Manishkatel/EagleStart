"""Turns the SVG icons we exported from Figma into PNGs (4x so they stay sharp).

Kivy can't really show SVGs properly, so I keep the SVGs as the originals and
make PNG copies next to them. Run it again if you add new icons:
    python tools/svg2png.py
"""
import pathlib
import re

import resvg_py

ASSETS = pathlib.Path(__file__).resolve().parent.parent / "assets"
SCALE = 4

for svg in sorted(ASSETS.glob("*.svg")):
    text = svg.read_text(encoding="utf-8")
    w = float(re.search(r'width="([\d.]+)"', text).group(1))
    h = float(re.search(r'height="([\d.]+)"', text).group(1))
    png = resvg_py.svg_to_bytes(svg_path=str(svg), width=int(w * SCALE), height=int(h * SCALE))
    svg.with_suffix(".png").write_bytes(bytes(png))
    print(f"{svg.name} -> {svg.with_suffix('.png').name} ({int(w*SCALE)}x{int(h*SCALE)})")
