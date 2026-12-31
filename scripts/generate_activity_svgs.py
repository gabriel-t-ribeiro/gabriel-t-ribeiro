"""Generate cumulative and weekly dark-terminal GitHub activity SVGs.

Uses only the Python standard library. Supports:
  - Offline mode:  python3 scripts/generate_activity_svgs.py --input-json path/to/gh_stats.json
  - Live mode:     GH_TOKEN=... python3 scripts/generate_activity_svgs.py
  - Local fallback: falls back to `gh api graphql` when GH_TOKEN is unset.
"""
import argparse
from datetime import datetime
from html import escape
import json
import os
from pathlib import Path
import subprocess
import sys
import urllib.request

W, H = 840, 460
FONT = "ui-monospace, 'SF Mono', 'JetBrains Mono', Menlo, Consolas, monospace"
FG, DIM, MUTE = "#eceef2", "#a2a8b3", "#6c7380"
BLUE, VIOLET, TEAL, AMBER = "#8fb0ff", "#b89cff", "#6fe0d0", "#ffc65c"

GRAPHQL_QUERY = """
{
  viewer {
    login
    repositories(ownerAffiliations: OWNER, privacy: PUBLIC) { totalCount }
    contributionsCollection {
      totalCommitContributions
      restrictedContributionsCount
      totalPullRequestContributions
      totalIssueContributions
      contributionCalendar {
        totalContributions
        weeks {
          firstDay
          contributionDays {
            date
            contributionCount
          }
        }
      }
    }
  }
}
"""


