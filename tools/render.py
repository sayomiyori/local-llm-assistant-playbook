"""Rebuild the Night Atlas artwork and plots from the checked traces."""
import argparse
import csv
from html import escape
import io
import json
import math
import random

from verify import ROOT, NAMES, build, require

WHITE = "#FFF7EA"
FAINT = "#B7BEC5"
LINE = "#323A41"
EMBER = "#FF995F"
ICE = "#82E3DB"
SUN = "#FFDB7C"
SKY = "#A6BAFF"
COLORS = dict(zip(NAMES, (EMBER, ICE, SKY, SUN)))
MONO = "SFMono-Regular,Consolas,Liberation Mono,monospace"
SANS = "Arial,Helvetica,Liberation Sans,sans-serif"
SHORT = {"qwen4": "Qwen4", "glimmer": "Glimmer", "glimmer-fast": "Glimmer prefix", "qwen3": "Qwen3"}
# The noise is a separate, low-opacity layer. No filter touches a data mark or a glyph.
PAPER = """
<linearGradient id="sky" x2="95%" y2="100%"><stop stop-color="#181E24"/><stop offset="1" stop-color="#0D1015"/></linearGradient>
<filter id="film" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB">
<feTurbulence type="fractalNoise" baseFrequency=".67" numOctaves="3" seed="12" stitchTiles="stitch"/>
<feColorMatrix type="saturate" values="0"/>
</filter>"""


def svg(w, h, title, alt, body, defs="", radius=18, grain=.05):
    texture = f'<rect width="{w}" height="{h}" fill="#888" opacity="{grain}" filter="url(#film)"/>' if grain else ""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-labelledby="title description">
