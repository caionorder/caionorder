#!/usr/bin/env python3
"""Gera os SVGs estáticos do perfil e o glyphs.json usado pelo skyline.

    pip install fonttools uharfbuzz
    python3 scripts/build_assets.py

Saídas: assets/hero.svg, assets/stack.svg, scripts/glyphs.json

O hero é uma cena 3D de verdade: a ferradura da Garganta do Diabo é modelada
em coordenadas de mundo, cada fio de água é uma trajetória (rio no platô,
depois queda em parábola) e tudo passa por uma câmera com perspectiva antes
de virar path. O movimento é só CSS (stroke-dashoffset), sem JavaScript.
"""
import json
import math
import random
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "scripts" / "fonts"

# Paleta tirada do lugar: basalto e mata à noite, água, névoa e o bico do tucano.
BASALT_TOP = "#0E2B26"
BASALT_BOTTOM = "#06120F"
WATER = "#5FD4CB"
WATER_PALE = "#D9FBF5"
MIST = "#EFFAF7"
MUTED = "#9CCFC6"
TOUCAN = "#F2A541"


def n(v):
    s = f"{v:.1f}"
    return s[:-2] if s.endswith(".0") else s


class Face:
    """Texto vira contorno: fonte externa não carrega em SVG usado como imagem."""

    def __init__(self, path):
        self.tt = TTFont(path)
        self.glyphs = self.tt.getGlyphSet()
        self.upm = self.tt["head"].unitsPerEm
        self.order = self.tt.getGlyphOrder()
        self.cmap = self.tt.getBestCmap()
        self.hb = hb.Font(hb.Face(hb.Blob.from_file_path(str(path))))

    def path(self, text, size, x=0.0, y=0.0):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.hb, buf)
        s = size / self.upm
        pen = SVGPathPen(self.glyphs, ntos=n)
        cursor = 0
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            t = (s, 0, 0, -s, x + (cursor + pos.x_offset) * s, y - pos.y_offset * s)
            self.glyphs[self.order[info.codepoint]].draw(TransformPen(pen, t))
            cursor += pos.x_advance
        return pen.getCommands(), cursor * s

    def export(self, chars):
        out = {}
        for ch in chars:
            name = self.cmap.get(ord(ch))
            if name is None:
                continue
            pen = SVGPathPen(self.glyphs, ntos=lambda v: str(int(round(v))))
            self.glyphs[name].draw(pen)
            out[ch] = {"d": pen.getCommands(), "a": self.glyphs[name].width}
        return {"upm": self.upm, "glyphs": out}


