import os
import json
import urllib.request
from datetime import datetime

USERNAME = os.environ.get("GITHUB_USERNAME", "Sayan-Mukherjee99")
TOKEN = os.environ.get("GITHUB_TOKEN", "")

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
          }
        }
      }
    }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false) {
      totalCount
      nodes {
        stargazerCount
        forkCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node {
              name
              color
            }
          }
        }
      }
    }
  }
}
"""

def fetch_github_data():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USERNAME}}).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "Profile-SVG-Generator"
        }
    )
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode("utf-8"))["data"]["user"]

def build_city_svg(data):
    cal = data["contributionsCollection"]["contributionCalendar"]
    weeks = cal["weeks"]
    total_contrib = cal["totalContributions"]
    commits = data["contributionsCollection"]["totalCommitContributions"]
    prs = data["contributionsCollection"]["totalPullRequestContributions"]
    repos = data["repositories"]["nodes"]
    public_repos = data["repositories"]["totalCount"]
    stars = sum(r["stargazerCount"] for r in repos)
    forks = sum(r["forkCount"] for r in repos)

    days = [d for w in weeks for d in w["contributionDays"]]
    active_days = sum(1 for d in days if d["contributionCount"] > 0)
    max_count = max((d["contributionCount"] for d in days), default=1) or 1
    best_day = max(days, key=lambda d: d["contributionCount"], default={"date": "", "contributionCount": 0})

    best_streak = cur_streak = 0
    for d in days:
        if d["contributionCount"] > 0:
            cur_streak += 1
            best_streak = max(best_streak, cur_streak)
        else:
            cur_streak = 0

    lang_sizes = {}
    lang_colors = {}
    for r in repos:
        for edge in r["languages"]["edges"]:
            name = edge["node"]["name"]
            lang_sizes[name] = lang_sizes.get(name, 0) + edge["size"]
            lang_colors[name] = edge["node"]["color"] or "#38bdf8"

    sorted_langs = sorted(lang_sizes.items(), key=lambda x: x[1], reverse=True)
    total_bytes = sum(lang_sizes.values()) or 1
    top_langs = sorted_langs[:5]
    if len(sorted_langs) > 5:
        other_bytes = sum(x[1] for x in sorted_langs[5:])
        top_langs.append(("Other", other_bytes))
        lang_colors["Other"] = "#64748b"

    # Isometric 3D buildings
    buildings = []
    origin_x, origin_y = 210, 215
    dx, dy = 7.4, 4.1
    num_w = max(len(weeks), 1)
    palette = [
        ("#22c55e", "#4ade80", "#16a34a"),
        ("#eab308", "#facc15", "#ca8a04"),
        ("#f97316", "#fb923c", "#ea580c"),
        ("#ec4899", "#f472b6", "#db2777"),
        ("#a855f7", "#c084fc", "#9333ea"),
        ("#3b82f6", "#60a5fa", "#2563eb"),
    ]

    best_pos = (origin_x, origin_y)
    for wi, week in enumerate(weeks):
        c_left, c_top, c_right = palette[min(int(wi / num_w * len(palette)), len(palette) - 1)]
        for di, day in enumerate(week["contributionDays"]):
            cnt = day["contributionCount"]
            h = 4 if cnt == 0 else min(115, 10 + int((cnt / max_count) * 105))
            cx = origin_x + (wi - di) * dx
            cy = origin_y + (wi + di) * dy
            if day["date"] == best_day["date"] and cnt > 0:
                best_pos = (cx, cy - h)

            if cnt == 0:
                buildings.append(
                    f'<polygon points="{cx},{cy-2} {cx+dx},{cy+dy-2} {cx},{cy+2*dy-2} {cx-dx},{cy+dy-2}" '
                    f'fill="#161b33" fill-opacity="0.65"/>'
                )
            else:
                top_p = f"{cx},{cy-h} {cx+dx},{cy+dy-h} {cx},{cy+2*dy-h} {cx-dx},{cy+dy-h}"
                left_p = f"{cx-dx},{cy+dy-h} {cx},{cy+2*dy-h} {cx},{cy+2*dy} {cx-dx},{cy+dy}"
                right_p = f"{cx},{cy+2*dy-h} {cx+dx},{cy+dy-h} {cx+dx},{cy+dy} {cx},{cy+2*dy}"
                buildings.append(
                    f'<polygon points="{left_p}" fill="{c_left}"/>'
                    f'<polygon points="{right_p}" fill="{c_right}"/>'
                    f'<polygon points="{top_p}" fill="{c_top}"/>'
                )

    best_date_fmt = best_day["date"]
    try:
        best_date_fmt = datetime.strptime(best_day["date"], "%Y-%m-%d").strftime("%d %b %Y")
    except Exception:
        pass

    bx, by = best_pos
    callout = f"""
    <circle cx="{bx:.1f}" cy="{by:.1f}" r="4.5" fill="#c4f82a"/>
    <line x1="{bx:.1f}" y1="{by:.1f}" x2="{bx+18:.1f}" y2="{by-22:.1f}" stroke="#c4f82a" stroke-dasharray="2,2"/>
    <rect x="{bx+18:.1f}" y="{by-46:.1f}" width="175" height="36" rx="6" fill="#0b0e1f" stroke="#c4f82a" stroke-width="1"/>
    <text x="{bx+26:.1f}" y="{by-31:.1f}" fill="#c4f82a" font-family="ui-monospace, monospace" font-size="9.5" font-weight="700">best day · {best_date_fmt}</text>
    <text x="{bx+26:.1f}" y="{by-17:.1f}" fill="#ffffff" font-family="-apple-system, sans-serif" font-size="11" font-weight="700">{best_day['contributionCount']} contributions</text>
    """ if best_day["contributionCount"] > 0 else ""

    # Donut & language list
    donut_arcs = []
    lang_rows = []
    cx_d, cy_d, r_d = 685, 392, 34
    circumference = 2 * 3.14159 * r_d
    offset = 0
    for idx, (lname, lsize) in enumerate(top_langs):
        pct = (lsize / total_bytes) * 100
        dash = (lsize / total_bytes) * circumference
        col = lang_colors.get(lname, "#38bdf8")
        donut_arcs.append(
            f'<circle cx="{cx_d}" cy="{cy_d}" r="{r_d}" fill="none" stroke="{col}" stroke-width="10" '
            f'stroke-dasharray="{dash:.2f} {circumference:.2f}" stroke-dashoffset="{-offset:.2f}" '
            f'transform="rotate(-90 {cx_d} {cy_d})"/>'
        )
        offset += dash
        ry = 348 + idx * 18
        lang_rows.append(
            f'<circle cx="742" cy="{ry-4}" r="3.5" fill="{col}"/>'
            f'<text x="752" y="{ry}" fill="#e2e8f0" font-family="-apple-system, sans-serif" font-size="11">{lname}</text>'
            f'<text x="862" y="{ry}" text-anchor="end" fill="#94a3b8" font-family="ui-monospace, monospace" font-size="10.5">{pct:.1f}%</text>'
        )

    stats = [
        ("commits", str(commits), "12 months", "#c4f82a"),
        ("pull requests", str(prs), "12 months", "#c4f82a"),
        ("stars earned", str(stars), "all repos", "#ffffff"),
        ("forks", str(forks), "all repos", "#ffffff"),
        ("public repos", str(public_repos), "owned", "#ffffff"),
        ("best streak", str(best_streak), "days in a row", "#ffffff"),
    ]
    stat_cards = []
    for i, (label, val, sub, vcol) in enumerate(stats):
        col_i, row_i = i % 2, i // 2
        sx, sy = 640 + col_i * 116, 62 + row_i * 76
        stat_cards.append(
            f'<rect x="{sx}" y="{sy}" width="108" height="68" rx="10" fill="#131833" fill-opacity="0.85" stroke="#262f54"/>'
            f'<text x="{sx+12}" y="{sy+19}" fill="#94a3b8" font-family="-apple-system, sans-serif" font-size="10.5">{label}</text>'
            f'<text x="{sx+12}" y="{sy+43}" fill="{vcol}" font-family="-apple-system, sans-serif" font-size="20" font-weight="800">{val}</text>'
            f'<text x="{sx+12}" y="{sy+58}" fill="#64748b" font-family="ui-monospace, monospace" font-size="9.5">{sub}</text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 470" width="100%" fill="none">
  <defs>
    <pattern id="dotCity" width="26" height="26" patternUnits="userSpaceOnUse">
      <circle cx="2" cy="2" r="1" fill="#ffffff" fill-opacity="0.07"/>
    </pattern>
    <radialGradient id="glowCity" cx="75%" cy="25%" r="55%">
      <stop offset="0%" stop-color="#312e81" stop-opacity="0.55"/>
      <stop offset="100%" stop-color="#0b0e1f" stop-opacity="0"/>
    </radialGradient>
  </defs>
  <rect width="900" height="470" rx="14" fill="#0b0e1f"/>
  <rect width="900" height="470" rx="14" fill="url(#glowCity)"/>
  <rect width="900" height="470" rx="14" fill="url(#dotCity)"/>

  <text x="34" y="38" fill="#c4f82a" font-family="ui-monospace, monospace" font-size="13.5" font-weight="700">~/year-in-code</text>
  <text x="34" y="80" fill="#ffffff" font-family="-apple-system, sans-serif" font-size="38" font-weight="800">{total_contrib:,}</text>
  <text x="34" y="102" fill="#94a3b8" font-family="-apple-system, sans-serif" font-size="13.5">contributions in the last 12 months · {active_days} active days</text>

  {''.join(buildings)}
  {callout}
  {''.join(stat_cards)}

  <text x="640" y="324" fill="#ffffff" font-family="-apple-system, sans-serif" font-size="13" font-weight="700">Top languages</text>
  <text x="862" y="324" text-anchor="end" fill="#64748b" font-family="ui-monospace, monospace" font-size="10">by code size</text>
  {''.join(donut_arcs)}
  <text x="{cx_d}" y="{cy_d-2}" text-anchor="middle" fill="#ffffff" font-family="-apple-system, sans-serif" font-size="13" font-weight="800">{len(sorted_langs)}</text>
  <text x="{cx_d}" y="{cy_d+10}" text-anchor="middle" fill="#94a3b8" font-family="-apple-system, sans-serif" font-size="8.5">languages</text>
  {''.join(lang_rows)}
</svg>"""

