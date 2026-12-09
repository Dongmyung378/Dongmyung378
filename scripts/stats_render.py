"""Render public coding statistics as self-contained, accessible SVG cards."""
from html import escape

TIER_COLORS = {
    "Bronze": "#E5A97C",
    "Silver": "#C4D4E4",
    "Gold": "#FFE599",
    "Platinum+": "#9CE5B8",
}
TIER_SHORT = {
    "Bronze": "Brz",
    "Silver": "Slv",
    "Gold": "Gld",
    "Platinum+": "Plt+",
}
PRIMARY = "#EEF4FC"
MUTED = "#B6C5D6"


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
    height = 294
    left, right = x + 20, x + width - 20
    center = x + width / 2
    heading, body, small = (17, 13, 13) if compact else (24, 18, 16) if mobile else (20, 16, 14)
    accent = atcoder_color(record["rating"]) if platform == "AtCoder" else tier_color(record["tier"])
    lines = [f'<rect x="{x+.5}" y="{y+.5}" width="{width-1}" height="{height-1}" rx="14" fill="#101B2B" stroke="#34465E"/>']
    lines += [text(left, y+32, platform, heading, accent, 600), text(right, y+32, record["username"], small, MUTED, anchor="end")]
    if platform == "AtCoder":
        value = "Unrated" if record["rating"] is None else f'{record["rating"]:,}'
        lines.append(text(left, y+88, value, 36 if compact else 44, accent, weight=600))
        suffix = " (provisional)" if record["provisional"] else ""
        lines.append(text(left, y+112, "Algorithm rating"+suffix, small, MUTED))
        lines += [text(left, y+146, "Algorithm rank", small, MUTED), text(center+6, y+146, "Rated contests", small, MUTED)]
        rank = "Unranked" if record["rank"] is None else f'#{record["rank"]:,}'
        lines += [text(left, y+171, rank, body+4, PRIMARY, weight=600), text(center+6, y+171, record["rated_contests"], body+4, PRIMARY, weight=600)]
        history = record["history"][-12:]
        if history:
            peak = record["highest_rating"]
            lines.append(text(left, y+200, f"Rating history / Peak {peak:,}", small, MUTED))
            lo = min(0, min(item["rating"] for item in history))
            hi = max(1, max(item["rating"] for item in history))
            points = []
            for i, item in enumerate(history):
                px = left + (right-left) * i / max(len(history)-1, 1)
                py = y+234 - 28*(item["rating"]-lo)/(hi-lo)
                points.append((round(px, 2), round(py, 2)))
            path = " ".join(f"{px},{py}" for px, py in points)
            lines.append(f'<path d="M {left} {y+234} H {right}" stroke="#34465E"/>')
            lines.append(f'<polyline points="{path}" fill="none" stroke="{accent}" stroke-width="2.5" stroke-linejoin="round"/>')
            for (px, py), item in zip(points, history):
                lines.append(f'<circle cx="{px}" cy="{py}" r="3" fill="{atcoder_color(item["rating"])}"/>')
            lines += [text(left, y+256, history[0]["date"][5:], small, "#B6C5D6"), text(right, y+256, history[-1]["date"][5:], small, "#B6C5D6", anchor="end")]
        else:
            lines.append(text(left, y+219, "No rated contests yet", body, "#B6C5D6"))
    else:
        hero_size = 32 if compact else 42
        lines += [
            text(left, y+88, record["tier_name"], hero_size, accent, weight=600),
            text(left, y+112, f'AC Rating {record["rating"]:,}', small, MUTED),
        ]
        streak_val = f'{record["current_streak"]:,}d' if compact else f'{record["current_streak"]:,} days'
        lines += [
            text(left, y+146, "Problems solved", small, MUTED),
            text(center+6, y+146, "Current streak", small, MUTED),
            text(left, y+171, f'{record["solved"]:,}', body+4, PRIMARY, weight=600),
            text(center+6, y+171, streak_val, body+4, PRIMARY, weight=600),
        ]
        bar_width = right - left
        lines.append(f'<rect x="{left}" y="{y+197}" width="{bar_width}" height="10" rx="5" fill="#293A50"/>')
        tier_counts = record["tier_counts"]
        has_plat = tier_counts.get("Platinum+", 0) > 0
        display_groups = ("Bronze", "Silver", "Gold", "Platinum+") if has_plat else ("Bronze", "Silver", "Gold")
        total_bar = sum(tier_counts.get(g, 0) for g in display_groups)
        px = left
        for group in display_groups:
            value = tier_counts.get(group, 0)
            segment = bar_width * value / max(total_bar, 1)
            if segment:
                lines.append(f'<rect x="{px}" y="{y+197}" width="{segment}" height="10" fill="{TIER_COLORS[group]}"/>')
            px += segment
        if len(display_groups) == 3:
            for i, group in enumerate(display_groups):
                px = left + bar_width * i / 2
                anchor = ("start", "middle", "end")[i]
                lines.append(text(px, y+233, f'{group} {tier_counts.get(group, 0)}', small, TIER_COLORS[group], anchor=anchor))
        else:
            anchors = ("start", "middle", "middle", "end")
            fracs = (0.0, 0.36, 0.67, 1.0)
            for group, frac, anchor in zip(display_groups, fracs, anchors):
                label = TIER_SHORT[group] if compact else group
                lines.append(text(left + bar_width * frac, y+233, f'{label} {tier_counts.get(group, 0)}', small, TIER_COLORS[group], anchor=anchor))
        if record["class"] > 0:
            cls = class_badge(record["class"], record.get("class_decoration", ""))
            footer_info = f'{cls} · Max streak {record["max_streak"]:,}d'
        else:
            footer_info = f'Baekjoon OJ · Max streak {record["max_streak"]:,}d'
        lines.append(text(left, y+256, footer_info, small, MUTED))
    refreshed = record["updated_at"][:16].replace("T", " ")
    lines.append(text(left, y+280, f'{refreshed} UTC', small, "#A6B9D0"))
    return lines


