#!/usr/bin/env python3
"""Build the static profile graphics. Standard library only.

    python3 scripts/build_assets.py

Outputs: assets/hero.svg, assets/track-record.svg, assets/expertise.svg and
the contact buttons. The activity panel is drawn by skyline.py from live data.
"""
from pathlib import Path

from core_ui import (
    ACCENT, ACCENT_ON, BG, BLUE, BORDER_STRONG, ELEVATED, LOGO_GREEN, NEON, OVERLAY, TEXT, TEXT_2, TEXT_3,
    Ink, canvas, document, glass, live_dot, n,
)

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"


# --------------------------------------------------------------------------
# Orbit: the CORE mark as a moving object. Each ring is split into a back and
# a front half around the nucleus, and each satellite swaps layers as it goes
# around, which is what makes the flat ellipses read as depth.
# --------------------------------------------------------------------------
def orbit(cx, cy, R):
    ry = 0.4 * R
    rings = [  # rotation, satellite colour, satellite radius, seconds per lap, extra particles
        (28, LOGO_GREEN, 0.075 * R, 11.0, (0.18, 0.47, 0.71)),
        (-30, "#ffffff", 0.055 * R, 16.0, (0.09, 0.36, 0.62, 0.84)),
    ]
    lap = f"M{n(R)} 0A{n(R)} {n(ry)} 0 1 1 {n(-R)} 0A{n(R)} {n(ry)} 0 1 1 {n(R)} 0"
    back_arc = f"M{n(-R)} 0A{n(R)} {n(ry)} 0 0 1 {n(R)} 0"
    front_arc = f"M{n(R)} 0A{n(R)} {n(ry)} 0 0 1 {n(-R)} 0"

    def satellite(color, r, dur, phase, front, glow=False):
        seen = "1;0" if front else "0;1"
        halo = f'<circle r="{n(r * 2.6)}" fill="{color}" opacity=".18"/>' if glow else ""
        return (
            f'<g><g>{halo}<circle r="{n(r)}" fill="{color}"/>'
            f'<animateTransform attributeName="transform" type="scale" values="1;1.4;1;.62;1" '
            f'keyTimes="0;.25;.5;.75;1" dur="{dur}s" begin="-{phase * dur:.2f}s" repeatCount="indefinite"/></g>'
            f'<animateMotion path="{lap}" dur="{dur}s" begin="-{phase * dur:.2f}s" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="{seen}" keyTimes="0;.5" calcMode="discrete" dur="{dur}s" '
            f'begin="-{phase * dur:.2f}s" repeatCount="indefinite"/></g>'
        )

    back, front = "", ""
    for i, (rot, color, r, dur, extras) in enumerate(rings):
        op_back, op_front = (0.26, 0.92) if i == 0 else (0.16, 0.5)
        sw = n(0.03 * R)
        b = f'<path d="{back_arc}" fill="none" stroke="#fff" stroke-width="{sw}" opacity="{op_back}"/>'
        f = f'<path d="{front_arc}" fill="none" stroke="#fff" stroke-width="{sw}" opacity="{op_front}"/>'
        b += satellite(color, r, dur, 0.0, False, glow=True)
        f += satellite(color, r, dur, 0.0, True, glow=True)
        for ph in extras:
            b += satellite("#cfd6df", 0.014 * R, dur * 0.72, ph, False)
            f += satellite("#ffffff", 0.016 * R, dur * 0.72, ph, True)
        back += f'<g transform="rotate({rot})">{b}</g>'
        front += f'<g transform="rotate({rot})">{f}</g>'

    nr = 0.28 * R
    defs = (
        f'<radialGradient id="nuc" cx=".36" cy=".3" r=".8"><stop offset="0" stop-color="#b4ffc9"/>'
        f'<stop offset=".45" stop-color="{LOGO_GREEN}"/><stop offset="1" stop-color="{ACCENT}"/></radialGradient>'
        f'<radialGradient id="halo"><stop offset="0" stop-color="{NEON}" stop-opacity=".5"/>'
        f'<stop offset="1" stop-color="{NEON}" stop-opacity="0"/></radialGradient>'
    )
    body = (
        f'<g transform="translate({n(cx)} {n(cy)})">'
        f'<circle r="{n(R * 1.25)}" fill="url(#halo)" opacity=".5"/>'
        f'{back}'
        f'<circle r="{n(nr * 2.1)}" fill="url(#halo)"/>'
        f'<circle class="pulse slow" r="{n(nr)}" fill="{LOGO_GREEN}" opacity=".5"/>'
        f'<circle r="{n(nr)}" fill="url(#nuc)"/>'
        f'{front}</g>'
    )
    return defs, body