def build_fish_svg(data):
    cal = data["contributionsCollection"]["contributionCalendar"]
    weeks = cal["weeks"]
    total_contrib = cal["totalContributions"]
    days = [d for w in weeks for d in w["contributionDays"]]
    active_days = sum(1 for d in days if d["contributionCount"] > 0)
    empty_days = sum(1 for d in days if d["contributionCount"] == 0)
    max_c = max((d["contributionCount"] for d in days), default=1) or 1

    cells = []
    empty_coords = []
    start_x, start_y, step = 34, 72, 15.8
    for wi, week in enumerate(weeks):
        for di, day in enumerate(week["contributionDays"]):
            x = start_x + wi * step
            y = start_y + di * step
            cnt = day["contributionCount"]
            if cnt == 0:
                empty_coords.append((x + 6, y + 6))
                cells.append(f'<circle cx="{x+6:.1f}" cy="{y+6:.1f}" r="2.1" fill="#7dd3fc" fill-opacity="0.85"/>')
            else:
                ratio = cnt / max_c
                if ratio < 0.25:
                    fill = "#2d4a1e"
                elif ratio < 0.5:
                    fill = "#4d7c0f"
                elif ratio < 0.75:
                    fill = "#84cc16"
                else:
                    fill = "#d9f99d"
                cells.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="12" height="12" rx="2.5" fill="{fill}"/>')

    # Animate fish swimming across empty cells
    waypoints = empty_coords[::max(1, len(empty_coords)//18)][:18] or [(450, 125)]
    values = ";".join(f"{px:.1f},{py:.1f}" for px, py in waypoints)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 230" width="100%" fill="none">
  <defs>
    <linearGradient id="waterRays" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#1e1b4b" stop-opacity="0.45"/>
      <stop offset="50%" stop-color="#0b0e1f" stop-opacity="0"/>
      <stop offset="100%" stop-color="#0e7490" stop-opacity="0.25"/>
    </linearGradient>
  </defs>
  <rect width="900" height="230" rx="14" fill="#0b0e1f"/>
  <rect width="900" height="230" rx="14" fill="url(#waterRays)"/>
  <polygon points="180,0 245,0 310,230 220,230" fill="#ffffff" fill-opacity="0.025"/>
  <polygon points="440,0 510,0 560,230 475,230" fill="#ffffff" fill-opacity="0.025"/>
  <polygon points="690,0 745,0 800,230 725,230" fill="#ffffff" fill-opacity="0.025"/>

  <text x="34" y="38" fill="#c4f82a" font-family="ui-monospace, monospace" font-size="14" font-weight="700">~/fish-tank</text>
  <text x="866" y="38" text-anchor="end" fill="#94a3b8" font-family="ui-monospace, monospace" font-size="12">the fish only eats empty days. the commits stay.</text>

  {''.join(cells)}

  <g>
    <animateTransform attributeName="transform" type="translate" values="{values}" dur="18s" repeatCount="indefinite"/>
    <polygon points="-14,0 -24,-8 -21,0 -24,8" fill="#fb923c"/>
    <ellipse cx="0" cy="0" rx="14" ry="8.5" fill="#f97316"/>
    <path d="M-4,-8 Q2,-14 7,-7" fill="#fb923c"/>
    <circle cx="8" cy="-2" r="2.2" fill="#ffffff"/>
    <circle cx="8.7" cy="-2" r="1.1" fill="#0b0e1f"/>
  </g>

  <text x="34" y="208" fill="#94a3b8" font-family="ui-monospace, monospace" font-size="12">{active_days} active days · {total_contrib:,} contributions · {empty_days} empty days of fish food</text>
  <text x="866" y="208" text-anchor="end" fill="#64748b" font-family="ui-monospace, monospace" font-size="12">refilled daily</text>
</svg>"""

if __name__ == "__main__":
    os.makedirs("profile", exist_ok=True)
    user_data = fetch_github_data()
    with open("profile/city-3d.svg", "w", encoding="utf-8") as f:
        f.write(build_city_svg(user_data))
    with open("profile/fish.svg", "w", encoding="utf-8") as f:
        f.write(build_fish_svg(user_data))