<title id="title">{escape(title)}</title>
<desc id="description">{escape(alt)}</desc>
<defs>{PAPER}{defs}
<clipPath id="frame"><rect width="{w}" height="{h}" rx="{radius}"/></clipPath></defs>
<g clip-path="url(#frame)" font-family="{SANS}">
<rect width="{w}" height="{h}" fill="url(#sky)"/>
{texture}
{body}</g>
<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="{radius}" fill="none" stroke="#92A5BA" stroke-opacity=".23"/>
</svg>
"""


def label(x, y, value, size=20, color=WHITE, weight=500, anchor="start", mono=False, track=0):
    family = f' font-family="{MONO}"' if mono else ""
    return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-weight="{weight}" letter-spacing="{track}"'
            f' font-size="{size}" fill="{color}"{family}>{escape(str(value))}</text>\n')


def path(d, stroke=LINE, width=1, opacity=1, fill="none", attrs=""):
    return (f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{width}"'
            f' opacity="{opacity}" {attrs}/>\n')


def dot(x, y, r, color, a=1):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color}" opacity="{a}"/>'


def spark(x, y, r, color=WHITE):
    return (f'<path fill="{color}" transform="translate({x} {y}) scale({r})" '
            'd="M0 -1Q.08 -.08 .76 0Q.08 .08 0 1Q-.08 .08 -.76 0Q-.08 -.08 0 -1Z"/>')


def mark(x, y, r):
    # A small off-axis transit is repeated in the plate numbers and the data badge.
    return (f'<g transform="translate({x} {y}) rotate(-26) scale({r/12})">'
            '<circle r="9" stroke="#FF995F" stroke-width="1.8" fill="none"/>'
            '<path d="M-14 3Q0 5 14 -3M-14 3Q-14 0 -9 -1M14 -3Q14 0 9 1" '
            'stroke="#FF995F" stroke-width="1.6" stroke-linecap="round" fill="none"/>'
            '<circle cx="10.8" cy="-6.9" r="2" fill="#FFF7EA"/></g>')


ECLIPSE = """
<linearGradient id="night" x2="95%" y2="65%">
<stop stop-color="#14191F"/><stop offset=".56" stop-color="#080D14"/><stop offset="1" stop-color="#121622"/>
</linearGradient>
<radialGradient id="corona">
<stop stop-color="#FFF1AE"/><stop offset=".19" stop-color="#FFB35F" stop-opacity=".94"/>
<stop offset=".45" stop-color="#FA692F" stop-opacity=".65"/><stop offset=".77" stop-color="#D34A22" stop-opacity=".13"/>
<stop offset="1" stop-color="#7B221A" stop-opacity="0"/>
</radialGradient>
<radialGradient id="umbra" cx=".23" cy=".07" r=".92">
<stop stop-color="#522B22"/><stop offset=".23" stop-color="#1D1820"/><stop offset=".65" stop-color="#080D15"/>
<stop offset=".92" stop-color="#0A131D"/><stop offset="1" stop-color="#122532"/>
</radialGradient>
<linearGradient id="edge" x2=".65" y2=".84">
<stop stop-color="#FF843D"/><stop offset=".18" stop-color="#FFF1AE"/><stop offset=".38" stop-color="#FF854B"/>
<stop offset=".8" stop-color="#35202A"/><stop offset="1" stop-color="#508199"/>
</linearGradient>
<linearGradient id="ring" x2=".94" y2="0">
<stop stop-color="#8F431E" stop-opacity=".25"/><stop offset=".15" stop-color="#FF993A"/>
<stop offset=".42" stop-color="#FFE7AE"/><stop offset=".64" stop-color="#F9C892"/>
<stop offset=".86" stop-color="#A59A99"/><stop offset="1" stop-color="#6F869D" stop-opacity=".13"/>
</linearGradient>
<linearGradient id="title-ink" x1="0" x2="1" y2=".6">
<stop stop-color="#FFD59B"/><stop offset="1" stop-color="#FF8955"/>
</linearGradient>
<filter id="haze" x="-60%" y="-70%" width="220%" height="240%"><feGaussianBlur stdDeviation="7"/></filter>
<clipPath id="disk"><circle cx="792" cy="204" r="155"/></clipPath>
<radialGradient id="moon" cx=".18" cy=".18" r=".9">
<stop stop-color="#FFFCEF"/><stop offset=".37" stop-color="#FAC483"/><stop offset="1" stop-color="#9F452A"/>
</radialGradient>"""


def hero():
    rng = random.Random(971)
    b = '<rect width="1080" height="404" fill="url(#night)"/>'
    b += dot(710, 107, 322, "url(#corona)", .81)
    b += dot(765, 160, 235, "url(#corona)")
    dust = []
    for _ in range(370):
        x, y = rng.randrange(8, 1072), rng.randrange(5, 400)
        if x < 475 and 32 < y < 376:
            continue
        dust.append(f"M{x} {y}h.1")
    for group, (size, a) in enumerate(((1, .34), (1.45, .59), (2, .8))):
        b += path("".join(dust[group::3]), "#FFE6CB", size, a, attrs='stroke-linecap="round"')
    for x, y, r in [(507, 101, 5), (572, 297, 6), (884, 19, 4), (989, 255, 8), (1034, 78, 4), (729, 382, 4)]:
        b += spark(x, y, r)
    b += '<g transform="rotate(-21 792 204)" fill="none" stroke="#CCC2AB">'
    for rx, ry in [(346, 138), (311, 100), (277, 58), (301, 65)]:
        b += f'<ellipse cx="792" cy="204" rx="{rx}" ry="{ry}" opacity=".28"/>'
    b += '</g>'
    b += '<circle cx="792" cy="204" r="156" fill="url(#umbra)" stroke="url(#edge)" stroke-width="2.4"/>'
    b += '<g clip-path="url(#disk)">'
    b += '<g transform="rotate(-21 792 204)" stroke="#FFCB94" fill="none">'
    for i in range(-19, 20):
        t = i / 20
        rx = round(156 * math.sqrt(1-t*t), 1)
        b += f'<ellipse cx="792" cy="{204+i*7.8:.1f}" rx="{rx}" ry="{rx*.19:.1f}" opacity=".075"/>'
    b += '</g></g>'
    b += path("M636 205A156 156 0 0 1 878 74", "#FF862E", 12, .72, attrs='filter="url(#haze)"')
    b += path("M637 194A155 155 0 0 1 869 69", "url(#edge)", 2.6)
    b += '<g transform="rotate(-21 792 204)">'
    arc = "M512 204a280 58 0 0 0 560 0"
    b += path(arc, "#FF872E", 7, .45, attrs='filter="url(#haze)"')
    for i in range(27):
        r, h = 247 + i * 2.2, 50 + i * .54
        b += path(f"M{792-r:.1f} 204a{r:.1f} {h:.1f} 0 0 0 {2*r:.1f} 0", "url(#ring)", .8, rng.choice([.08, .14, .23, .42]))
    b += path(arc, "url(#ring)", 1.9)
    b += dot(626, 251, 9.5, "url(#moon)") + dot(1047, 173, 3.2, WHITE)
    b += '</g>'
    b += dot(695, 82, 98, "url(#corona)", .93) + dot(695, 82, 48, "url(#corona)")
    b += '<g transform="translate(695 82) rotate(-21)">'
    b += '<path fill="#FFF6C7" d="M-121 0Q-3 -1.5 0 -4Q3 -1.5 127 0Q3 1.5 0 4Q-3 1.5 -121 0Z"/>'
    b += spark(0, 0, 22) + dot(0, 0, 5, WHITE) + '</g>'
    b += '<rect width="1080" height="404" fill="#888" opacity=".135" filter="url(#film)"/>'
    b += mark(72, 65, 17) + label(106, 72, "NIGHT ATLAS", 20, WHITE, 700, mono=True, track=2.2)
    b += label(280, 72, "/ 01", 20, EMBER, 500, mono=True)
    b += label(49, 184, "One GPU.", 86, WHITE, 700, track=-4.5)
    b += label(49, 271, "Zero Cloud.", 86, "url(#title-ink)", 700, track=-4.5)
    b += label(55, 347, "Qwen4", 24, WHITE, 600) + label(155, 347, "/", 24, EMBER)
    b += label(183, 347, "Glimmer 1.5", 24, WHITE, 600) + label(345, 347, "/", 24, EMBER)
    b += label(373, 347, "Qwen3", 24, WHITE, 600)
    return svg(1080, 404, "Local LLM Assistant Playbook", "Night Atlas. One GPU. Zero Cloud. Qwen4, Glimmer 1.5 and Qwen3.", b, ECLIPSE, grain=0)


BADGES = {
    "hardware": (EMBER, "RTX 3090", "24 GB",
                 "M-6-6h12v12H-6zM-2.5-2.5h5v5h-5zM-3-9v3M0-9v3M3-9v3M-3 6v3M0 6v3M3 6v3"
                 "M-9-3h3M-9 0h3M-9 3h3M6-3h3M6 0h3M6 3h3"),
    "corpus": (ICE, "Questions", "", "M-8-6h12v9h-5l-4 3V3h-3zM7-3h1v9H5v2L2 6H0M-5-2h1m2 0h1m2 0h0"),
    "samples": (SUN, "Runs", "", "M-8 7V2M-4 7V-4M0 7V-1M4 7V-8M8 7V-5"),
    "offline": (SKY, "Offline tests", "", "M-6-8h-3V8h3M6-8h3V8H6M-5 0l3 3 6-7")
}


def badge(name, count=None):
    color, text, suffix, icon = BADGES[name]
    if count is not None:
        text = f"{count:,} {text.lower()}"
    effect = f"""
