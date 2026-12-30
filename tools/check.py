"""Reproduce every published check offline with the current Python interpreter."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHECKS = (
    ("-m", "unittest", "discover", "-q"),
    ("tools/verify.py",),
    ("tools/render.py", "--check"),
    ("tools/glimmer_q8.py",),
    ("ordinals.py",),
    ("refresh.py",),
    ("tools/render_refresh.py", "--check"),
    ("tools/wording.py",),
    ("tools/replay.py",),
    ("tools/protocol.py",),
    ("tools/score_premises.py",),
    ("tools/diagnose.py",),
    ("tools/render_premises.py", "--check"),
    ("tools/render_share.py", "--check"),
    ("tools/score_absence.py",),
    ("tools/hints.py",),
    ("tools/score_routing.py",),
    ("tools/pending.py",),
    ("tools/selection.py",),
    ("tools/pickup.py",),
    ("tools/pickup.py", "--reopen"),
    ("tools/buyer.py",),
    ("tools/comparison.py",),
    ("tools/split_check.py", "--demo"),
    ("tools/score_names.py",),
)


def main():
    for args in CHECKS:
        # Keep each script's normal import path and stop at its first failure.
        print("+", *args, flush=True)
        subprocess.run([sys.executable, "-B", "-X", "utf8", *args], cwd=ROOT, check=True)
    print(f"All {len(CHECKS)} offline checks passed.")


if __name__ == "__main__":
    main()