def mark(cx, cy, R):
    """Static CORE-style mark for the chrome bar."""
    ry = 0.4 * R
    return (
        f'<g transform="translate({n(cx)} {n(cy)})">'
        f'<ellipse rx="{n(R)}" ry="{n(ry)}" fill="none" stroke="#fff" stroke-width="{n(0.09 * R)}" opacity=".9" transform="rotate(28)"/>'
        f'<ellipse rx="{n(R)}" ry="{n(ry)}" fill="none" stroke="#fff" stroke-width="{n(0.09 * R)}" opacity=".5" transform="rotate(-30)"/>'
        f'<circle cx="{n(0.848 * R)}" cy="{n(0.514 * R)}" r="{n(0.13 * R)}" fill="{LOGO_GREEN}"/>'
        f'<circle cx="{n(-0.87 * R)}" cy="{n(0.307 * R)}" r="{n(0.09 * R)}" fill="#fff"/>'
        f'<circle r="{n(0.28 * R)}" fill="{LOGO_GREEN}"/></g>'
    )


# --------------------------------------------------------------------------
def hero():
    W, H = 1200, 540
    ink = Ink()
    cdefs, base, frame = canvas(W, H, [(958, 300, 420, 0.13), (120, 520, 360, 0.07), (1180, 40, 260, 0.06)])
    odefs, orb = orbit(958, 308, 172)

    b = base + orb
    # floating chrome bar
    b += glass(24, 22, W - 48, 58, r=18)
    b += mark(60, 51, 15)
    b += ink.text("x8", "CAIO NORDER", 16, 88, 57, TEXT, tracking=2.4)
    x = W - 48
    for label in ("AI agents", "Engineering", "Programmatic"):
        b += ink.text("m5", label, 14, x, 56, TEXT_2, anchor="end")
        x -= ink.width("m5", label, 14) + 14
        b += live_dot(x, 51, r=4)
        x -= 26

    b += ink.text("m7", "CO-FOUNDER & CTO, JOIN ADS", 15, 58, 158, ACCENT, tracking=2.6)
    b += ink.text("x8", "Caio Norder", 108, 52, 262, TEXT, tracking=-3.2)
    b += ink.text("x5", "Programmatic media and software engineering.", 27, 58, 314, TEXT)
    b += ink.text("x5", "I build the technology that monetizes publishers at scale.", 27, 58, 352, TEXT_2)

    tiles = [("2007", "WRITING SOFTWARE SINCE"), ("2019", "CO-FOUNDED JOIN ADS"), ("2012", "OPEN SOURCE SINCE")]
    tx = 56
    for value, label in tiles:
        b += glass(tx, 400, 214, 98, r=16)
        b += ink.text("m5", label, 11.5, tx + 18, 430, TEXT_3, tracking=1.1)
        b += ink.text("m7", value, 38, tx + 17, 478, TEXT)
        tx += 228
    b += frame

    label = (
        "Caio Norder, co-founder and CTO at Join Ads. Programmatic media and software engineering. "
        "Writing software since 2007, co-founded Join Ads in 2019."
    )
    css = ".slow{animation-duration:3.6s}"
    body = f'<g clip-path="url(#card)">{b}</g>'
    return document(W, H, label, cdefs + odefs + ink.defs(), body, css)


