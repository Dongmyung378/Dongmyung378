"""Render public coding statistics as self-contained, accessible SVG cards."""
from html import escape

TIER_GROUPS = ("Bronze", "Silver", "Gold", "Platinum", "Diamond", "Ruby")
TIER_COLORS = {
    "Bronze": "#E5A97C",
    "Silver": "#C4D4E4",
    "Gold": "#FFE599",
    "Platinum": "#7CECC4",
    "Diamond": "#7AD7FF",
    "Ruby": "#FF7EA0",
}
TIER_INITIAL = {
    "Bronze": "B",
    "Silver": "S",
    "Gold": "G",
    "Platinum": "P",
    "Diamond": "D",
    "Ruby": "R",
}
PRIMARY = "#EEF4FC"
MUTED = "#B6C5D6"


def normalize_tier_counts(tier_counts):
    """Return counts for all six solved.ac tier groups, supporting legacy Platinum+ snapshots."""
    normalized = {group: tier_counts.get(group, 0) for group in TIER_GROUPS}
    if "Platinum" not in tier_counts and "Platinum+" in tier_counts:
        normalized["Platinum"] = tier_counts["Platinum+"]
    return normalized


def text(x, y, value, size=14, color="#E6EEF8", weight=400, anchor="start"):
    return (f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" '
            f'font-weight="{weight}" text-anchor="{anchor}">{escape(str(value))}</text>')


def atcoder_color(rating):
    """Map AtCoder algorithm rating to a dark-card-adapted official rank color."""
    if rating is None:
        return "#9AA8B8"
    if rating < 400:
        return "#B0BEC5"
    if rating < 800:
        return "#D49160"
    if rating < 1200:
        return "#7CE09B"
    if rating < 1600:
        return "#6CDCE8"
    if rating < 2000:
        return "#8AB8FF"
    if rating < 2400:
        return "#FFE580"
    if rating < 2800:
        return "#FFB067"
    return "#FF7E8A"


def tier_color(tier):
    """Map solved.ac integer tier (0..31) to a dark-card-adapted tier color."""
    if tier == 0:
        return "#9AA8B8"
    if tier <= 5:
        return "#E5A97C"
    if tier <= 10:
        return "#C4D4E4"
    if tier <= 15:
        return "#FFE599"
    if tier <= 20:
        return "#7CECC4"
    if tier <= 25:
        return "#7AD7FF"
    if tier <= 30:
        return "#FF7EA0"
    return "#C9A3FF"


def class_badge(user_class, decoration=""):
    if not user_class:
        return "None"
    return f"CLASS {user_class}{decoration}"


