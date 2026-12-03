"""Shared drawing kit for the profile graphics. Standard library only.

The look follows the CORE revenue terminal: near-black depth canvas with a dot
grid and soft green light, floating glass panels, Inter for words and
JetBrains Mono for numbers. Text is drawn from the outlines in glyphs.json,
so every viewer sees the same type without loading a font.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent

BG = "#0a0b0d"
ELEVATED = "#131619"
OVERLAY = "#1a1e23"
BORDER = "#1f2429"
BORDER_STRONG = "#2b3139"
TEXT = "#eaecef"
TEXT_2 = "#9aa3b0"
TEXT_3 = "#787f90"
ACCENT = "#0ecb81"
ACCENT_ON = "#03110b"
NEON = "#00ff87"
LOGO_GREEN = "#3CF26B"
DOWN = "#f6465d"
GOLD = "#f5c451"
BLUE = "#5bb8ff"

CSS = (
    ".pulse{transform-box:fill-box;transform-origin:center;animation:pulse 2.2s ease-out infinite}"
    "@keyframes pulse{0%{transform:scale(1);opacity:.75}100%{transform:scale(3.4);opacity:0}}"
    "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
)


def n(v):
    s = f"{v:.1f}"
    return s[:-2] if s.endswith(".0") else s


class Ink:
    """Lays out text as <use> references to glyph outlines, with kerning."""

    def __init__(self):
        self.fonts = json.loads((HERE / "glyphs.json").read_text(encoding="utf-8"))
        self.used = {}

    def _run(self, font, text):
        f = self.fonts[font]
        cursor, prev = 0, None
        for ch in text:
            g = f["glyphs"].get(ch) or f["glyphs"]["?"]
            if prev is not None:
                cursor += f["kern"].get(prev + ch, 0)
            yield ch, g, cursor
            cursor += g["a"]
            prev = ch
        yield None, None, cursor

    def width(self, font, text, size, tracking=0.0):
        *_, (_, _, total) = self._run(font, text)
        return total * size / self.fonts[font]["upm"] + tracking * max(len(text) - 1, 0)

    def text(self, font, text, size, x, y, fill, anchor="start", tracking=0.0, opacity=None, fit=None):
        if fit:
            w = self.width(font, text, size, tracking)
            if w > fit:
                size *= fit / w
        s = size / self.fonts[font]["upm"]
        w = self.width(font, text, size, tracking)
        if anchor == "end":
            x -= w
        elif anchor == "middle":
            x -= w / 2
        uses = []
        for i, (ch, g, cursor) in enumerate(self._run(font, text)):
            if ch is None or not g["d"]:
                continue
            gid = f"{font}{ord(ch):x}"
            self.used[gid] = g["d"]
            uses.append(f'<use href="#{gid}" x="{round(cursor + i * tracking / s)}"/>')
        op = "" if opacity is None else f' opacity="{opacity}"'
        return (
            f'<g fill="{fill}"{op} transform="translate({n(x)} {n(y)}) scale({s:.5f} {-s:.5f})">'
            f'{"".join(uses)}</g>'
        )

    def defs(self):
        return "".join(f'<path id="{k}" d="{d}"/>' for k, d in self.used.items())


def canvas(w, h, blobs, radius=22):
    """Depth canvas: base colour, dot grid and soft green light for the glass to sit on."""
    defs = (
        f'<clipPath id="card"><rect width="{w}" height="{h}" rx="{radius}"/></clipPath>'
        '<pattern id="dots" width="26" height="26" patternUnits="userSpaceOnUse">'
        '<circle cx="1.2" cy="1.2" r="1.1" fill="#96a0af" fill-opacity=".13"/></pattern>'
        f'<radialGradient id="blob"><stop offset="0" stop-color="{NEON}" stop-opacity="1"/>'
        f'<stop offset="1" stop-color="{NEON}" stop-opacity="0"/></radialGradient>'
        '<linearGradient id="sheen" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".07"/>'
        '<stop offset=".5" stop-color="#fff" stop-opacity="0"/></linearGradient>'
        '<filter id="shadow" x="-20%" y="-30%" width="140%" height="190%"><feGaussianBlur stdDeviation="14"/></filter>'
    )
    body = f'<rect width="{w}" height="{h}" fill="{BG}"/><rect width="{w}" height="{h}" fill="url(#dots)"/>'
    for x, y, r, op in blobs:
        body += f'<circle cx="{n(x)}" cy="{n(y)}" r="{n(r)}" fill="url(#blob)" opacity="{op}"/>'
    frame = (
        f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="{radius}" fill="none" '
        f'stroke="#fff" stroke-opacity=".08"/>'
    )
    return defs, body, frame


def glass(x, y, w, h, r=16, alpha=0.74):
    """Floating glass panel: drop shadow, translucent body, top sheen and hairline border."""
    box = f'x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}" rx="{r}"'
    return (
        f'<rect x="{n(x + 6)}" y="{n(y + 14)}" width="{n(w - 12)}" height="{n(h - 6)}" rx="{r}" fill="#000" '
        f'opacity=".5" filter="url(#shadow)"/>'
        f'<rect {box} fill="#11151a" fill-opacity="{alpha}"/>'
        f'<rect {box} fill="url(#sheen)"/>'
        f'<rect {box} fill="none" stroke="#fff" stroke-opacity=".09"/>'
    )


def pill(ink, x, y, text, kind="up", anchor="start"):
    """Delta pill. Returns (svg, width)."""
    color = {"up": ACCENT, "down": DOWN, "flat": TEXT_2}[kind]
    tw = ink.width("m7", text, 13.5)
    w = tw + 20
    if anchor == "end":
        x -= w
    svg = (
        f'<rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="26" rx="8" fill="{color}" fill-opacity=".14"/>'
        + ink.text("m7", text, 13.5, x + 10, y + 18, color)
    )
    return svg, w


def live_dot(x, y, color=ACCENT, r=4.5):
    return (
        f'<circle class="pulse" cx="{n(x)}" cy="{n(y)}" r="{r}" fill="{color}"/>'
        f'<circle cx="{n(x)}" cy="{n(y)}" r="{r}" fill="{color}"/>'
    )


def document(w, h, label, defs, body, extra_css=""):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" '
        f'aria-label="{label}"><title>{label}</title><style>{CSS}{extra_css}</style>'
        f'<defs>{defs}</defs>{body}</svg>\n'
    )
