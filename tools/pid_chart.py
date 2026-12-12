"""Draws the self-levelling platform's tuning runs as an SVG chart for its project page.

    python3 tools/pid_chart.py data/platform-tuning-i10.csv data/platform-tuning-i7-i5-i3.csv \
        static/img/platform/tuning.svg

Each CSV comes from esp32/tuning/step_test.py: the arm's angle while the target jumps from 0
to 30 degrees ("up" phase), for one integral gain per run. Standard library only.
"""

import csv
import sys

W, H = 680, 340
L, R, T, B = 52, 96, 24, 48
X_MAX, Y_MIN, Y_MAX = 2.0, -4, 48
GRID, TEXT, TARGET = "#5c5c5c", "#5c5c5c", "#c8341f"  # pencil grey, and the red rail for the target
RUNS = [  # (run name in the CSV, label, colour, width)
    ("i 10, d 0.01", "i = 10", "#2457c5", 1.6),
    ("i 7, d 0.01", "i = 7", "#4f6db0", 1.6),
    ("i 5, d 0.01", "i = 5, kept", "#161616", 2.6),
    ("i 3, d 0.01", "i = 3", "#767676", 1.6),
]


def x(t):
    return L + (W - L - R) * t / X_MAX


def y(a):
    return T + (H - T - B) * (Y_MAX - a) / (Y_MAX - Y_MIN)


def main(*args):
    *sources, dst = args
    ups = {}
    for src in sources:
        for row in csv.DictReader(open(src)):
            if row["phase"] == "up" and row["run"]:
                ups.setdefault(row["run"], []).append((float(row["t"]), float(row["angle"])))
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" '
           f'font-family="Source Sans 3, system-ui, sans-serif" font-size="13">',
           "<title>The arm's angle after the target jumps to 30 degrees, for four integral gains</title>"]
    for a in (0, 15, 30, 45):
        out.append(f'<line x1="{L}" x2="{W - R}" y1="{y(a):.1f}" y2="{y(a):.1f}" stroke="{GRID}" stroke-opacity="0.16"/>')
        out.append(f'<text x="{L - 8}" y="{y(a) + 4:.1f}" text-anchor="end" fill="{TEXT}">{a}°</text>')
    for i in range(5):
        t = i * 0.5
        out.append(f'<text x="{x(t):.1f}" y="{H - B + 18}" text-anchor="middle" fill="{TEXT}">{t:.1f} s</text>')
    out.append(f'<path d="M{x(0):.1f} {y(0):.1f} L{x(0):.1f} {y(30):.1f} L{x(X_MAX):.1f} {y(30):.1f}" fill="none" '
               f'stroke="{TARGET}" stroke-width="1.2" stroke-dasharray="4 4" stroke-opacity="0.9"/>')
    ends = []
    for run, label, colour, width in RUNS:
        pts = ups.get(run)
        if not pts:
            continue
        t0 = pts[0][0]
        pts = [(t - t0, a) for t, a in pts if t - t0 <= X_MAX]
        d = " ".join(f"{'M' if k == 0 else 'L'}{x(t):.1f} {y(a):.1f}" for k, (t, a) in enumerate(pts))
        out.append(f'<path d="{d}" fill="none" stroke="{colour}" stroke-width="{width}" stroke-linejoin="round"/>')
        peak = max(a for _, a in pts)
        ends.append((y(pts[-1][1]), label, colour, peak))
    ends.sort()
    last = -99
    for yy, label, colour, peak in ends:  # labels at the right, nudged apart
        yy = max(yy, last + 15)
        last = yy
        out.append(f'<text x="{W - R + 8}" y="{yy + 4:.1f}" fill="{colour}">{label}</text>')
    out.append(f'<text x="{L}" y="{H - 8}" fill="{TEXT}">time since the target jumped to 30°</text>')
    out.append("</svg>")
    open(dst, "w").write("\n".join(out))
    print(f"wrote {dst}: " + ", ".join(f"{label} peak {peak:.1f}°" for _, label, _, peak in ends))


if __name__ == "__main__":
    main(*sys.argv[1:])
