"""Render GitHub activity cards in the profile's existing visual style."""
from html import escape
from stats_render import text

BG = "#101B2B"
LINE = "#34465E"
MUTED = "#B6C5D6"
PRIMARY = "#EEF4FC"
ACTIVITY = "#9EC5FF"
ACTIVE_DAYS = "#9EC5FF"
STREAK = "#FF9EA8"
LANGUAGES = "#FFE599"


def svg(width, height, title, description, content, vertical_gap=0):
    canvas_height = height + 2*vertical_gap
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{canvas_height}" viewBox="0 {-vertical_gap} {width} {canvas_height}" '
            'role="img" aria-labelledby="title desc" font-family="Arial, Helvetica, sans-serif">\n'
            f'<title id="title">{escape(title)}</title><desc id="desc">{escape(description)}</desc>\n'
            f'<rect x=".5" y=".5" width="{width-1}" height="{height-1}" rx="14" fill="{BG}" stroke="{LINE}"/>\n'
            + "\n".join(content) + "\n</svg>\n")


def overview(record, mobile=False):
    width, height = (354, 420) if mobile else (760, 270)
    center_x, center_y, radius = (177, 118, 56) if mobile else (606, 142, 74)
    # Circle shows an actual proportion of active days, not an invented rank.
    circumference = 2*3.141592653589793*radius
    fraction = min(record["active_days"]/365, 1)
    lines = [text(22, 34, "Activity", 23, ACTIVITY, 600),
             text(width-22, 34, "365d", 14, MUTED, anchor="end")]
    lines += [
        f'<circle cx="{center_x}" cy="{center_y}" r="{radius}" fill="none" stroke="{LINE}" stroke-width="8"/>',
        f'<circle cx="{center_x}" cy="{center_y}" r="{radius}" fill="none" stroke="{ACTIVE_DAYS}" stroke-width="8" '
        f'stroke-dasharray="{circumference*fraction:.2f} {circumference:.2f}" stroke-linecap="round" transform="rotate(-90 {center_x} {center_y})"/>',
        text(center_x, center_y+8, f'{record["active_days"]:,}', 42, ACTIVE_DAYS, weight=600, anchor="middle"),
        text(center_x, center_y+30, "days", 14, MUTED, anchor="middle"),
    ]
    entries = [
        ("Stars", record["stars"]),
        ("Commits", record["commits"]),
        ("PRs", record["pull_requests"]),
        ("Issues", record["issues"]),
        ("Repos", record["repositories_committed_to"]),
    ]
    top = 224 if mobile else 84
    right = 332 if mobile else 413
    for i, (label, value) in enumerate(entries):
        y = top+i*33
        lines += [text(22, y, label, 17 if mobile else 18, MUTED),
                  text(right, y, f"{value:,}", 21, PRIMARY, 600, "end")]
    lines.append(text(22, height-16, f'{record["updated_at"][:10]} UTC', 13, "#A6B9D0"))
    return svg(width, height, "GitHub activity", description(record), lines)


def overview_card(record):
    """Match the other cards for the three-column desktop layout."""
    width, height = 354, 294
    center_x, center_y, radius = 177, 94, 38
    circumference = 2*3.141592653589793*radius
    fraction = min(record["active_days"]/365, 1)
    lines = [text(22,34,"Activity",22,ACTIVITY,600),
             text(width-22,34,"365d",13,MUTED,anchor="end"),
             f'<circle cx="{center_x}" cy="{center_y}" r="{radius}" fill="none" stroke="{LINE}" stroke-width="6"/>',
             f'<circle cx="{center_x}" cy="{center_y}" r="{radius}" fill="none" stroke="{ACTIVE_DAYS}" stroke-width="6" '
             f'stroke-dasharray="{circumference*fraction:.2f} {circumference:.2f}" stroke-linecap="round" transform="rotate(-90 {center_x} {center_y})"/>',
             text(center_x,99,f'{record["active_days"]:,}',30,ACTIVE_DAYS,600,"middle"),
             text(center_x,117,"days",12,MUTED,anchor="middle")]
    entries = [("Stars",record["stars"]),
               ("Commits",record["commits"]),
               ("PRs",record["pull_requests"]),
               ("Issues",record["issues"]),
               ("Repos",record["repositories_committed_to"])]
    for i,(label,value) in enumerate(entries):
        y=160+i*24
        lines += [text(22,y,label,15,MUTED),
                  text(width-22,y,f'{value:,}',18,PRIMARY,600,"end")]
    lines.append(text(22,282,record["updated_at"][:10]+" UTC",13,"#A6B9D0"))
    return svg(width,height,"GitHub activity",description(record),lines,vertical_gap=6)