def fetch_viewer_stats():
    token = os.environ.get("GH_TOKEN", "").strip()
    if token:
        payload = json.dumps({"query": GRAPHQL_QUERY}).encode("utf-8")
        req = urllib.request.Request(
            "https://api.github.com/graphql",
            data=payload,
            headers={
                "Authorization": f"bearer {token}",
                "Content-Type": "application/json",
                "User-Agent": "gabriel-t-ribeiro-activity-svg",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        if "errors" in data:
            raise RuntimeError(f"GitHub GraphQL error: {data['errors']}")
        return data["data"]["viewer"]

    proc = subprocess.run(
        ["gh", "api", "graphql", "-f", f"query={GRAPHQL_QUERY}"],
        check=True,
        capture_output=True,
        text=True,
    )
    data = json.loads(proc.stdout)
    return data["data"]["viewer"]


def runs(x, y, parts, size=18, weight=400, anchor="start"):
    spans = "".join(f'<tspan fill="{c}">{escape(t)}</tspan>' for t, c in parts)
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
        f'text-anchor="{anchor}" xml:space="preserve">{spans}</text>'
    )


def scene(title, body):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">
<defs>
  <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#5b8cff"/><stop offset="0.55" stop-color="#7a5cf0"/><stop offset="1" stop-color="#2fb8b0"/>
  </linearGradient>
  <radialGradient id="glow" cx="0.2" cy="0.1" r="0.7">
    <stop offset="0" stop-color="#fff" stop-opacity="0.35"/><stop offset="1" stop-color="#fff" stop-opacity="0"/>
  </radialGradient>
  <linearGradient id="win" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#171a21"/><stop offset="1" stop-color="#0d0f14"/>
  </linearGradient>
  <linearGradient id="lineGrad" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="#8fb0ff"/><stop offset="0.55" stop-color="#b89cff"/><stop offset="1" stop-color="#6fe0d0"/>
  </linearGradient>
  <linearGradient id="areaGrad" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#6fe0d0" stop-opacity="0.28"/>
    <stop offset="0.6" stop-color="#7a5cf0" stop-opacity="0.10"/>
    <stop offset="1" stop-color="#0d0f14" stop-opacity="0.0"/>
  </linearGradient>
  <filter id="shadow" x="-20%" y="-20%" width="140%" height="150%">
    <feDropShadow dx="0" dy="18" stdDeviation="20" flood-color="#000" flood-opacity="0.45"/>
  </filter>
</defs>
<rect width="{W}" height="{H}" rx="24" fill="url(#bg)"/>
<rect width="{W}" height="{H}" rx="24" fill="url(#glow)"/>
<g filter="url(#shadow)">
  <rect x="42" y="34" width="{W - 84}" height="{H - 68}" rx="16" fill="url(#win)"/>
</g>
<rect x="42.5" y="34.5" width="{W - 85}" height="{H - 69}" rx="16" fill="none" stroke="#fff" stroke-opacity="0.12"/>
<line x1="42" y1="74" x2="{W - 42}" y2="74" stroke="#fff" stroke-opacity="0.07"/>
<circle cx="72" cy="54" r="6.5" fill="#ff5f57"/>
<circle cx="93" cy="54" r="6.5" fill="#febc2e"/>
<circle cx="114" cy="54" r="6.5" fill="#28c840"/>
<g font-family="{FONT}">
{runs(W / 2, 60, [(title, MUTE)], 15.5, 500, "middle")}
{body}
</g></svg>
'''


def smooth_path(pts):
    """Catmull-Rom to cubic Bezier SVG path."""
    if len(pts) < 2:
        return ""
    d = [f"M {pts[0][0]:.1f},{pts[0][1]:.1f}"]
    for i in range(len(pts) - 1):
        p0 = pts[max(0, i - 1)]
        p1 = pts[i]
        p2 = pts[i + 1]
        p3 = pts[min(len(pts) - 1, i + 2)]
        c1x = p1[0] + (p2[0] - p0[0]) / 6.0
        c1y = p1[1] + (p2[1] - p0[1]) / 6.0
        c2x = p2[0] - (p3[0] - p1[0]) / 6.0
        c2y = p2[1] - (p3[1] - p1[1]) / 6.0
        d.append(f"C {c1x:.1f},{c1y:.1f} {c2x:.1f},{c2y:.1f} {p2[0]:.1f},{p2[1]:.1f}")
    return " ".join(d)


def build_svg(viewer, mode):
    cc = viewer["contributionsCollection"]
    cal = cc["contributionCalendar"]
    weeks = cal["weeks"]
    weekly = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in weeks]
    dates = [datetime.strptime(w["firstDay"], "%Y-%m-%d") for w in weeks]

    total = cal["totalContributions"]
    private = cc["restrictedContributionsCount"]
    public = total - private
    prs = cc["totalPullRequestContributions"]
    issues = cc["totalIssueContributions"]
    repos = viewer["repositories"]["totalCount"]
    peak_val = max(weekly) if weekly else 0

    x = 76
    b = []
    if mode == "cumulative":
        title = "zsh — github-activity · cumulative"
        b.append(runs(x, 114, [("❯ ", VIOLET), ("gh activity ", FG), ("--cumulative --12m", DIM)], 21))
        if private > 0:
            summary_parts = [
                ("✓ ", TEAL),
                (f"{total:,} contributions", FG),
                (" · ", MUTE),
                (f"{public:,} public", BLUE),
                (" · ", MUTE),
                (f"{private:,} private", AMBER),
            ]
        else:
            summary_parts = [
                ("✓ ", TEAL),
                (f"{total:,} contributions", FG),
                (" · ", MUTE),
                ("public + private", BLUE),
            ]
        b.append(runs(x, 148, summary_parts, 18))
        subtitle = "Cumulative progress (rolling 12 months · no streak pressure)"
        vals = []
        acc = 0
        for v in weekly:
            acc += v
            vals.append(acc)
        raw_max = max(vals) * 1.12 if vals else 100
        step = 300 if raw_max <= 1500 else 500
        top = int(((raw_max - 1) // step + 1) * step)
        y_max = float(max(top, step))
        ticks = list(range(0, int(y_max) + 1, step))
    else:
        title = "zsh — github-activity · weekly"
        b.append(runs(x, 114, [("❯ ", VIOLET), ("gh activity ", FG), ("--weekly --12m", DIM)], 21))
        b.append(runs(x, 148, [
            ("✓ ", TEAL),
            (f"{prs} PRs", VIOLET),
            (" · ", MUTE),
            (f"{issues} issues", BLUE),
            (" · ", MUTE),
            (f"{repos} public repos", DIM),
            (" · ", MUTE),
            (f"peak {peak_val}/wk", TEAL),
        ], 18))
        subtitle = "Weekly cadence & rate of change (rolling 12 months)"
        vals = weekly
        raw_max = max(vals) * 1.18 if vals else 100
        step = 25 if raw_max <= 125 else (50 if raw_max <= 300 else 100)
        top = int(((raw_max - 1) // step + 1) * step)
        y_max = float(max(top, step))
        ticks = list(range(0, int(y_max) + 1, step))

    b.append(runs(x, 180, [(subtitle, MUTE)], 15))

    x0, x1 = 124, W - 76
    y0, y1 = 212, 360

    for t in ticks:
        if t > y_max:
            continue
        yy = y1 - (t / y_max) * (y1 - y0)
        b.append(
            f'<line x1="{x0}" y1="{yy:.1f}" x2="{x1}" y2="{yy:.1f}" '
            f'stroke="#fff" stroke-opacity="0.07" stroke-dasharray="4 6"/>'
        )
        b.append(runs(x0 - 12, yy + 4.5, [(f"{t:,}", MUTE)], 14, 400, "end"))

    seen_months = set()
    last_label_x = -999.0
    n = len(vals)
    for i, dt in enumerate(dates):
        key = (dt.year, dt.month)
        if key not in seen_months and i < n - 1:
            seen_months.add(key)
            xx = x0 + (i / max(1, n - 1)) * (x1 - x0)
            if xx - last_label_x >= 46:
                b.append(runs(xx, y1 + 24, [(dt.strftime("%b"), MUTE)], 14, 400, "middle"))
                last_label_x = xx

    pts = [
        (x0 + (i / max(1, n - 1)) * (x1 - x0), y1 - (v / y_max) * (y1 - y0))
        for i, v in enumerate(vals)
    ]

    if mode == "cumulative" and pts:
        line_d = smooth_path(pts)
        area_d = f"{line_d} L {pts[-1][0]:.1f},{y1:.1f} L {pts[0][0]:.1f},{y1:.1f} Z"
        b.append(f'<path d="{area_d}" fill="url(#areaGrad)"/>')
        b.append(f'<path d="{line_d}" fill="none" stroke="url(#lineGrad)" stroke-width="3.5" stroke-linecap="round"/>')
        ex, ey = pts[-1]
        b.append(f'<circle cx="{ex:.1f}" cy="{ey:.1f}" r="6" fill="{TEAL}" stroke="#0d0f14" stroke-width="2.5"/>')
        b.append(runs(ex - 12, max(y0 + 8, ey - 12), [(f"{vals[-1]:,}", TEAL)], 16, 600, "end"))
    elif pts:
        bar_w = max(4.0, (x1 - x0) / n * 0.52)
        for (px, py) in pts:
            bh = max(2.0, y1 - py)
            b.append(
                f'<rect x="{px - bar_w / 2:.1f}" y="{py:.1f}" width="{bar_w:.1f}" '
                f'height="{bh:.1f}" rx="2.5" fill="{BLUE}" fill-opacity="0.22"/>'
            )
        avg = [
            sum(vals[max(0, i - 1):min(n, i + 2)]) / len(vals[max(0, i - 1):min(n, i + 2)])
            for i in range(n)
        ]
        avg_pts = [
            (x0 + (i / max(1, n - 1)) * (x1 - x0), y1 - (v / y_max) * (y1 - y0))
            for i, v in enumerate(avg)
        ]
        line_d = smooth_path(avg_pts)
        area_d = f"{line_d} L {avg_pts[-1][0]:.1f},{y1:.1f} L {avg_pts[0][0]:.1f},{y1:.1f} Z"
        b.append(f'<path d="{area_d}" fill="url(#areaGrad)"/>')
        b.append(f'<path d="{line_d}" fill="none" stroke="url(#lineGrad)" stroke-width="3" stroke-linecap="round"/>')
        peak_i = max(range(n), key=lambda i: vals[i])
        px, py = pts[peak_i]
        b.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="5" fill="{TEAL}" stroke="#0d0f14" stroke-width="2"/>')
        b.append(runs(min(px, x1 - 44), max(y0 + 10, py - 10), [(f"peak {vals[peak_i]}/wk", TEAL)], 16, 600, "middle"))

    b.append(runs(x, 408, [("● ", TEAL), ("auto-updated via GitHub Actions · private repo names never exposed", MUTE)], 13.5))
    return scene(title, "\n".join(b))


def main():
    parser = argparse.ArgumentParser(description="Generate dark-terminal GitHub activity SVGs.")
    parser.add_argument("--input-json", type=Path, help="Read GraphQL JSON response from a local file.")
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path(__file__).resolve().parent.parent / "assets",
        help="Output directory for generated SVGs.",
    )
    args = parser.parse_args()

    if args.input_json:
        raw = json.loads(args.input_json.read_text(encoding="utf-8"))
        viewer = raw["data"]["viewer"] if "data" in raw else raw
    else:
        viewer = fetch_viewer_stats()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    for mode in ("cumulative", "weekly"):
        out_path = args.out_dir / f"github-activity-{mode}.svg"
        out_path.write_text(build_svg(viewer, mode), encoding="utf-8")
        print(f"wrote {out_path}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        sys.exit(1)