def panel(x, y, width, record, platform, compact=False, mobile=False):
    height = 304
    left, right = x + 20, x + width - 20
    center = x + width / 2
    heading, body, small = (18, 14, 13) if compact else (27, 21, 18) if mobile else (23, 19, 16)
    accent = atcoder_color(record["rating"]) if platform == "AtCoder" else tier_color(record["tier"])
    lines = [f'<rect x="{x+.5}" y="{y+.5}" width="{width-1}" height="{height-1}" rx="14" fill="#101B2B" stroke="#34465E"/>']
    lines += [text(left, y+36, platform, heading, accent, 600), text(right, y+36, record["username"], small, MUTED, anchor="end")]
    if platform == "AtCoder":
        value = "Unrated" if record["rating"] is None else f'{record["rating"]:,}'
        hero_size = 38 if compact else 52 if mobile else 48
        lines.append(text(left, y+95, value, hero_size, accent, weight=600))
        sub = "Provisional" if record["provisional"] else "Algorithm"
        lines.append(text(left, y+121, sub, small, MUTED))
        lines += [text(left, y+154, "Rank", small, MUTED), text(center+6, y+154, "Contests", small, MUTED)]
        rank = "Unranked" if record["rank"] is None else f'#{record["rank"]:,}'
        lines += [text(left, y+183, rank, body+5, PRIMARY, weight=600), text(center+6, y+183, record["rated_contests"], body+5, PRIMARY, weight=600)]
        history = record["history"][-12:]
        if history:
            peak = record["highest_rating"]
            lines.append(text(left, y+211, f"Peak {peak:,}", small, MUTED))
            lo = min(0, min(item["rating"] for item in history))
            hi = max(1, max(item["rating"] for item in history))
            points = []
            for i, item in enumerate(history):
                px = left + (right-left) * i / max(len(history)-1, 1)
                py = y+244 - 26*(item["rating"]-lo)/(hi-lo)
                points.append((round(px, 2), round(py, 2)))
            path = " ".join(f"{px},{py}" for px, py in points)
            lines.append(f'<path d="M {left} {y+244} H {right}" stroke="#34465E"/>')
            lines.append(f'<polyline points="{path}" fill="none" stroke="{accent}" stroke-width="2.5" stroke-linejoin="round"/>')
            for (px, py), item in zip(points, history):
                lines.append(f'<circle cx="{px}" cy="{py}" r="3.2" fill="{atcoder_color(item["rating"])}"/>')
            lines += [text(left, y+268, history[0]["date"][5:], small-1, "#B6C5D6"), text(right, y+268, history[-1]["date"][5:], small-1, "#B6C5D6", anchor="end")]
        else:
            lines.append(text(left, y+228, "No rated contests", body, "#B6C5D6"))
    else:
        hero_size = 34 if compact else 48 if mobile else 44
        lines += [
            text(left, y+95, record["tier_name"], hero_size, accent, weight=600),
            text(left, y+121, f'Rating {record["rating"]:,}', small, MUTED),
        ]
        streak_val = f'{record["current_streak"]:,}d'
        lines += [
            text(left, y+154, "Solved", small, MUTED),
            text(center+6, y+154, "Streak", small, MUTED),
            text(left, y+183, f'{record["solved"]:,}', body+5, PRIMARY, weight=600),
            text(center+6, y+183, streak_val, body+5, PRIMARY, weight=600),
        ]
        bar_width = right - left
        bar_y, bar_height = y + 200, 10
        lines.append(f'<defs><clipPath id="solvedac-bar"><rect x="{left}" y="{bar_y}" width="{bar_width}" height="{bar_height}" rx="5"/></clipPath></defs>')
        lines.append(f'<rect x="{left}" y="{bar_y}" width="{bar_width}" height="{bar_height}" rx="5" fill="#293A50"/>')
        tier_counts = normalize_tier_counts(record["tier_counts"])
        total_bar = sum(tier_counts[g] for g in TIER_GROUPS)
        px = left
        for group in TIER_GROUPS:
            value = tier_counts[group]
            segment = bar_width * value / max(total_bar, 1)
            if segment:
                lines.append(f'<rect x="{px}" y="{bar_y}" width="{segment}" height="{bar_height}" fill="{TIER_COLORS[group]}" clip-path="url(#solvedac-bar)"/>')
            px += segment
        pill_gap = 4 if compact else (8 if bar_width >= 480 else 6)
        pill_w = (bar_width - pill_gap * (len(TIER_GROUPS) - 1)) / len(TIER_GROUPS)
        pill_h = 20 if compact else 24
        pill_y = y + 221
        pill_rx = 5 if compact else 7
        pill_font = 10 if compact else (14 if bar_width >= 480 else 13)
        pill_text_y = pill_y + pill_h / 2 + pill_font * 0.35
        for i, group in enumerate(TIER_GROUPS):
            count = tier_counts[group]
            color = TIER_COLORS[group]
            bx = left + i * (pill_w + pill_gap)
            cx = bx + pill_w / 2
            initial = TIER_INITIAL[group]
            if count > 0:
                lines.append(
                    f'<rect x="{bx:.2f}" y="{pill_y}" width="{pill_w:.2f}" height="{pill_h}" rx="{pill_rx}" '
                    f'fill="{color}" fill-opacity="0.12" stroke="{color}" stroke-opacity="0.32"/>'
                )
                lines.append(
                    f'<text x="{cx:.2f}" y="{pill_text_y:.2f}" font-size="{pill_font}" text-anchor="middle">'
                    f'<tspan fill="{color}" font-weight="700">{initial}</tspan>'
                    f'<tspan fill="{PRIMARY}" font-weight="500"> {count}</tspan></text>'
                )
            else:
                lines.append(
                    f'<rect x="{bx:.2f}" y="{pill_y}" width="{pill_w:.2f}" height="{pill_h}" rx="{pill_rx}" '
                    f'fill="#162335" stroke="#26364C"/>'
                )
                lines.append(
                    f'<text x="{cx:.2f}" y="{pill_text_y:.2f}" font-size="{pill_font}" text-anchor="middle" opacity="0.45">'
                    f'<tspan fill="{color}" font-weight="700">{initial}</tspan>'
                    f'<tspan fill="{MUTED}" font-weight="400"> {count}</tspan></text>'
                )
        if record["class"] > 0:
            cls = class_badge(record["class"], record.get("class_decoration", ""))
            footer_info = f'{cls} · Max {record["max_streak"]:,}d'
        else:
            footer_info = f'BOJ · Max {record["max_streak"]:,}d'
        lines.append(text(left, y+268, footer_info, small-1, MUTED))
    refreshed = record["updated_at"][:10]
    lines.append(text(left, y+292, f'{refreshed} UTC', small-2, "#A6B9D0"))
    return lines


