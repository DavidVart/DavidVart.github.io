"""Draws the pan-tilt step response as an SVG chart for the project page.

    python3 tools/step_chart.py data/pan-tilt-step-response-usb.csv static/img/pan-tilt/step-response.svg

The CSV comes from pantilt/stage4_step.py: for each 6-degree move, how far the picture had
turned in every camera frame after the move was sent. The four pan moves are drawn, each turned
so its final angle is positive. Standard library only.
"""

import csv
import statistics
import sys
from collections import defaultdict

W, H = 680, 320
L, R, T, B = 56, 20, 24, 48  # margins
X_MAX, Y_MIN, Y_MAX = 0.6, -0.5, 7.0
ASKED = 6.0
GREY, ACCENT, RED = "#5c5c5c", "#161616", "#c8341f"  # the site's colours: pencil grey, ink, a breadboard's red rail


def x(t):
    return L + (W - L - R) * t / X_MAX


def y(d):
    return T + (H - T - B) * (Y_MAX - d) / (Y_MAX - Y_MIN)


def main(src, dst):
    moves = defaultdict(list)
    for row in csv.DictReader(open(src)):
        if row["axis"] == "pan":
            moves[int(row["move"])].append((float(row["seconds"]), float(row["degrees"])))
    starts = []
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" '
           f'font-family="Source Sans 3, system-ui, sans-serif" font-size="13">',
           '<title>How the camera answers a 6-degree pan move</title>']
    # grid and axes
    for d in (0, 2, 4, 6):
        out.append(f'<line x1="{L}" x2="{W - R}" y1="{y(d):.1f}" y2="{y(d):.1f}" stroke="{GREY}" stroke-opacity="0.16"/>')
        out.append(f'<text x="{L - 8}" y="{y(d) + 4:.1f}" text-anchor="end" fill="{GREY}">{d}°</text>')
    for i in range(7):
        t = i / 10
        out.append(f'<text x="{x(t):.1f}" y="{H - B + 18}" text-anchor="middle" fill="{GREY}">{t:.1f} s</text>')
    out.append(f'<line x1="{L}" x2="{W - R}" y1="{y(0):.1f}" y2="{y(0):.1f}" stroke="{GREY}" stroke-opacity="0.6"/>')
    # what was asked: 6 degrees, the moment the move is sent
    out.append(f'<path d="M{x(0):.1f} {y(0):.1f} L{x(0):.1f} {y(ASKED):.1f} L{x(X_MAX):.1f} {y(ASKED):.1f}" '
               f'fill="none" stroke="{RED}" stroke-width="1.5" stroke-dasharray="5 4"/>')
    out.append(f'<text x="{x(X_MAX) - 4:.1f}" y="{y(ASKED) - 8:.1f}" text-anchor="end" fill="{RED}">asked for 6°</text>')
    # each pan move, frame by frame
    for points in moves.values():
        late = [d for t, d in points if t > 0.7]
        final = statistics.median(late)
        sign = 1 if final > 0 else -1
        pts = [(t, sign * d) for t, d in points if t <= X_MAX]
        start = next((t for t, d in pts if d > 0.6), None)
        if start:
            starts.append(start)
        path = " ".join(f"{'M' if i == 0 else 'L'}{x(t):.1f} {y(d):.1f}" for i, (t, d) in enumerate([(0, 0)] + pts))
        out.append(f'<path d="{path}" fill="none" stroke="{ACCENT}" stroke-width="1.6" stroke-opacity="0.8" '
                   f'stroke-linejoin="round"/>')
    # where the picture starts to move
    s = statistics.median(starts)
    out.append(f'<line x1="{x(s):.1f}" x2="{x(s):.1f}" y1="{y(Y_MAX):.1f}" y2="{y(0):.1f}" stroke="{GREY}" stroke-dasharray="2 3"/>')
    for k, words in enumerate(("nothing moves", "in the picture", f"for {s * 1000:.0f} ms")):
        out.append(f'<text x="{x(0.015):.1f}" y="{y(3.2) + 16 * k:.1f}" fill="{GREY}">{words}</text>')
    out.append(f'<text x="{x(0.47):.1f}" y="{y(3.3):.1f}" text-anchor="middle" fill="{ACCENT}">what the camera saw</text>')
    out.append(f'<text x="{L}" y="{H - 8}" fill="{GREY}">time since the move was sent</text>')
    out.append('</svg>')
    open(dst, "w").write("\n".join(out))
    print(f"wrote {dst}: {len(moves)} moves, picture starts moving after {s * 1000:.0f} ms (median)")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
