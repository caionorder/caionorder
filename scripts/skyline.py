#!/usr/bin/env python3
"""Desenha o último ano de contribuições como um relevo 3D de colunas de basalto.

Só biblioteca padrão. Roda todo dia no GitHub Actions:

    GITHUB_TOKEN=... python3 scripts/skyline.py --user caionorder --out dist/skyline.svg

Cada coluna é um dia. A altura cresce com a raiz do número de contribuições,
para os dias normais não sumirem ao lado dos dias de pico. O dia recorde é
a coluna laranja. Os números do título usam os contornos de scripts/glyphs.json
(Instrument Serif), porque fonte externa não carrega em SVG usado como imagem.
"""
import argparse
import json
import math
import os
import sys
import urllib.request
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent

BASALT_TOP = "#0E2B26"
BASALT_BOTTOM = "#06120F"
MIST = "#EFFAF7"
MUTED = "#9CCFC6"
TOUCAN = "#F2A541"
RAMP = [(0.0, (31, 90, 76)), (0.55, (95, 212, 203)), (1.0, (196, 247, 239))]
MONTHS = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
MONTHS_FULL = [
    "janeiro", "fevereiro", "março", "abril", "maio", "junho",
    "julho", "agosto", "setembro", "outubro", "novembro", "dezembro",
]

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount weekday } }
      }
    }
  }
}
"""


def fetch(login):
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        sys.exit("defina GITHUB_TOKEN")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "profile-skyline"},
    )
    with urllib.request.urlopen(req, timeout=30) as res:
        body = json.load(res)
    if body.get("errors"):
        sys.exit(f"erro da API: {body['errors']}")
    return body["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def n(v):
    s = f"{v:.1f}"
    return s[:-2] if s.endswith(".0") else s


def hexc(rgb, f=0.0):
    return "#" + "".join(f"{max(0, min(255, int(c * (1 + f)))):02X}" for c in rgb)


def ramp(t):
    for (t0, c0), (t1, c1) in zip(RAMP, RAMP[1:]):
        if t <= t1:
            k = (t - t0) / (t1 - t0)
            return tuple(a + (b - a) * k for a, b in zip(c0, c1))
    return RAMP[-1][1]


def thousands(v):
    return f"{v:,}".replace(",", ".")


class Type:
    def __init__(self):
        self.fonts = json.loads((HERE / "glyphs.json").read_text(encoding="utf-8"))

    def draw(self, style, text, size, x, y, fill):
        font = self.fonts[style]
        s = size / font["upm"]
        cursor, parts = 0, []
        for ch in text:
            g = font["glyphs"].get(ch) or font["glyphs"][" "]
            if g["d"]:
                parts.append(f'<path transform="translate({cursor})" d="{g["d"]}"/>')
            cursor += g["a"]
        svg = f'<g fill="{fill}" transform="translate({n(x)} {n(y)}) scale({s:.5f} {-s:.5f})">{"".join(parts)}</g>'
        return svg, cursor * s


def streaks(days):
    longest = run = 0
    for d in days:
        run = run + 1 if d["contributionCount"] else 0
        longest = max(longest, run)
    current = 0
    tail = days if days[-1]["contributionCount"] else days[:-1]  # hoje ainda pode estar em branco
    for d in reversed(tail):
        if not d["contributionCount"]:
            break
        current += 1
    return current, longest


def render(cal):
    weeks = cal["weeks"]
    days = [d for w in weeks for d in w["contributionDays"]]
    peak = max(days, key=lambda d: d["contributionCount"])
    top = max(peak["contributionCount"], 1)
    current, longest = streaks(days)

    W, H = 1200, 545
    ux, uy = 19.0, -3.0   # eixo das semanas
    vx, vy = -8.0, 7.5    # eixo dos dias
    ox, oy = 112.0, 428.0
    inset = 0.12

    def at(w, d, h=0.0):
        return ox + w * ux + d * vx, oy + w * uy + d * vy - h

    def poly(points, fill):
        return f'<path d="M{"L".join(f"{n(x)} {n(y)}" for x, y in points)}Z" fill="{fill}"/>'

    nw = len(weeks)
    ground = [at(-0.6, -0.6), at(nw + 0.6, -0.6), at(nw + 0.6, 7.6), at(-0.6, 7.6)]
    out = [
        f'<path d="M{"L".join(f"{n(x)} {n(y)}" for x, y in ground)}Z" fill="#5FD4CB" fill-opacity=".05" '
        f'stroke="#5FD4CB" stroke-opacity=".22"/>'
    ]

    cells = {}
    for wi, week in enumerate(weeks):
        for day in week["contributionDays"]:
            cells[(wi, day["weekday"])] = day
    for d in range(7):
        for w in range(nw):
            day = cells.get((w, d))
            if day is None:
                continue
            c = day["contributionCount"]
            a, b = inset, 1 - inset
            if c == 0:
                out.append(poly([at(w + a, d + a), at(w + b, d + a), at(w + b, d + b), at(w + a, d + b)], "#143A33"))
                continue
            t = math.sqrt(c / top)
            h = 5 + 135 * t
            rgb = (242, 165, 65) if day is peak else ramp(t)
            out.append(poly([at(w + a, d + b, h), at(w + b, d + b, h), at(w + b, d + b), at(w + a, d + b)], hexc(rgb, -0.38)))
            out.append(poly([at(w + b, d + b, h), at(w + b, d + a, h), at(w + b, d + a), at(w + b, d + b)], hexc(rgb, -0.6)))
            out.append(poly([at(w + a, d + a, h), at(w + b, d + a, h), at(w + b, d + b, h), at(w + a, d + b, h)], hexc(rgb)))

    labels, last = [], None
    for wi, week in enumerate(weeks):
        first = date.fromisoformat(week["contributionDays"][0]["date"])
        if first.month != last and wi < nw - 1:
            if last is not None:
                x, y = at(wi, 7.9)
                labels.append(f'<text x="{n(x)}" y="{n(y + 17)}">{MONTHS[first.month - 1]}</text>')
            last = first.month

    typ = Type()
    line1 = f"{thousands(cal['totalContributions'])} contribuições nos últimos 12 meses"
    pd = date.fromisoformat(peak["date"])
    line2 = f"O maior dia teve {thousands(peak['contributionCount'])}, em {pd.day} de {MONTHS_FULL[pd.month - 1]}. "
    line2 += f"Sequência atual: {current} dias." if current >= 2 else f"Maior sequência do ano: {longest} dias."
    t1, _ = typ.draw("regular", line1, 50, 64, 104, MIST)
    t2, _ = typ.draw("italic", line2, 28, 66, 148, MUTED)
    label = f"{line1}. {line2}"

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{label}">
<title>{label}</title>
<defs>
<linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{BASALT_TOP}"/><stop offset="1" stop-color="{BASALT_BOTTOM}"/></linearGradient>
</defs>
<rect width="{W}" height="{H}" rx="22" fill="url(#bg)"/>
{"".join(out)}
<g font-family="-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif" font-size="15" fill="{MUTED}" fill-opacity=".85">{"".join(labels)}</g>
{t1}
{t2}
</svg>
'''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--user", required=True)
    ap.add_argument("--out", default="dist/skyline.svg")
    args = ap.parse_args()
    svg = render(fetch(args.user))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(svg, encoding="utf-8")
    print(out, len(svg), "bytes")


if __name__ == "__main__":
    main()