<radialGradient id="tint"><stop stop-color="{color}" stop-opacity=".24"/>
<stop offset="1" stop-color="{color}" stop-opacity="0"/></radialGradient>
<linearGradient id="rim" x2="1" y2="0"><stop stop-color="{color}" stop-opacity=".7"/>
<stop offset="1" stop-color="{color}" stop-opacity=".04"/></linearGradient>"""
    b = dot(17, 18, 30, "url(#tint)")
    b += '<rect x=".6" y=".6" width="148.8" height="34.8" rx="8.5" stroke="url(#rim)" fill="none"/>'
    b += path(icon, color, 1.65, attrs='transform="translate(19 18)" stroke-linejoin="round" stroke-linecap="round"')
    b += path("M37 9V27", color, 1, .32)
    b += label(44, 23, text, 13.5 if suffix else 14, WHITE, 700)
    if suffix:
        b += label(142, 22.5, suffix, 11, color, 700, "end", True)
    title = text + (" · 24 GiB" if suffix else "")
    return svg(150, 36, title, "Night Atlas · " + title, b, effect, 9)


def responsive(plate, compact):
    # The full chart remains the default in viewers without CSS media queries.
    return ("""<style>@media (max-width:600px){.wide{display:none}.compact{display:inline}}</style>"""
            f'<g class="wide">{plate}</g><g class="compact" display="none">{compact}</g>')


def heading(n, title, caption):
    b = mark(49, 42, 13) + label(78, 48, f"NIGHT ATLAS  /  {n:02}", 17, EMBER, 700, mono=True, track=1.6)
    b += label(922, 48, "RTX 3090   /   3 CLIENTS", 16, FAINT, 500, "end", True, .7)
    b += label(33, 108, title, 43, WHITE, 700, track=-1.65)
    b += label(36, 147, caption, 21, FAINT)
    return b


def point(kind, x, y, color, r=6):
    if kind == 0:
        return dot(x, y, r, color)
    return path(f"M{x} {y-r-1}l{r+1} {r+1} -{r+1} {r+1} -{r+1} -{r+1}Z", "none", 0, 1, color)


def comparison(summary):
    runs = summary["runs"]
    rows = [(p, runs[p]["full-3"], runs[p]["lookup-3"]) for p in NAMES]
    top = max(s["p95_ms"] for _, a, b in rows for s in (a, b))
    step = math.ceil(top / 5 / 100) * 100
    b = heading(1, "Accuracy and response time", "Each row covers 32 questions, with three attempts per question.")
    b += label(36, 201, "PROFILE", 16, FAINT, 600, mono=True, track=1.1)
    b += label(232, 201, "CONTEXT", 16, FAINT, 600, mono=True, track=1.1)
    b += label(426, 201, "EXACT", 16, FAINT, 600, "end", True, 1.1)
    b += label(922, 201, "P95 MS", 16, FAINT, 600, "end", True, 1.1)
    x0, width = 462, 353
    for i in range(6):
        x = x0 + i * width / 5
        b += label(x, 201, i * step, 14, FAINT, 500, "middle", True)
        b += path(f"M{x} 217V630", LINE, 1, attrs='stroke-dasharray="3 5"')
    alt = []
    for i, (p, full, lookup) in enumerate(rows):
        y = 217 + i * 104
        b += path(f"M36 {y}H924")
        b += label(36, y + 44, SHORT[p].split()[0], 24, WHITE, 700, track=-.6)
        sub = {"qwen4": "35B-A3B", "glimmer": "1.5 30B", "glimmer-fast": "1.5 prefix", "qwen3": "14B AWQ"}
        b += label(36, y + 73, sub[p], 17, FAINT, 500, mono=True)
        for j, (mode, c, m) in enumerate([("Full", EMBER, full), ("Lookup", ICE, lookup)]):
            cy = y + 33 + j * 38
            b += point(j, 240, cy, c, 5)
            b += label(258, cy + 7, mode, 20, c, 600)
            b += label(426, cy + 7, f'{m["passed"]}/{m["n"]}', 21, WHITE, 600, "end", True)
            end = round(x0 + width * m["p95_ms"] / (5 * step), 2)
            b += path(f"M{x0} {cy}H{x0+width}", LINE, 2)
            b += path(f"M{x0} {cy}H{end}", c, 3.5)
            b += dot(end, cy, 13, c, .12) + point(j, end, cy, c)
            b += label(922, cy + 7, f'{m["p95_ms"]:,.0f}', 21, WHITE, 600, "end", True)
            alt.append(f'{NAMES[p]} {mode} {m["passed"]}/{m["n"]}, p95 {m["p95_ms"]:.0f} ms.')
    b += path("M36 633H924")
    b += label(36, 673, "Full = 64 records", 19, EMBER, 600)
    b += label(236, 673, "Lookup = matching records", 19, ICE, 600)
    b += label(922, 673, "Shorter lines are faster", 19, FAINT, 500, "end")
    mobile = label(36, 67, "Accuracy and response time", 48, WHITE, 700, track=-1.6)
    for x, name in [(354, "Context"), (667, "Correct"), (920, "p95 ms")]:
        mobile += label(x, 132, name, 32, FAINT, 500, "end" if x > 400 else "start")
    for i, (p, full, lookup) in enumerate(rows):
        y = 156 + i*132
        mobile += path(f"M36 {y}H924", LINE, 2)
        mobile += label(36, y+78, SHORT[p], 36, WHITE, 700, track=-1)
        for j, (name, c, row) in enumerate((("Full", EMBER, full), ("Lookup", ICE, lookup))):
            cy = y + 51 + j*57
            mobile += point(j, 332, cy-12, c, 9)
            mobile += label(354, cy, name, 34, c, 600)
            mobile += label(667, cy, f'{row["passed"]}/{row["n"]}', 34, WHITE, 600, "end", True)
            mobile += label(920, cy, f'{row["p95_ms"]:,.0f}', 34, WHITE, 600, "end", True)
    return svg(960, 704, "Accuracy and p95 latency", " ".join(alt), responsive(b, mobile))


def deadline_data():
    timed = {}
    for p in NAMES:
        rows = (ROOT / f"results/{p}.jsonl").read_text(encoding="utf-8").splitlines()
        selected = [r for s in rows if (r := json.loads(s))["workers"] == 3 and r["mode"] == "lookup"]
        require(len(selected) == 96, f"{p} deadline denominator")
        timed[p] = sorted(r["ms"] for r in selected if r["verdict"] == "pass")
    return timed


def deadline(summary):
    times = deadline_data()
    b = heading(2, "Correct answers by deadline", "Lookup only. Each line counts correct answers delivered within the time shown.")
    left, right, base, height = 87, 908, 469, 255

    def sx(ms):
        return round(left + (right-left) * math.log2(ms / 62.5) / 6, 2)

    def sy(n):
        return round(base - n * height / 96, 2)

    for t in (62.5, 125, 250, 500, 1000, 2000, 4000):
        x = sx(t)
        b += path(f"M{x} {base-height}V{base}", LINE, 1, attrs='stroke-dasharray="4 5"')
        b += label(x, base + 31, f"{t:g} ms" if t < 1000 else f"{t/1000:g} s", 17, FAINT, 500, "middle", True)
    b += label(36, 185, "CORRECT / 96", 15, FAINT, 600, mono=True, track=1.1)
    b += label(922, 185, "TIME  /  LOG SCALE", 15, FAINT, 600, "end", True, 1.1)
    for n in range(0, 97, 24):
        b += label(64, sy(n) + 6, n, 17, FAINT, 500, "end", True)
        b += path(f"M{left} {sy(n)}H{right}", LINE, 1.2)
    styles = {"qwen4": "", "glimmer": "14 4", "glimmer-fast": "8 4", "qwen3": "2 4"}
    alt = []
    ticks = [250, 500, 1000, 2000, 4000]
    cols = (378, 515, 646, 776, 910)
    for x, tick in zip(cols, ticks):
        b += label(x, 555, f"{tick} ms" if tick < 1000 else f"{tick//1000} s", 18, FAINT, 500, "end", True)
    b += label(36, 555, "PROFILE", 16, FAINT, 600, mono=True, track=1.1)
    b += path("M36 570H924")
    for idx, (p, good) in enumerate(times.items()):
        require(len(good) == summary["runs"][p]["lookup-3"]["passed"], p + " pass count")
        require(good and min(good) >= 62.5 and max(good) <= 4000, p + " extend plot domain")
        color = COLORS[p]
        attrs = 'stroke-linecap="round" stroke-linejoin="round"'
        if styles[p]:
            attrs += f' stroke-dasharray="{styles[p]}"'
        # Trailing plateaus for close scores meet at 92/96, 93/96 and 96/96.
        # Mark the final correct response and put exact counts in the table.
        coords = "".join(f"H{sx(ms)}V{sy(i)}" for i, ms in enumerate(good, 1))
        b += path(f"M{left} {base}" + coords + f"H{right}", color, 3.2, attrs=attrs)
        b += dot(sx(good[-1]), sy(len(good)), 5, color)
        y = 602 + idx * 38
        b += path(f"M38 {y-7}H80", color, 3.2, attrs=attrs)
        b += label(99, y, SHORT[p], 22, WHITE, 600)
        counts = [sum(ms <= t for ms in good) for t in ticks]
        for x, n in zip(cols, counts):
            b += label(x, y, n, 21, color if n else FAINT, 600, "end", True)
        alt.append(f'{NAMES[p]} {", ".join(map(str, counts))}.')
    desc = "Correct out of 96 at 250 ms, 500 ms, 1 s, 2 s and 4 s. " + " ".join(alt)
    mobile = label(36, 78, "Correct answers by deadline", 48, WHITE, 700, track=-1.6)
    mobile += label(36, 139, "Lookup · 3 clients · 96 attempts per profile", 34, FAINT)
    for x, tick in zip((454, 615, 765, 915), ticks):
        mobile += label(x, 238, f"{tick} ms" if tick < 1000 else f"{tick//1000} s", 33, FAINT, 500, "end")
    for i, (p, good) in enumerate(times.items()):
        y = 268 + i*118
        mobile += path(f"M36 {y}H924", LINE, 2)
        mobile += label(36, y+71, SHORT[p], 36, WHITE, 700, track=-1)
        for x, tick in zip((454, 615, 765, 915), ticks):
            n = sum(ms <= tick for ms in good)
            mobile += label(x, y+71, n, 40, COLORS[p], 700, "end", True)
            mobile += path(f"M{x-106} {y+91}h106", LINE, 7)
            if n:
                mobile += path(f"M{x-106} {y+91}h{106*n/96:.1f}", COLORS[p], 7)
    return svg(960, 752, "Correct answers by deadline", desc, responsive(b, mobile))


def misses(csv_text):
    errors = {p: [0]*32 for p in NAMES}
    for r in csv.DictReader(io.StringIO(csv_text)):
        errors[r["profile"]][int(r["id"][1:])-1] += int(r["n"]) - int(r["passes"])
    return errors


def question_map(csv_text):
    b = mark(49, 42, 13) + label(78, 48, "NIGHT ATLAS  /  03", 17, EMBER, 700, mono=True, track=1.6)
    b += label(922, 48, "ALL 1,536 RESPONSES", 16, FAINT, 500, "end", True, .7)
    b += label(33, 108, "Where the models missed", 43, WHITE, 700, track=-1.65)
    b += label(36, 147, "One column per question. Numbers show misses across 12 attempts.", 21, FAINT)
    alt = []
    errors = misses(csv_text)

    def pos(q):
        return 202 + 20*q + (q//8)*12

    for j, title in enumerate(("Lookup", "Conversation", "Uncertainty", "Notes")):
        x = pos(j*8)
        b += label(x+70, 202, title, 19, WHITE, 600, "middle")
        b += path(f"M{x-8} 218h156", LINE, 1.5)
    b += label(923, 242, "TOTAL", 15, FAINT, 600, "end", True)
    for q in range(32):
        b += label(pos(q), 242, f"{q+1:02d}", 13, FAINT, 500, "middle", True)
    for i, (p, ns) in enumerate(errors.items()):
        y = 281+i*54
        b += label(36, y+7, SHORT[p], 20, WHITE, 600, track=-.45)
        for q, n in enumerate(ns):
            x = pos(q)
            if n:
                b += f'<rect x="{x-9}" y="{y-13}" width="18" height="26" rx="4" fill="{EMBER if n>6 else SUN}"/>'
                b += label(x, y+5, n, 14, "#181613", 700, "middle", True, -.7)
            else:
                b += dot(x, y, 4.3, ICE, .74)
        b += label(923, y+7, sum(ns), 20, WHITE, 600, "end", True)
        failed = ", ".join(f"Q{i:02d} ({n})" for i, n in enumerate(ns, 1) if n)
        alt.append(f'{NAMES[p]} missed {sum(ns)} of 384. {failed}')
    b += path("M36 479H924")
    b += dot(44, 514, 5, ICE, .8) + label(61, 521, "12 correct", 19, WHITE, 500)
    b += label(206, 521, "1–6 misses", 19, SUN, 600) + label(352, 521, "7–12 misses", 19, EMBER, 600)
    b += label(923, 521, "2 contexts × 2 loads × 3 repeats", 19, FAINT, 500, "end")
    mobile = label(36, 74, "Misses by question type", 46, WHITE, 700, track=-1.5)
    mobile += label(36, 129, "96 attempts per group across all settings", 34, FAINT)
    for j, title in enumerate(("Lookup", "Turns", "Unsure", "Notes")):
        mobile += label(390+149*j, 207, title, 32, FAINT, 500, "middle")
    for i, (p, ns) in enumerate(errors.items()):
        y = 232+i*76
        mobile += path(f"M36 {y}H924", LINE, 2)
        mobile += label(36, y+52, SHORT[p], 36, WHITE, 700, track=-1)
        for j in range(4):
            n = sum(ns[j*8:j*8+8])
            mobile += label(390+149*j, y+52, n, 38, EMBER if n else ICE, 700, "middle", True)
    return svg(960, 554, "Questions missed by each profile", " ".join(alt), responsive(b, mobile))


def artwork():
    source = build()
    summary = json.loads(source["results/summary.json"])
    runs = sum(row["n"] for model in summary["runs"].values() for k, row in model.items() if k != "sha256")
    questions = len(json.loads((ROOT / "data/questions.json").read_text(encoding="utf-8")))
    counts = {"samples": runs, "corpus": questions}
    images = {"hero": hero(), "results": comparison(summary), "latency": deadline(summary),
              "questions": question_map(source["results/cases.csv"])}
    images.update({k: badge(k, counts.get(k)) for k in BADGES})
    return {f"assets/{k}.svg": v for k, v in images.items()}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    pages = artwork()
    for filename, body in pages.items():
        dest = ROOT / filename
        if args.check:
            require(dest.read_bytes() == body.encode("utf-8"), f"stale {filename}")
        else:
            dest.write_bytes(body.encode("utf-8"))
    print(("Verified" if args.check else "Wrote") + f" {len(pages)} Night Atlas SVGs.")