def render_cards(records):
    """Keep wide, tablet and mobile SVG content synchronized from one snapshot."""
    output = {}
    for name, width, height, panel_width, coords, compact in [
        ("wide", 760, 294, 370, [(0, 0), (390, 0)], False),
        ("tablet", 500, 294, 240, [(0, 0), (260, 0)], True),
        ("mobile", 360, 608, 360, [(0, 0), (0, 310)], False),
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
        output[f"{key}.svg"] = ('<svg xmlns="http://www.w3.org/2000/svg" width="354" height="306" viewBox="8 0 354 306" role="img" aria-labelledby="title desc" font-family="Arial, Helvetica, sans-serif">\n'
            f'<title id="title">{label} coding practice</title>\n'
            f'<desc id="desc">{escape(alt_text(records, key))}</desc>\n'+"\n".join(content)+'\n</svg>\n')
        content = panel(0, 0, 600, records[key], label, mobile=True)
        output[f"{key}-tablet.svg"] = ('<svg xmlns="http://www.w3.org/2000/svg" width="600" height="306" viewBox="0 0 600 306" role="img" aria-labelledby="title desc" font-family="Arial, Helvetica, sans-serif">\n'
            f'<title id="title">{label} coding practice</title>\n'
            f'<desc id="desc">{escape(alt_text(records, key))}</desc>\n'+"\n".join(content)+'\n</svg>\n')
    return output


def alt_text(records, platform=None):
    a, s = records["atcoder"], records["solvedac"]
    rating = "unrated" if a["rating"] is None else str(a["rating"])
    status = " provisional" if a["provisional"] else ""
    rank = "unranked" if a["rank"] is None else f'#{a["rank"]:,}'
    tc = s["tier_counts"]
    tier_parts = [f'{k} {tc[k]}' for k in ("Bronze", "Silver", "Gold", "Platinum+") if k in tc and (k != "Platinum+" or tc[k] > 0)]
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
    atcoder_ver = records["atcoder"]["updated_at"].replace("-", "").replace(":", "")+"-pastel2"
    solvedac_ver = records["solvedac"]["updated_at"].replace("-", "").replace(":", "")+"-pastel2"
    solvedac_url = records["solvedac"]["profile_url"]
    return '''<!-- coding-stats:start -->
<h2>Coding Practice</h2>

<p>
<a href="https://atcoder.jp/users/ParkDM"><picture><source media="(max-width: 480px)" srcset="https://raw.githubusercontent.com/Dongmyung378/Dongmyung378/main/assets/stats/atcoder.svg?v='''+atcoder_ver+'''" width="100%" /><source media="(max-width: 1000px)" srcset="https://raw.githubusercontent.com/Dongmyung378/Dongmyung378/main/assets/stats/atcoder-tablet.svg?v='''+atcoder_ver+'''" width="100%" /><img src="https://raw.githubusercontent.com/Dongmyung378/Dongmyung378/main/assets/stats/atcoder.svg?v='''+atcoder_ver+'''" width="49%" alt="'''+escape(alt_text(records, "atcoder"), quote=True)+'''" /></picture></a>
<a href="'''+escape(solvedac_url, quote=True)+'''"><picture><source media="(max-width: 480px)" srcset="https://raw.githubusercontent.com/Dongmyung378/Dongmyung378/main/assets/stats/solvedac.svg?v='''+solvedac_ver+'''" width="100%" /><source media="(max-width: 1000px)" srcset="https://raw.githubusercontent.com/Dongmyung378/Dongmyung378/main/assets/stats/solvedac-tablet.svg?v='''+solvedac_ver+'''" width="100%" /><img src="https://raw.githubusercontent.com/Dongmyung378/Dongmyung378/main/assets/stats/solvedac.svg?v='''+solvedac_ver+'''" width="49%" alt="'''+escape(alt_text(records, "solvedac"), quote=True)+'''" /></picture></a>
</p>

<p><sub>Open a card for the official profile / Twice daily at 03:23 &amp; 15:17 UTC / Last successful refresh shown.</sub></p>
<!-- coding-stats:end -->'''