def streak_card(record, width=354):
    height=294
    s=record["streaks"]
    center=width/2
    lines=[text(22,34,"Streak",22,STREAK,600),
           text(width-22,34,"UTC",13,MUTED,anchor="end")]
    for x, value, label, value_color in [
        (width*.27,s["current"],"Current",STREAK),
        (width*.75,s["longest"],"Longest",PRIMARY),
    ]:
        lines += [text(x,122,value,48,value_color,weight=600,anchor="middle"),text(x,150,label,15,MUTED,anchor="middle")]
    lines.append(f'<path d="M {center} 78 V 160" stroke="{LINE}"/>')
    lines += [text(22,206,"Total",16,MUTED),
              text(width-22,206,f'{record["total_contributions"]:,}',24,PRIMARY,600,"end")]
    best = f'{s["longest_start"]} ~ {s["longest_end"][5:]}' if s["longest"] else "—"
    lines += [text(22,242,"Best",14,MUTED),
              text(width-22,242,best,14,MUTED,anchor="end"),
              text(22,282,"Since "+record["created_at"],13,"#A6B9D0")]
    return svg(width,height,"GitHub contribution streak",description(record),lines,vertical_gap=6)


def language_card(record, width=354):
    height=294
    languages=record["languages"]
    shown=languages[:4]
    if len(languages)>4:
        shown=shown+[{"name":"Other","percent":sum(x["percent"] for x in languages[4:]),"color":"#8DA2B8"}]
    lines=[text(22,34,"Languages",22,LANGUAGES,600),
           text(width-22,34,f'{record["public_repositories"]} repos',13,MUTED,anchor="end")]
    lines.append(f'<defs><clipPath id="bar"><rect x="22" y="58" width="{width-44}" height="11" rx="5.5"/></clipPath></defs>')
    x=22
    for item in shown:
        segment=(width-44)*item["percent"]/100
        lines.append(f'<rect x="{x:.3f}" y="58" width="{segment:.3f}" height="11" fill="{escape(item["color"])}" clip-path="url(#bar)"/>')
        x+=segment
    for i,item in enumerate(shown):
        y=106+i*34
        lines += [f'<circle cx="28" cy="{y-5}" r="5.5" fill="{escape(item["color"])}"/>',
                  text(44,y,item["name"],16,PRIMARY),
                  text(width-22,y,f'{item["percent"]:.2f}%',16,MUTED,anchor="end")]
    if not shown:
        lines.append(text(22,124,"No language data",16,MUTED))
    lines.append(text(22,282,record["updated_at"][:10]+" UTC",13,"#A6B9D0"))
    return svg(width,height,"Most used languages",description(record),lines,vertical_gap=6)


def description(record):
    return (f'GitHub {record["username"]}: {record["stars"]} stars earned, {record["commits"]} public commit contributions '
            f'in the last 365 days, {record["pull_requests"]} public pull requests, {record["issues"]} public issues; '
            f'{record["total_contributions"]} contributions on the public calendar, current streak {record["streaks"]["current"]} days, '
            f'longest streak {record["streaks"]["longest"]} days. Updated {record["updated_at"]} UTC.')


def render_cards(record):
    return {
        "github-overview.svg":overview(record),
        "github-overview-mobile.svg":overview(record,True),
        "github-overview-card.svg":overview_card(record),
        "github-streak.svg":streak_card(record),
        "github-streak-tablet.svg":streak_card(record,600),
        "github-languages.svg":language_card(record),
        "github-languages-tablet.svg":language_card(record,600),
    }


def readme_block(record):
    version=record["updated_at"].replace("-","").replace(":","")+"-clean1"
    base=f'https://raw.githubusercontent.com/{record["username"]}/{record["username"]}/main/assets/stats/'
    alt=escape(description(record),quote=True)
    profile=f'https://github.com/{record["username"]}'
    return f'''<!-- github-stats:start -->
<h2>GitHub Stats</h2>

<p>
<a href="{profile}?tab=overview"><picture><source media="(max-width: 480px)" srcset="{base}github-overview-card.svg?v={version}" width="100%" /><source media="(max-width: 1000px)" srcset="{base}github-overview.svg?v={version}" width="100%" /><img src="{base}github-overview-card.svg?v={version}" width="32%" alt="{alt}" /></picture></a>
<a href="{profile}?tab=overview"><picture><source media="(max-width: 480px)" srcset="{base}github-streak.svg?v={version}" width="100%" /><source media="(max-width: 1000px)" srcset="{base}github-streak-tablet.svg?v={version}" width="100%" /><img src="{base}github-streak.svg?v={version}" width="32%" alt="{alt}" /></picture></a>
<a href="{profile}?tab=repositories"><picture><source media="(max-width: 480px)" srcset="{base}github-languages.svg?v={version}" width="100%" /><source media="(max-width: 1000px)" srcset="{base}github-languages-tablet.svg?v={version}" width="100%" /><img src="{base}github-languages.svg?v={version}" width="32%" alt="Language distribution by code bytes in public non-fork repositories. This measures code volume, not skill." /></picture></a>
</p>

<p><sub>Twice daily · <a href="docs/profile-statistics.md">Details</a></sub></p>
<!-- github-stats:end -->'''
