#!/usr/bin/env python3
"""Draw the last year of GitHub contributions as a 3D terminal panel.

Standard library only. Runs every day on GitHub Actions:

    GITHUB_TOKEN=... python3 scripts/skyline.py --user caionorder --out dist/skyline.svg

Each column is one day. Height follows the square root of the count, so
ordinary days stay visible next to the peaks. The best day is the gold column.
The KPI cards float over the terrain the way panels do in the CORE terminal.
"""
import argparse
import json
import math
import os
import sys
import urllib.request
from datetime import date
from pathlib import Path

from core_ui import ACCENT, GOLD, TEXT, TEXT_2, TEXT_3, Ink, canvas, document, glass, live_dot, n, pill

RAMP = [(0.0, (9, 74, 49)), (0.5, (14, 203, 129)), (1.0, (92, 255, 150))]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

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
        sys.exit("set GITHUB_TOKEN")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "profile-skyline"},
    )
    with urllib.request.urlopen(req, timeout=30) as res:
        body = json.load(res)
    if body.get("errors"):
        sys.exit(f"API error: {body['errors']}")
    return body["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def hexc(rgb, f=0.0):
    return "#" + "".join(f"{max(0, min(255, int(c * (1 + f)))):02X}" for c in rgb)


def ramp(t):
    for (t0, c0), (t1, c1) in zip(RAMP, RAMP[1:]):
        if t <= t1:
            k = (t - t0) / (t1 - t0)
            return tuple(a + (b - a) * k for a, b in zip(c0, c1))
    return RAMP[-1][1]


def streaks(days):
    longest = run = 0
    for d in days:
        run = run + 1 if d["contributionCount"] else 0
        longest = max(longest, run)
    current = 0
    tail = days if days[-1]["contributionCount"] else days[:-1]  # today may still be empty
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
    recent = sum(d["contributionCount"] for d in days[-90:])
    before = sum(d["contributionCount"] for d in days[-180:-90])

    W, H = 1200, 590
    ux, uy = 19.0, -3.0   # week axis
    vx, vy = -8.0, 7.5    # weekday axis
    ox, oy = 112.0, 478.0
    inset = 0.12
    ink = Ink()
    cdefs, base, frame = canvas(W, H, [(980, 330, 460, 0.12), (140, 80, 320, 0.06)])

    def at(w, d, h=0.0):
        return ox + w * ux + d * vx, oy + w * uy + d * vy - h

    def poly(points, fill):
        return f'<path d="M{"L".join(f"{n(x)} {n(y)}" for x, y in points)}Z" fill="{fill}"/>'

    nw = len(weeks)
    ground = [at(-0.6, -0.6), at(nw + 0.6, -0.6), at(nw + 0.6, 7.6), at(-0.6, 7.6)]
    terrain = [
        f'<path d="M{"L".join(f"{n(x)} {n(y)}" for x, y in ground)}Z" fill="#131619" fill-opacity=".7" '
        f'stroke="#848e9c" stroke-opacity=".2"/>'
    ]
    cells = {(wi, d["weekday"]): d for wi, week in enumerate(weeks) for d in week["contributionDays"]}
    a, b = inset, 1 - inset
    for d in range(7):
        for w in range(nw):
            day = cells.get((w, d))
            if day is None:
                continue
            c = day["contributionCount"]
            if c == 0:
                terrain.append(poly([at(w + a, d + a), at(w + b, d + a), at(w + b, d + b), at(w + a, d + b)], "#1a1f25"))
                continue
            t = math.sqrt(c / top)
            h = 5 + 135 * t
            rgb = (245, 196, 81) if day is peak else ramp(t)
            terrain.append(poly([at(w + a, d + b, h), at(w + b, d + b, h), at(w + b, d + b), at(w + a, d + b)], hexc(rgb, -0.42)))
            terrain.append(poly([at(w + b, d + b, h), at(w + b, d + a, h), at(w + b, d + a), at(w + b, d + b)], hexc(rgb, -0.66)))
            terrain.append(poly([at(w + a, d + a, h), at(w + b, d + a, h), at(w + b, d + b, h), at(w + a, d + b, h)], hexc(rgb)))

    body = base + "".join(terrain)

    last = None
    for wi, week in enumerate(weeks):
        first = date.fromisoformat(week["contributionDays"][0]["date"])
        if first.month != last and wi < nw - 1:
            if last is not None:
                x, y = at(wi, 7.9)
                body += ink.text("m5", MONTHS[first.month - 1], 13, x, y + 18, TEXT_3)
            last = first.month

    body += ink.text("m7", "ACTIVITY", 14, 56, 62, ACCENT, tracking=2.4)
    body += ink.text("x8", "The last 12 months on GitHub", 31, 56, 103, TEXT, tracking=-0.5)
    body += ink.text("m5", "updated daily", 14, W - 56, 62, TEXT_2, anchor="end")
    body += live_dot(W - 56 - ink.width("m5", "updated daily", 14) - 14, 57, r=4)

    pd = date.fromisoformat(peak["date"])
    if before:
        pct = round((recent - before) / before * 100)
        delta = (f"▲ +{pct}% 90d", "up") if pct >= 0 else (f"▼ {pct}% 90d", "down")
    else:
        delta = ("90d", "flat")
    cards = [
        ("CONTRIBUTIONS", f"{cal['totalContributions']:,}", delta),
        ("BEST DAY", f"{peak['contributionCount']:,}", (f"{MONTHS[pd.month - 1]} {pd.day}", "flat")),
        ("CURRENT STREAK", f"{current}d", (f"longest {longest}d", "flat")),
    ]
    x = 56
    for label, value, (ptext, kind) in cards:
        w = max(220, 17 + ink.width("m7", value, 36) + 22 + ink.width("m7", ptext, 13.5) + 20 + 16)
        body += glass(x, 130, w, 104, r=16, alpha=0.78)
        body += ink.text("m5", label, 11.5, x + 18, 160, TEXT_3, tracking=1.1)
        body += ink.text("m7", value, 36, x + 17, 208, TEXT)
        svg, _ = pill(ink, x + w - 16, 186, ptext, kind, anchor="end")
        body += svg
        x += w + 14

    lx = W - 56
    body += ink.text("m5", "best day", 13, lx, H - 32, TEXT_2, anchor="end")
    lx -= ink.width("m5", "best day", 13) + 18
    body += f'<rect x="{n(lx)}" y="{H - 43}" width="11" height="11" rx="2" fill="{GOLD}"/>'
    body += frame

    label = (
        f"{cal['totalContributions']:,} GitHub contributions in the last 12 months. "
        f"Best day: {peak['contributionCount']:,} on {MONTHS[pd.month - 1]} {pd.day}. "
        f"Current streak: {current} days, longest {longest} days."
    )
    return document(W, H, label, cdefs + ink.defs(), f'<g clip-path="url(#card)">{body}</g>')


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
