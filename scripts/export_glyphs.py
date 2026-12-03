#!/usr/bin/env python3
"""Export the glyph outlines and kerning the profile graphics need.

Run only when the character set or the fonts change:

    pip install fonttools uharfbuzz
    python3 scripts/export_glyphs.py Inter-VF.ttf JetBrainsMono-VF.ttf

Inputs are the variable fonts from github.com/google/fonts (ofl/inter and
ofl/jetbrainsmono, both under the SIL Open Font License, see scripts/fonts/).
The output, scripts/glyphs.json, lets every other script draw text as vector
outlines using only the standard library. That matters because an SVG shown
as an image on GitHub cannot load web fonts.
"""
import io
import json
import sys
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

CHARS = "".join(chr(c) for c in range(32, 127)) + "▲▼●·→—–…"
CUTS = {
    "x8": ("inter", {"wght": 800, "opsz": 32}),
    "x6": ("inter", {"wght": 600, "opsz": 28}),
    "x5": ("inter", {"wght": 500, "opsz": 22}),
    "m5": ("mono", {"wght": 500}),
    "m7": ("mono", {"wght": 700}),
}


def export(path, axes, kerning):
    tt = instancer.instantiateVariableFont(TTFont(path), axes)
    buf = io.BytesIO()
    tt.save(buf)
    glyphs, cmap = tt.getGlyphSet(), tt.getBestCmap()
    out = {}
    for ch in CHARS:
        name = cmap.get(ord(ch))
        if name is None:
            continue
        pen = SVGPathPen(glyphs, ntos=lambda v: str(int(round(v))))
        glyphs[name].draw(pen)
        out[ch] = {"d": pen.getCommands(), "a": glyphs[name].width}
    kern = {}
    if kerning:
        font = hb.Font(hb.Face(buf.getvalue()))
        for a in out:
            for b in out:
                b2 = hb.Buffer()
                b2.add_str(a + b)
                b2.guess_segment_properties()
                hb.shape(font, b2, {"liga": False, "calt": False})
                if len(b2.glyph_positions) != 2:
                    continue
                delta = b2.glyph_positions[0].x_advance - out[a]["a"]
                if delta:
                    kern[a + b] = delta
    return {"upm": tt["head"].unitsPerEm, "glyphs": out, "kern": kern}


def main():
    inter, mono = sys.argv[1], sys.argv[2]
    data = {k: export(inter if fam == "inter" else mono, axes, fam == "inter") for k, (fam, axes) in CUTS.items()}
    target = Path(__file__).resolve().parent / "glyphs.json"
    target.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    for k, v in data.items():
        print(k, len(v["glyphs"]), "glyphs", len(v["kern"]), "kerning pairs")
    print(target.name, target.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