# --------------------------------------------------------------------------
def track_record():
    W, H = 1200, 452
    ink = Ink()
    cdefs, base, frame = canvas(W, H, [(1080, 150, 380, 0.11), (80, 430, 300, 0.05)])
    stages = [
        ("2007", "Sysadmin and webmaster", ("Linux servers, PHP", "and the open web")),
        ("2012", "Open source", ("CakePHP, WordPress", "and jQuery plugins")),
        ("2016", "Product engineering", ("Angular, Node.js,", "Electron, mobile apps")),
        ("2019", "Co-founded Join Ads", ("CTO. Ad Manager, AdX,", "header bidding, yield")),
        ("2026", "CORE and AI agents", ("Revenue terminal for", "publishers, agent-built")),
    ]
    levels = [0.04, 0.13, 0.3, 0.6, 0.9]
    col_w, left = 222, 56
    top, bottom = 142, 262
    pts = [(left + 8 + i * col_w, bottom - lv * (bottom - top)) for i, lv in enumerate(levels)]
    end = (W - 56, top - 6)

    d = f"M{n(pts[0][0])} {n(pts[0][1])}"
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + [end]):
        mid = (x0 + x1) / 2
        d += f"C{n(mid)} {n(y0)} {n(mid)} {n(y1)} {n(x1)} {n(y1)}"
    area = d + f"L{n(end[0])} {bottom + 22}L{n(pts[0][0])} {bottom + 22}Z"

    b = base
    b += ink.text("m7", "TRACK RECORD", 14, 56, 62, ACCENT, tracking=2.4)
    b += ink.text("x8", "From Linux servers to programmatic revenue", 31, 56, 103, TEXT, tracking=-0.5)
    b += ink.text("m5", "2007 → 2026", 14, W - 56, 62, TEXT_2, anchor="end")
    for i in range(4):
        y = top + i * (bottom - top) / 3
        b += f'<path d="M56 {n(y)}H{W - 56}" stroke="#848e9c" stroke-opacity=".1"/>'
    b += f'<path class="area" d="{area}" fill="url(#fill)"/>'
    b += f'<path class="line" pathLength="1" d="{d}" fill="none" stroke="{ACCENT}" stroke-width="3" stroke-linecap="round"/>'
    for i, ((x, y), (year, title, lines)) in enumerate(zip(pts, stages)):
        b += f'<path d="M{n(x)} {n(y + 9)}V{bottom + 30}" stroke="{ACCENT}" stroke-opacity=".28" stroke-dasharray="2 5"/>'
        b += f'<circle cx="{n(x)}" cy="{n(y)}" r="6" fill="{BG}" stroke="{ACCENT}" stroke-width="3"/>'
        cx = left + i * col_w
        b += ink.text("m7", year, 30, cx, 332, TEXT)
        b += ink.text("x6", title, 19, cx, 362, TEXT, fit=col_w - 22)
        b += ink.text("m5", lines[0], 13.5, cx, 390, TEXT_2)
        b += ink.text("m5", lines[1], 13.5, cx, 410, TEXT_2)
    b += live_dot(end[0], end[1], r=5.5)
    b += frame

    defs = cdefs + (
        f'<linearGradient id="fill" x1="0" y1="{top}" x2="0" y2="{bottom + 22}" gradientUnits="userSpaceOnUse">'
        f'<stop offset="0" stop-color="{ACCENT}" stop-opacity=".3"/><stop offset="1" stop-color="{ACCENT}" stop-opacity="0"/>'
        f'</linearGradient>'
    )
    css = (
        ".line{stroke-dasharray:1;stroke-dashoffset:1;animation:draw 2.4s cubic-bezier(.2,.7,.2,1) .2s forwards}"
        ".area{opacity:0;animation:fade 1.2s ease-out 1.5s forwards}"
        "@keyframes draw{to{stroke-dashoffset:0}}@keyframes fade{to{opacity:1}}"
        "@media (prefers-reduced-motion:reduce){.line{stroke-dashoffset:0}.area{opacity:1}}"
    )
    label = (
        "Track record, 2007 to 2026. 2007: sysadmin and webmaster. 2012: open source. 2016: product engineering. "
        "2019: co-founded Join Ads as CTO. 2026: CORE and AI agents."
    )
    body = f'<g clip-path="url(#card)">{b}</g>'
    return document(W, H, label, defs + ink.defs(), body, css)


