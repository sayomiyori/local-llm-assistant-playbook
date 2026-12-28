"""Draw the author's wordmark and the benchmark figures from the verified traces."""
import argparse
import csv
from html import escape
import io
import json
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.verify import ROOT, NAMES, build, require  # noqa: E402

SHORT = {"qwen4": "Qwen4", "glimmer": "Glimmer", "glimmer-fast": "Glimmer prefix", "qwen3": "Qwen3"}
BADGES = ("hardware", "corpus", "samples", "offline")
THEME = """
<style>
  :root {color-scheme:light dark}
  text {font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Arial,sans-serif;font-variant-numeric:tabular-nums}
  .paper {fill:#ffffff}
  .ink {fill:#17191b}
  .muted {fill:#545c65}
  .rule {fill:#d9dfe5}
  .zero {fill:#828a94}
  .accent {fill:#0959ce}
  .inverted {fill:#ffffff}
  .outline {stroke:#d2d8de}
  .stroke-ink {stroke:#17191b}
  .stroke-muted {stroke:#545c65}
  .stroke-accent {stroke:#0959ce}
  .compact {display:none}
  @media (prefers-color-scheme:dark) {
    .paper {fill:#0d1117}
    .ink {fill:#f0f3f6}
    .muted {fill:#adb6c0}
    .rule {fill:#313841}
    .zero {fill:#737d88}
    .accent {fill:#85baff}
    .inverted {fill:#0d1117}
    .outline {stroke:#444c56}
    .stroke-ink {stroke:#f0f3f6}
    .stroke-muted {stroke:#adb6c0}
    .stroke-accent {stroke:#85baff}
  }
  @media (max-width:600px) {
    .wide {display:none}
    .compact {display:inline}
  }
</style>"""


