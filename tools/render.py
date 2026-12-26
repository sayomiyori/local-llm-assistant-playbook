"""Generate two self-contained SVGs from the verified evidence, no external fonts or images."""
import argparse
from html import escape
import json
import math
import random

from verify import ROOT, NAMES, build, require

INK = "#F2F6FB"
BLUE = "#8ED8FF"
ORANGE = "#FFD292"
MUTED = "#A2B6CB"
GREEN = "#9AF0CC"


def svg(height, title, description, body):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="{height}" viewBox="0 0 1200 {height}" role="img" aria-labelledby="title description">
<title id="title">{escape(title)}</title>
<desc id="description">{escape(description)}</desc>
<defs><linearGradient id="sky" x2="95%" y2="100%"><stop stop-color="#081422"/><stop offset="1" stop-color="#142943"/></linearGradient>
<radialGradient id="halo"><stop stop-color="#538BED" stop-opacity=".24"/><stop offset="1" stop-color="#538BED" stop-opacity="0"/></radialGradient></defs>
<rect width="1200" height="{height}" rx="16" fill="url(#sky)"/>
<g font-family="Inter,Segoe UI,Arial,sans-serif">{body}</g></svg>
'''


def label(x, y, value, size=20, color=INK, bold=500, anchor="start", mono=False):
    family = ' font-family="Consolas,monospace"' if mono else ""
    return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-weight="{bold}"'
            f' font-size="{size}" fill="{color}"{family}>{escape(str(value))}</text>\n')


def line(x, y, endx, endy, color="#37516C", w=1):
    return f'<path d="M{x} {y}L{endx} {endy}" fill="none" stroke="{color}" stroke-width="{w}"/>\n'


def dot(x, y, radius, color, opacity=1):
    return f'<circle cx="{x}" cy="{y}" r="{radius}" opacity="{opacity}" fill="{color}"/>\n'


def hero():
    rng = random.Random(971)
    b = dot(950, 165, 235, "url(#halo)")
    for _ in range(120):
        b += dot(rng.randrange(730, 1184), rng.randrange(14, 283), rng.choice([.6, .9, 1.4]), BLUE, .4)
    for radius in (55, 96, 133):
        b += f'<circle cx="953" cy="146" r="{radius}" fill="none" stroke="#36567B" stroke-dasharray="2 6"/>'
    pts = [(782, 156), (842, 106), (907, 181), (978, 103), (1038, 161), (1125, 65)]
    for p, q in zip(pts, pts[1:]):
        b += line(*p, *q, BLUE, 1.6)
    for i, p in enumerate(pts):
        c = ORANGE if i == 3 else BLUE
        b += dot(*p, 17 if i == 3 else 11, c, .13) + dot(*p, 7 if i == 3 else 4, c)
    b += label(995, 86, "MICA-7", 15, ORANGE, mono=True)
    b += label(851, 211, "MICA-7B", 15, BLUE, mono=True)
    b += label(48, 48, "LOCAL LLM ASSISTANT PLAYBOOK", 21, BLUE, 650, mono=True)
    b += label(45, 136, "One GPU. Zero Cloud.", 60, INK, 700)
    b += label(48, 184, "Which model gives the right answer and the right source?", 24, MUTED)
    b += label(48, 242, "Qwen4    /    Muse Glimmer    /    Qwen3", 23, ORANGE, 600)
    b += line(48, 280, 1152, 280)
    for x, val, cap in [(48, "24 GB", "ONE RTX 3090"), (323, "32", "QUESTIONS"),
                        (590, "4", "PROFILES"), (855, "1,536", "MEASUREMENTS")]:
        b += label(x, 331, val, 33, INK, 700) + label(x, 361, cap, 16, BLUE, 550, mono=True)
    return svg(395, "Local LLM Assistant Playbook", "One GPU. Zero cloud. Night Atlas uses 32 questions and four profiles.", b)


def chart(summary):
    runs = summary["runs"]
    rows = [(p, runs[p]["full-3"], runs[p]["lookup-3"]) for p in NAMES]
    top = max(s["p95_ms"] for _, a, b in rows for s in (a, b))
    scale = math.ceil(top / 500) * 500
    b = label(44, 49, "NIGHT ATLAS    /    3 CONCURRENT REQUESTS", 18, BLUE, 600, mono=True)
    b += label(44, 102, "Correct answers and response time", 39, INK, 650)
    b += label(45, 142, "Every pass requires the correct value, state and evidence. Shorter bars mean faster responses.", 21, MUTED)
    b += label(44, 205, "Profile", 19, MUTED)
    b += label(355, 205, "Context", 19, MUTED)
    b += label(562, 205, "Exact", 19, MUTED, anchor="end")
    b += label(605, 205, "p95 completion time", 19, MUTED)
    b += label(1156, 205, "ms", 19, MUTED, anchor="end")
    alt = []
    for i, (p, full, lookup) in enumerate(rows):
        y = 228 + i * 105
        b += line(44, y, 1156, y)
        b += label(44, y + 60, NAMES[p], 23, INK, 600)
        for j, (mode, c, m) in enumerate([("Full", BLUE, full), ("Lookup", ORANGE, lookup)]):
            top_y = y + 28 + j * 38
            b += label(355, top_y + 7, mode, 20, c)
            b += label(562, top_y + 7, f'{m["passed"]}/{m["n"]}', 20, INK, 500, "end", True)
            b += line(605, top_y, 1019, top_y, "#203D59", 15)
            width = round(414 * m["p95_ms"] / scale, 2)
            b += line(605, top_y, 605 + width, top_y, c, 15)
            b += label(1156, top_y + 7, f'{m["p95_ms"]:,.0f}', 21, INK, 550, "end", True)
            alt.append(f'{p} {mode} {m["passed"]}/{m["n"]}, p95 {m["p95_ms"]:.0f} ms.')
    b += line(44, 648, 1156, 648)
    b += label(44, 686, "1 × RTX 3090    /    3 repeats    /    32 distinct questions per configuration    /    warm, local HTTP", 18, MUTED)
    return svg(720, "Evidence accuracy and p95 on Night Atlas", " ".join(alt), b)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    pages = {"assets/hero.svg": hero(), "assets/results.svg": chart(json.loads(build()["results/summary.json"]))}
    for path, body in pages.items():
        dest = ROOT / path
        if args.check:
            require(dest.read_bytes() == body.encode("utf-8"), f"stale {path}")
        else:
            dest.write_bytes(body.encode("utf-8"))
    print("Verified charts." if args.check else "Wrote charts.")