# --------------------------------------------------------------------------
def expertise():
    W = 1200
    ink = Ink()
    groups = [
        ("PROGRAMMATIC MEDIA", "What I monetize with", ACCENT, [
            "Google Ad Manager", "AdX", "AdSense", "Prebid.js", "Header bidding", "Price floors",
            "Yield optimization", "Traffic quality", "Revenue pipelines", "Meta Marketing API",
        ]),
        ("SOFTWARE ENGINEERING", "What I build with", BLUE, [
            "Python", "FastAPI", "Celery", "TypeScript", "React", "PHP", "Laravel", "WordPress", "MongoDB",
            "ClickHouse", "MySQL", "Redis", "Kubernetes", "Docker", "Cloudflare", "AI agents", "MCP",
        ]),
    ]
    card_w, pad, chip_h, gap = 564, 28, 40, 10
    layouts, tallest = [], 0
    for _, _, _, chips in groups:
        x, y, rows = 0.0, 0.0, []
        for chip in chips:
            w = ink.width("m5", chip, 15.5) + 28
            if x + w > card_w - 2 * pad:
                x, y = 0.0, y + chip_h + gap
            rows.append((chip, x, y, w))
            x += w + gap
        layouts.append(rows)
        tallest = max(tallest, y + chip_h)
    card_h = 118 + tallest + pad
    H = int(card_h + 48)

    cdefs, base, frame = canvas(W, H, [(200, 60, 360, 0.1), (1010, H - 40, 340, 0.06)])
    b = base
    for gi, ((eyebrow, title, color, _), rows) in enumerate(zip(groups, layouts)):
        gx, gy = 24 + gi * (card_w + 24), 24
        b += glass(gx, gy, card_w, card_h, r=18)
        b += f'<circle cx="{gx + pad + 5}" cy="{gy + 41}" r="5" fill="{color}"/>'
        b += ink.text("m7", eyebrow, 13.5, gx + pad + 20, gy + 46, color, tracking=2.2)
        b += ink.text("x8", title, 27, gx + pad, gy + 86, TEXT, tracking=-0.4)
        for chip, x, y, w in rows:
            cx, cy = gx + pad + x, gy + 118 + y
            b += (
                f'<rect x="{n(cx)}" y="{n(cy)}" width="{n(w)}" height="{chip_h}" rx="11" fill="{OVERLAY}" '
                f'stroke="{BORDER_STRONG}"/>'
            )
            b += ink.text("m5", chip, 15.5, cx + 14, cy + 25.5, TEXT)
    b += frame
    label = "Expertise. " + " ".join(f"{g[0].title()}: {', '.join(g[3])}." for g in groups)
    body = f'<g clip-path="url(#card)">{b}</g>'
    return document(W, H, label, cdefs + ink.defs(), body)


# --------------------------------------------------------------------------
def button(text, primary):
    ink = Ink()
    w = round(ink.width("x6", text, 17) + 52)
    h = 48
    if primary:
        b = f'<rect width="{w}" height="{h}" rx="12" fill="{ACCENT}"/>'
        b += ink.text("x6", text, 17, w / 2, 30, ACCENT_ON, anchor="middle")
    else:
        b = f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="12" fill="{ELEVATED}" stroke="{BORDER_STRONG}"/>'
        b += ink.text("x6", text, 17, w / 2, 30, TEXT, anchor="middle")
    return document(w, h, text, ink.defs(), b)


def main():
    ASSETS.mkdir(exist_ok=True)
    files = {
        "hero.svg": hero(),
        "track-record.svg": track_record(),
        "expertise.svg": expertise(),
        "btn-email.svg": button("Email me", True),
        "btn-linkedin.svg": button("LinkedIn", False),
        "btn-joinads.svg": button("joinads.me", False),
    }
    for name, svg in files.items():
        (ASSETS / name).write_text(svg, encoding="utf-8")
        print(f"assets/{name}", len(svg), "bytes")


if __name__ == "__main__":
    main()