def svg(w, h, title, alt, content, compact=""):
    if compact:
        content = f'<g class="wide">{content}</g>\n<g class="compact">{compact}</g>'
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-labelledby="title description" xml:lang="en">
<title id="title">{escape(title)}</title>
<desc id="description">{escape(alt)}</desc>
{THEME}
<rect class="paper" width="{w}" height="{h}"/>
{content}
</svg>
"""


def label(x, y, value, size=20, color="ink", weight=400, anchor="start"):
    return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-weight="{weight}" '
            f'font-size="{size}" class="{color}">{escape(str(value))}</text>\n')


def rect(x, y, width, height, color="rule"):
    return f'<rect x="{x}" y="{y}" width="{width}" height="{height}" class="{color}"/>\n'


def wordmark():
    # Keep the two descenders and the square dots identical across platforms.
    letters = {
        "s": (64, "M53 17C51 6 42 1 29 1C15 1 7 7 7 16C7 38 54 24 54 47C54 58 45 64 30 64C16 64 6 57 5 46"),
        "a": (72, "M60 32C60 13 49 1 33 1C16 1 5 13 5 32C5 51 16 64 33 64C49 64 60 51 60 32M60 1V64"),
        "y": (68, "M2 1L28 63H36M60 1L32 75Q26 91 11 91H4"),
        "o": (72, "M62 32C62 13 51 1 34 1C16 1 5 13 5 32C5 52 16 64 34 64C51 64 62 52 62 32Z"),
        "m": (100, "M5 1V64M5 28C5 10 14 1 27 1C40 1 48 10 48 25V64M48 28C48 10 57 1 70 1C83 1 91 10 91 25V64"),
        "i": (20, "M7 1V64"),
        "r": (44, "M5 1V64M5 32C5 12 16 2 32 2H39"),
    }
    name = "sayomiyori"
    advance = sum(letters[ch][0]+8 for ch in name)-8
    x = (960-advance)//2
    b = ""
    for ch in name:
        width, d = letters[ch]
        b += (f'<path class="stroke-ink" fill="none" stroke-width="15" '
              f'transform="translate({x} 56)" d="{d}"/>\n')
        if ch == "i":
            b += rect(x-1, 28, 16, 16, "accent")
        x += width+8
    return b


def hero():
    return svg(960, 176, "sayomiyori", "Local LLM Assistant Playbook by sayomiyori", wordmark())


def badge(title, value):
    b = '<rect class="outline" x=".5" y=".5" width="147" height="35" rx="3" fill="none"/>'
    b += label(12, 23, title, 14, "muted")
    b += label(136, 23, value, 14, "ink", 600, "end")
    return svg(148, 36, f"{title} {value}", f"{title} {value}", b)


def comparison(summary):
    runs = summary["runs"]
    rows = [(p, runs[p]["full-3"], runs[p]["lookup-3"]) for p in NAMES]
    top = max(s["p95_ms"] for _, a, b in rows for s in (a, b))
    b = label(24, 48, "Response time at p95", 36, "ink", 600)
    b += label(936, 48, "3 parallel requests", 20, "muted", 400, "end")
    b += label(24, 104, "Profile", 18, "muted")
    b += label(248, 104, "Context", 18, "muted")
    b += label(352, 104, "Latency in ms", 18, "muted")
    b += label(936, 104, "Correct", 18, "muted", 400, "end")
    mobile = label(24, 60, "Response time at p95", 44, "ink", 600)
    for x, name in [(24, "Profile"), (336, "Context"), (680, "Time (ms)"), (936, "Correct")]:
        mobile += label(x, 112, name, 32, "muted", 400, "end" if x > 400 else "start")
    alt = []
    for i, (p, full, lookup) in enumerate(rows):
        y = 124 + i*104
        b += rect(24, y, 912, 1)
        b += label(24, y+60, NAMES[p].replace(" · ", " "), 22, "ink", 600)
        mobile += rect(24, y, 912, 2)
        mobile += label(24, y+65, SHORT[p], 36, "ink", 600)
        for j, (mode, c, row) in enumerate([("Full", "muted", full), ("Lookup", "accent", lookup)]):
            cy = y + 32 + j*40
            ms = row["p95_ms"]
            width = round(396 * ms / top, 2)
            result = f'{row["passed"]}/{row["n"]}'
            b += label(248, cy+7, mode, 20, c)
            b += rect(352, cy-8, width, 16, c)
            b += label(round(364+width, 2), cy+7, f"{ms:,.0f}", 20, "ink", 500)
            b += label(936, cy+7, result, 22, "ink", 500, "end")
            my = y + 40 + j*48
            mobile += label(336, my, mode, 34, c)
            mobile += label(680, my, f"{ms:,.0f}", 34, "ink", 500, "end")
            mobile += label(936, my, result, 34, "ink", 500, "end")
            alt.append(f'{NAMES[p]} {mode} {result}, p95 {ms:.0f} ms.')
    return svg(960, 552, "Latency and accuracy with three clients", " ".join(alt), b, mobile)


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
    b = label(24, 48, "Correct answers by deadline", 36, "ink", 600)
    b += label(936, 48, "Lookup with 3 clients, log time scale", 20, "muted", 400, "end")
    left, right, base, height = 64, 900, 420, 324

    def sx(ms):
        return round(left+(right-left)*math.log2(ms/62.5)/6, 2)

    def sy(n):
        return round(base-n*height/96, 2)

    for t in (62.5, 125, 250, 500, 1000, 2000, 4000):
        x = sx(t)
        b += rect(x, base, 1, 8, "muted")
        tick_label = f"{t:g} ms" if t < 1000 else f"{t/1000:g} s"
        b += label(x, base+36, tick_label, 18, "muted", 400, "middle")
    for n in range(0, 97, 24):
        b += label(48, sy(n)+6, n, 18, "muted", 400, "end")
        b += rect(left, sy(n), right-left, 1)
    # Anchor names to a step rather than the endpoints, where three scores differ by four.
    styles = {"qwen4": ("ink", "", 66, -1), "glimmer": ("accent", "", 32, 1),
              "glimmer-fast": ("ink", "8 5", 42, 1), "qwen3": ("muted", "3 4", 34, -1)}
    mobile = label(24, 64, "Correct answers by deadline", 44, "ink", 600)
    mobile += label(24, 120, "96 lookup requests per profile", 34, "muted")
    ticks = [250, 500, 1000, 2000, 4000]
    cols = (448, 608, 724, 828, 936)
    for x, tick in zip(cols, ticks):
        unit = f"{tick} ms" if tick < 1000 else f"{tick//1000} s"
        mobile += label(x, 192, unit, 32, "muted", 400, "end")
    alt = []
    for idx, (p, good) in enumerate(times.items()):
        require(len(good) == summary["runs"][p]["lookup-3"]["passed"], p + " pass count")
        require(good and min(good) >= 62.5 and max(good) <= 4000, p + " extend plot domain")
        color, pattern, n, side = styles[p]
        require(n <= len(good), f"adjust label position for {p}")
        extra = f' stroke-dasharray="{pattern}"' if pattern else ""
        points = "".join(f"H{sx(ms)}V{sy(i)}" for i, ms in enumerate(good, 1))
        b += (f'<path d="M{left} {base}{points}H{right}" fill="none" '
              f'class="stroke-{color}" stroke-width="3"{extra}/>\n')
        x, y = sx(good[n-1]), sy(n)
        b += rect(x-3, y-3, 6, 6, color)
        b += rect(round(x+min(0, side*16), 2), y, 16, 1, color)
        b += label(round(x+side*24, 2), y+7, SHORT[p], 20, color, 600, "start" if side>0 else "end")
        counts = [sum(ms <= t for ms in good) for t in ticks]
        alt.append(f'{NAMES[p]} {", ".join(map(str, counts))}.')
        my = 208+idx*64
        mobile += rect(24, my, 912, 2)
        mobile += label(24, my+44, SHORT[p], 34, "ink", 600)
        for tx, total in zip(cols, counts):
            mobile += label(tx, my+44, total, 34, "ink", 400, "end")
    desc = "Lookup, correct out of 96 at 250 ms, 500 ms, 1 s, 2 s and 4 s. " + " ".join(alt)
    return svg(960, 480, "Correct answers by deadline on a logarithmic time axis", desc, b, mobile)

def misses(csv_text):
    errors = {p: [0]*32 for p in NAMES}
    for r in csv.DictReader(io.StringIO(csv_text)):
        errors[r["profile"]][int(r["id"][1:])-1] += int(r["n"]) - int(r["passes"])
    return errors



def question_map(csv_text):
    errors = misses(csv_text)
    groups = ("Lookup", "Conversation", "Uncertainty", "Notes")
    b = label(24, 48, "Misses per question", 36, "ink", 600)
    b += label(936, 48, "12 attempts per question", 20, "muted", 400, "end")
    mobile = label(24, 60, "Misses by question type", 44, "ink", 600)
    mobile += label(24, 112, "96 attempts per group per profile", 32, "muted")
    alt = []

    def pos(q):
        return 200+20*q+(q//8)*12

    for j, title in enumerate(groups):
        x = pos(j*8)
        b += label(x+70, 104, title, 18, "muted", 500, "middle")
        b += rect(x-8, 120, 156, 1)
        short = ("Lookup", "Turns", "Unsure", "Notes")[j]
        mobile += label(384+156*j, 168, short, 32, "muted", 400, "middle")
    b += label(936, 148, "Total", 16, "muted", 400, "end")
    for q in range(32):
        b += label(pos(q), 148, f"{q+1:02d}", 14, "muted", 400, "middle")
    for i, (p, counts) in enumerate(errors.items()):
        y = 188+i*48
        b += label(24, y+7, SHORT[p], 20, "ink", 500)
        for q, n in enumerate(counts):
            x = pos(q)
            if n:
                b += rect(x-9, y-12, 18, 24, "accent")
                b += label(x, y+5, n, 14, "inverted", 600, "middle")
            else:
                b += rect(x-3, y-3, 6, 6, "zero")
        b += label(936, y+7, sum(counts), 20, "ink", 600, "end")
        failed = ", ".join(f"Q{k:02d} ({n})" for k, n in enumerate(counts, 1) if n)
        alt.append(f'{NAMES[p]} missed {sum(counts)} of 384. {failed}')
        my = 184+i*56
        mobile += rect(24, my, 912, 2)
        mobile += label(24, my+40, SHORT[p], 34, "ink", 600)
        for j in range(4):
            n = sum(counts[j*8:j*8+8])
            mobile += label(384+156*j, my+40, n, 34, "accent" if n else "muted", 500, "middle")
    b += rect(24, 364, 912, 1)
    b += rect(24, 388, 8, 8, "zero")
    b += label(44, 399, "No misses", 18, "muted")
    b += rect(176, 388, 8, 8, "accent")
    b += label(196, 399, "Misses", 18, "muted")
    b += label(936, 399, "384 responses per profile", 18, "muted", 400, "end")
    return svg(960, 424, "Misses by question and profile", " ".join(alt), b, mobile)


def artwork():
    source = build()
    summary = json.loads(source["results/summary.json"])
    runs = sum(row["n"] for model in summary["runs"].values() for k, row in model.items() if k != "sha256")
    questions = len(json.loads((ROOT / "data/questions.json").read_text(encoding="utf-8")))
    device = json.loads((ROOT / "profiles.json").read_text(encoding="utf-8"))["hardware"]["device"]
    images = {"hero": hero(), "results": comparison(summary), "latency": deadline(summary),
              "questions": question_map(source["results/cases.csv"]),
              "hardware": badge("GPU", device.removeprefix("1 x NVIDIA GeForce ")),
              "samples": badge("Runs", f"{runs:,}"), "corpus": badge("Questions", questions),
              "offline": badge("Tests", "Offline")}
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
    print(("Verified" if args.check else "Wrote") + f" {len(pages)} SVGs.")