# --------------------------------------------------------------------------
# Hero: Cataratas em 3D
# --------------------------------------------------------------------------
def hero(serif, italic):
    W, H = 1200, 480
    rnd = random.Random(23)

    half_w, depth, arm, drop = 300.0, 250.0, 190.0, 340.0
    pitch = math.radians(31)
    cam, focal = 1150.0, 1150.0
    cx, cy = 912.0, 138.0
    cp, sp = math.cos(pitch), math.sin(pitch)

    def proj(p):
        x, y, z = p
        y2 = y * cp - z * sp
        z2 = y * sp + z * cp
        k = focal / (cam - z2)
        return cx + x * k, cy - y2 * k, k

    # Borda da ferradura parametrizada por comprimento de arco:
    # braço direito, meia elipse ao fundo, braço esquerdo.
    steps = 600
    table = [0.0]
    prev = (half_w, 0.0)
    for i in range(1, steps + 1):
        th = math.pi * i / steps
        cur = (half_w * math.cos(th), -depth * math.sin(th))
        table.append(table[-1] + math.dist(prev, cur))
        prev = cur
    ell = table[-1]
    total = arm + ell + arm

    def edge(s):
        if s < arm:
            return (half_w, 0.0, arm - s), (1.0, 0.0)
        s -= arm
        if s <= ell:
            lo, hi = 0, steps
            while hi - lo > 1:
                mid = (lo + hi) // 2
                if table[mid] <= s:
                    lo = mid
                else:
                    hi = mid
            f = (s - table[lo]) / max(table[hi] - table[lo], 1e-9)
            th = math.pi * (lo + f) / steps
            nx, nz = math.cos(th) / half_w, -math.sin(th) / depth
            m = math.hypot(nx, nz)
            return (half_w * math.cos(th), 0.0, -depth * math.sin(th)), (nx / m, nz / m)
        s -= ell
        return (-half_w, 0.0, s), (-1.0, 0.0)

    def stream(s, river, throw, samples=13):
        e, nrm = edge(s)
        pts = [(e[0] + nrm[0] * river, 0.0, e[2] + nrm[1] * river), e]
        for i in range(1, samples + 1):
            t = i / samples
            pts.append((e[0] - nrm[0] * throw * t, -drop * t * t, e[2] - nrm[1] * throw * t))
        return [proj(p) for p in pts]

    streams = []
    s = 4.0
    while s < total - 4:
        streams.append(stream(s, rnd.uniform(190, 290), rnd.uniform(40, 78)))
        s += rnd.uniform(7.5, 12.5)
    ks = [st[1][2] for st in streams]
    kmin, kmax = min(ks), max(ks)
    streams.sort(key=lambda st: st[1][2])

    defs, base, flow = [], [], []
    patterns = ["2.5 22.5", "4 21", "1.5 23.5", "6 44", "3 47", "5 20"]
    for i, st in enumerate(streams):
        near = (st[1][2] - kmin) / (kmax - kmin)
        (x0, y0, _), (x1, y1, _) = st[0], st[1]
        defs.append(
            f'<linearGradient id="g{i}" gradientUnits="userSpaceOnUse" x1="{n(x0)}" y1="{n(y0)}" '
            f'x2="{n(x1)}" y2="{n(y1)}"><stop offset="0" stop-color="{WATER}" stop-opacity="0"/>'
            f'<stop offset=".55" stop-color="{WATER}" stop-opacity=".55"/>'
            f'<stop offset="1" stop-color="{WATER_PALE}"/></linearGradient>'
        )
        d = "M" + "L".join(f"{n(x)} {n(y)}" for x, y, _ in st)
        base.append(f'<path id="s{i}" pathLength="100" d="{d}" stroke="url(#g{i})"/>')
        dur = rnd.uniform(2.6, 4.6) * (1.25 - 0.35 * near)
        flow.append(
            f'<use href="#s{i}" stroke-width="{n(1.1 + 1.5 * near)}" opacity="{0.4 + 0.6 * near:.2f}" '
            f'stroke-dasharray="{rnd.choice(patterns)}" '
            f'style="animation-duration:{dur:.2f}s;animation-delay:-{rnd.uniform(0, dur):.2f}s"/>'
        )

    # Cortina de água: superfície entre a borda e o fundo do cânion.
    top, bottom = [], []
    for i in range(0, 121):
        e, nrm = edge(total * i / 120)
        top.append(proj(e))
        bottom.append(proj((e[0] - nrm[0] * 60, -drop, e[2] - nrm[1] * 60)))
    curtain = "M" + "L".join(f"{n(x)} {n(y)}" for x, y, _ in top + bottom[::-1]) + "Z"
    lip = "M" + "L".join(f"{n(x)} {n(y)}" for x, y, _ in top)
    foot = "M" + "L".join(f"{n(x)} {n(y)}" for x, y, _ in bottom)

    mx, my, _ = proj((0.0, -drop, -70.0))

    # Rio de baixo: a água sai do cânion na direção de quem olha.
    floor = []
    for i in range(19):
        x = -250 + 500 * i / 18 + rnd.uniform(-9, 9)
        (ax, ay, _), (bx, by, _) = proj((x * 0.82, -drop, -165.0)), proj((x * 1.12, -drop, 300.0))
        dur = rnd.uniform(5.5, 9.0)
        floor.append(
            f'<path pathLength="100" d="M{n(ax)} {n(ay)}L{n(bx)} {n(by)}" stroke-dasharray="{rnd.choice(patterns)}" '
            f'style="animation-duration:{dur:.2f}s;animation-delay:-{rnd.uniform(0, dur):.2f}s"/>'
        )

    name_d, name_w = serif.path("Caio Norder", 118, 64, 374)
    sub_d, _ = italic.path("Ad tech e agentes de IA, feitos em Foz do Iguaçu.", 33, 68, 424)

    label = (
        "Caio Norder. Ad tech e agentes de IA, feitos em Foz do Iguaçu. "
        "Ilustração: as Cataratas do Iguaçu desenhadas com linhas de luz que caem em movimento."
    )
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{label}">
<title>{label}</title>
<style>
.f use,.r path{{fill:none;stroke-linecap:round;animation:fl 3s linear infinite}}
.m{{animation:mist 11s ease-in-out infinite}}
.m2{{animation-duration:15s;animation-delay:-6s}}
@keyframes fl{{to{{stroke-dashoffset:-100}}}}
@keyframes mist{{0%,100%{{opacity:.6}}50%{{opacity:1}}}}
@media (prefers-reduced-motion:reduce){{.f use,.r path,.m{{animation:none}}}}
</style>
<defs>
<linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{BASALT_TOP}"/><stop offset="1" stop-color="{BASALT_BOTTOM}"/></linearGradient>
<radialGradient id="glow" cx="{n(mx)}" cy="{n(my - 150)}" r="430" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="{WATER}" stop-opacity=".2"/><stop offset="1" stop-color="{WATER}" stop-opacity="0"/></radialGradient>
<linearGradient id="cur" x1="0" y1="{n(cy - 120)}" x2="0" y2="{n(my + 60)}" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="{WATER_PALE}" stop-opacity=".16"/><stop offset="1" stop-color="{WATER}" stop-opacity="0"/></linearGradient>
<linearGradient id="fade" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{BASALT_BOTTOM}" stop-opacity="0"/><stop offset="1" stop-color="{BASALT_BOTTOM}"/></linearGradient>
<radialGradient id="mg"><stop offset="0" stop-color="{MIST}" stop-opacity=".55"/><stop offset="1" stop-color="{MIST}" stop-opacity="0"/></radialGradient>
<filter id="blur" x="-20%" y="-40%" width="140%" height="180%"><feGaussianBlur stdDeviation="15"/></filter>
<clipPath id="card"><rect width="{W}" height="{H}" rx="22"/></clipPath>
{"".join(defs)}
</defs>
<g clip-path="url(#card)">
<rect width="{W}" height="{H}" fill="url(#bg)"/>
<rect width="{W}" height="{H}" fill="url(#glow)"/>
<path d="{curtain}" fill="url(#cur)"/>
<g fill="none" stroke-width="1" opacity=".3">{"".join(base)}</g>
<path d="{lip}" fill="none" stroke="{WATER_PALE}" stroke-opacity=".5" stroke-width="1.2"/>
<g class="f">{"".join(flow)}</g>
<g class="f r" fill="none" stroke="{WATER_PALE}" stroke-width="1.6" stroke-linecap="round" opacity=".5">{"".join(floor)}</g>
<g filter="url(#blur)" fill="none" stroke="{MIST}" stroke-linecap="round">
<path class="m" d="{foot}" stroke-width="64" stroke-opacity=".26"/>
<path class="m m2" d="{foot}" stroke-width="24" stroke-opacity=".42"/>
<ellipse class="m m2" cx="{n(mx)}" cy="{n(my + 40)}" rx="250" ry="56" fill="url(#mg)" stroke="none"/>
</g>
<rect y="{H - 150}" width="{W}" height="150" fill="url(#fade)"/>
<path d="{name_d}" fill="{MIST}"/>
<path d="{sub_d}" fill="{MUTED}"/>
</g>
</svg>
'''
    return svg


# --------------------------------------------------------------------------
# Stack: camadas de rocha, da infraestrutura à superfície
# --------------------------------------------------------------------------
def shade(hex_color, f):
    r, g, b = (int(hex_color[i : i + 2], 16) for i in (1, 3, 5))
    if f < 0:
        r, g, b = (int(c * (1 + f)) for c in (r, g, b))
    else:
        r, g, b = (int(c + (255 - c) * f) for c in (r, g, b))
    return f"#{r:02X}{g:02X}{b:02X}"


def stack(serif):
    W, H = 460, 520
    hw, hh, thick, gap = 196.0, 86.0, 44.0, 12.0
    cx = W / 2
    layers = [  # de cima para baixo
        ("IA", "#CFF5EF", "#0B2622"),
        ("Ad tech", TOUCAN, "#2A1A02"),
        ("Frontend", "#3BA797", MIST),
        ("Backend", "#27776A", MIST),
        ("Dados", "#1D554B", MIST),
        ("Cloud", "#173A34", MIST),
    ]
    parts = []
    y_top = 26.0 + (len(layers) - 1) * (thick + gap)
    for idx in range(len(layers) - 1, -1, -1):  # pinta de baixo para cima
        name, color, ink = layers[idx]
        y = 26.0 + idx * (thick + gap)
        top = f"M{n(cx)} {n(y)}L{n(cx + hw)} {n(y + hh)}L{n(cx)} {n(y + 2 * hh)}L{n(cx - hw)} {n(y + hh)}Z"
        lf = f"M{n(cx - hw)} {n(y + hh)}L{n(cx)} {n(y + 2 * hh)}L{n(cx)} {n(y + 2 * hh + thick)}L{n(cx - hw)} {n(y + hh + thick)}Z"
        rf = f"M{n(cx + hw)} {n(y + hh)}L{n(cx)} {n(y + 2 * hh)}L{n(cx)} {n(y + 2 * hh + thick)}L{n(cx + hw)} {n(y + hh + thick)}Z"
        d, w = serif.path(name, 31)
        tx, ty = cx - hw + 20, y + hh + thick - 12 + 20 * hh / hw
        parts.append(
            f'<path d="{rf}" fill="{shade(color, -0.42)}"/>'
            f'<path d="{lf}" fill="{shade(color, -0.18)}"/>'
            f'<path d="{top}" fill="{color}"/>'
            f'<path d="{top}" fill="none" stroke="{shade(color, 0.45)}" stroke-opacity=".7" stroke-width="1"/>'
            f'<path d="{d}" fill="{ink}" transform="matrix(1 {hh / hw:.4f} 0 1 {n(tx)} {n(ty)})"/>'
        )
        if idx == 0:
            for k, op in ((0.66, 0.5), (0.36, 0.34), (0.12, 0.2)):
                parts.append(
                    f'<path d="M{n(cx)} {n(y + hh - hh * k)}L{n(cx + hw * k)} {n(y + hh)}L{n(cx)} {n(y + hh + hh * k)}'
                    f'L{n(cx - hw * k)} {n(y + hh)}Z" fill="none" stroke="#3BA797" stroke-opacity="{op}" stroke-width="1.4"/>'
                )
    label = "Stack em camadas, de cima para baixo: IA, Ad tech, Frontend, Backend, Dados e Cloud."
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
        f'aria-label="{label}"><title>{label}</title>{"".join(parts)}</svg>\n'
    )


def main():
    serif = Face(FONTS / "InstrumentSerif-Regular.ttf")
    italic = Face(FONTS / "InstrumentSerif-Italic.ttf")
    (ROOT / "assets").mkdir(exist_ok=True)
    (ROOT / "assets" / "hero.svg").write_text(hero(serif, italic), encoding="utf-8")
    (ROOT / "assets" / "stack.svg").write_text(stack(serif), encoding="utf-8")
    chars = (
        "0123456789 .,:;-abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
        "áàâãéêíóôõúçÁÉÍÓÚÇ"
    )
    glyphs = {"regular": serif.export(chars), "italic": italic.export(chars)}
    (ROOT / "scripts" / "glyphs.json").write_text(
        json.dumps(glyphs, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"
    )
    for f in ("assets/hero.svg", "assets/stack.svg", "scripts/glyphs.json"):
        print(f, (ROOT / f).stat().st_size, "bytes")


if __name__ == "__main__":
    main()