def render_cards(records):
    """Keep wide, tablet and mobile SVG content synchronized from one snapshot."""
    output = {}
    for name, width, height, panel_width, coords, compact in [
        ("wide", 760, 304, 370, [(0, 0), (390, 0)], False),
        ("tablet", 500, 304, 240, [(0, 0), (260, 0)], True),
        ("mobile", 360, 628, 360, [(0, 0), (0, 320)], False),
    ]:
        content = []
        for (x, y), key, label in zip(coords, ("atcoder", "solvedac"), ("AtCoder", "solved.ac")):
            content.extend(panel(x, y, panel_width, records[key], label, compact, name == "mobile"))
        description = alt_text(records)
        output[f"coding-{name}.svg"] = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc" font-family="Arial, Helvetica, sans-serif">\n'
            '<title id="title">Coding practice</title>\n'
            f'<desc id="desc">{escape(description)}</desc>\n'+"\n".join(content)+'\n</svg>\n')
    for key, label in (("atcoder", "AtCoder"), ("solvedac", "solved.ac")):
        content = panel(8, 0, 354, records[key], label, mobile=True)
        output[f"{key}.svg"] = ('<svg xmlns="http://www.w3.org/2000/svg" width="354" height="316" viewBox="8 0 354 316" role="img" aria-labelledby="title desc" font-family="Arial, Helvetica, sans-serif">\n'
            f'<title id="title">{label} coding practice</title>\n'
            f'<desc id="desc">{escape(alt_text(records, key))}</desc>\n'+"\n".join(content)+'\n</svg>\n')
        content = panel(0, 0, 600, records[key], label, mobile=True)
        output[f"{key}-tablet.svg"] = ('<svg xmlns="http://www.w3.org/2000/svg" width="600" height="316" viewBox="0 0 600 316" role="img" aria-labelledby="title desc" font-family="Arial, Helvetica, sans-serif">\n'
            f'<title id="title">{label} coding practice</title>\n'
            f'<desc id="desc">{escape(alt_text(records, key))}</desc>\n'+"\n".join(content)+'\n</svg>\n')
    return output


def alt_text(records, platform=None):
    a, s = records["atcoder"], records["solvedac"]
    rating = "unrated" if a["rating"] is None else str(a["rating"])
    status = " provisional" if a["provisional"] else ""
    rank = "unranked" if a["rank"] is None else f'#{a["rank"]:,}'
    tc = normalize_tier_counts(s["tier_counts"])
    tier_parts = [f'{k} {tc[k]}' for k in TIER_GROUPS]
    cls_part = f', {class_badge(s["class"], s.get("class_decoration", ""))}' if s["class"] > 0 else ""
    descriptions = {
        "atcoder": f'AtCoder {a["username"]}: algorithm rating {rating}{status}, algorithm rank {rank}, {a["rated_contests"]} rated contests; updated {a["updated_at"][:10]} UTC.',
        "solvedac": (
            f'solved.ac {s["username"]}: {s["tier_name"]}, AC Rating {s["rating"]:,}, '
            f'{s["solved"]:,} problems solved ({", ".join(tier_parts)}){cls_part}, '
            f'streak {s["current_streak"]}d (max {s["max_streak"]}d); updated {s["updated_at"][:10]} UTC.'
        ),
    }
    return descriptions[platform] if platform else " ".join(descriptions.values())


def readme_block(records):
    atcoder_ver = records["atcoder"]["updated_at"].replace("-", "").replace(":", "")+"-clean2"
    solvedac_ver = records["solvedac"]["updated_at"].replace("-", "").replace(":", "")+"-clean2"
    solvedac_url = records["solvedac"]["profile_url"]
    return '''<!-- coding-stats:start -->
<h2>Coding Practice</h2>

<p>
<a href="https://atcoder.jp/users/ParkDM"><picture><source media="(max-width: 480px)" srcset="https://raw.githubusercontent.com/Dongmyung378/Dongmyung378/main/assets/stats/atcoder.svg?v='''+atcoder_ver+'''" width="100%" /><source media="(max-width: 1000px)" srcset="https://raw.githubusercontent.com/Dongmyung378/Dongmyung378/main/assets/stats/atcoder-tablet.svg?v='''+atcoder_ver+'''" width="100%" /><img src="https://raw.githubusercontent.com/Dongmyung378/Dongmyung378/main/assets/stats/atcoder.svg?v='''+atcoder_ver+'''" width="49%" alt="'''+escape(alt_text(records, "atcoder"), quote=True)+'''" /></picture></a>
<a href="'''+escape(solvedac_url, quote=True)+'''"><picture><source media="(max-width: 480px)" srcset="https://raw.githubusercontent.com/Dongmyung378/Dongmyung378/main/assets/stats/solvedac.svg?v='''+solvedac_ver+'''" width="100%" /><source media="(max-width: 1000px)" srcset="https://raw.githubusercontent.com/Dongmyung378/Dongmyung378/main/assets/stats/solvedac-tablet.svg?v='''+solvedac_ver+'''" width="100%" /><img src="https://raw.githubusercontent.com/Dongmyung378/Dongmyung378/main/assets/stats/solvedac.svg?v='''+solvedac_ver+'''" width="49%" alt="'''+escape(alt_text(records, "solvedac"), quote=True)+'''" /></picture></a>
</p>

<p><sub>Daily 13:00 KST</sub></p>
<!-- coding-stats:end -->'''
