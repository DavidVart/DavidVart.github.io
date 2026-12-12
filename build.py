#!/usr/bin/env python3
"""Builds the portfolio into docs/, which GitHub Pages serves as it is.

    python3 build.py           # build the site into docs/
    python3 build.py --serve   # build, then serve docs/ at http://localhost:8000

Pages are HTML files in content/, each starting with its settings in a comment:

    <!--
    title: A camera that follows a face
    short: Pan-tilt camera
    date: 2026-12-11
    start: 2026-12-08
    number: 02
    period: 8–11 Dec 2026
    summary: One or two sentences for the home page and link previews.
    cover: img/pan-tilt/cover.jpg
    feature: img/pan-tilt/cover.jpg
    parts: ESP32, 2 MF90 servos, Logitech C270 webcam
    stats: 219 ms | from move to picture; 30 fps | tracking
    tags: ESP32, OpenCV, 3D printing
    strip: img/pan-tilt/cad-front.png, img/pan-tilt/cover.jpg
    -->
    <p>The page itself...</p>

A project still being built gets "status: building". "feature" is the big photo or video (.mp4,
with a .jpg poster of the same name) beside the project on the home page, and "strip" lists the
small photos under it; tools/make_images.py makes their thumbnails and the link-preview images.
"start" and "date" (the end) place it on the timeline. A page's first figure is shown across the
whole width, and its <h2>s become the contents in the margin.

Inside a page, {root} stands for the way back to the top of the site, so links work on GitHub
Pages, on a custom domain and from the files on disk, and {sim} drops in the delay simulation.
Charts written as <img src="{root}....svg"> inside <figure class="chart"> are copied into the
page, so they use the page's fonts.

content/about.html becomes /about/, content/projects/NAME.html becomes /projects/NAME/, and
content/log/NAME.html becomes /log/NAME/. The home page and the lists are made from the settings.

Only Python's standard library is used: nothing to install, nothing to update.
"""

import hashlib
import html
import json
import re
import shutil
import sys
from datetime import date
from pathlib import Path
from string import Template

HERE = Path(__file__).resolve().parent
CONTENT, STATIC, OUT = HERE / "content", HERE / "static", HERE / "docs"
SITE = {
    "name": "David Vargas Timón",
    "short": "David Vargas",
    "place": "Madrid",
    "description": "Small machines that sense and move, built at home to learn the hardware side of "
                   "brain-computer interfaces: designed, printed, wired, programmed and measured.",
    # The public address, ending in "/", once the site is published (e.g. "https://name.github.io/").
    # LinkedIn and other sites only show a link's preview image when this is set.
    "url": "https://davidvart.github.io/",
    # Profiles elsewhere, for the contact links and for search engines: (label, address)
    "links": [("LinkedIn", "https://www.linkedin.com/in/david-vargas-timon/"), ("GitHub", "https://github.com/DavidVart")],
    "email": "davidvartim@gmail.com",
}
NAV = [("Projects", "projects/"), ("Notes", "log/"), ("About", "about/")]
# After the projects, for "Where this is going": what, when (in words), status, and the dates
# its bar spans on the timeline. Status: next, later or goal.
PLAN = [
    ("A first wearable", "Early 2027", "next", date(2027, 1, 1), date(2027, 3, 31)),
    ("Reading neural signals", "2027", "later", date(2027, 4, 1), date(2027, 12, 31)),
    ("Brain-computer interfaces", "", "goal", None, None),
]
# The drawing behind the home page's opening: exported from the CAD by cad/parts/export_wire.py
HERO = {
    "wire": "models/pan-tilt-wire.json",
    "block": [("Drawing", "Pan-tilt mount"), ("Parts", "5, printed in black PLA"),
              ("Drawn in", "build123d, in Python"), ("Project", "02 · December 2026")],
}


def asset(rel):
    """A link to a file in static/ with a stamp of its contents, so browsers never use an old copy."""
    stamp = hashlib.sha1((STATIC / rel).read_bytes()).hexdigest()[:8]
    return f"{{root}}{rel}?v={stamp}"


def esc(text):
    return html.escape(str(text), quote=True)


def read_page(path):
    """The settings and body of one content file."""
    text = path.read_text(encoding="utf-8")
    m = re.match(r"\s*<!--(.*?)-->\s*(.*)", text, re.S)
    if not m:
        sys.exit(f"{path}: needs its settings in a comment at the top")
    meta = {}
    for line in m.group(1).strip().splitlines():
        key, _, value = line.partition(":")
        if key.strip():
            meta[key.strip()] = value.strip()
    for required in ("title", "date", "summary"):
        if required not in meta:
            sys.exit(f"{path}: missing '{required}' in its settings")
    meta["date"] = date.fromisoformat(meta["date"])
    if meta.get("start"):
        meta["start"] = date.fromisoformat(meta["start"])
    split = lambda key, sep=",": [t.strip() for t in meta.get(key, "").split(sep) if t.strip()]
    meta["tags"], meta["strip"] = split("tags"), split("strip")
    meta["stats"] = [tuple(p.strip() for p in item.split("|", 1)) for item in split("stats", ";") if "|" in item]
    meta["slug"] = path.stem
    meta["title_short"] = meta.get("short", meta["title"])
    return meta, m.group(2)


def nice_date(d):
    return f"{d.day} {d.strftime('%B %Y')}"


def short_date(d):
    return f"{d.day} {d.strftime('%b %Y')}"


def thumb_path(rel):
    """The thumbnail of static/REL, made by tools/make_images.py (same rule there)."""
    rel = rel[4:] if rel.startswith("img/") else rel
    return "img/thumbs/" + str(Path(rel).with_suffix(".jpg"))


def building(meta):
    return meta.get("status", "").lower() == "building"


def status_text(meta):
    return "Building" if building(meta) else "Done"


def inline_charts(body):
    """Copies each chart's SVG into the page, so it is drawn in the page's own fonts."""
    def swap(m):
        svg = (STATIC / m.group(1)).read_text(encoding="utf-8")
        svg = re.sub(r"<\?xml[^>]*\?>\s*", "", svg)
        return svg.replace('role="img"', f'role="img" aria-label="{m.group(2)}"', 1)
    return re.sub(r'<img src="\{root\}([^"]+\.svg)" alt="([^"]*)"[^>]*>', swap, body)


def sim_html():
    """The delay simulation (js/sim.js brings it to life)."""
    return (
        '<figure class="sim" data-sim>'
        '<div class="sim-stage"><canvas class="sim-canvas" tabindex="0" role="img" aria-label="A simulation: '
        'a camera frame chasing a target that follows your pointer. With the canvas focused, the arrow keys '
        'move the target."></canvas></div>'
        '<div class="sim-controls">'
        '<div class="sim-presets" role="group" aria-label="Try">'
        '<button type="button" data-preset="plan">My first plan</button>'
        '<button type="button" data-preset="slow">What I settled on</button>'
        '<button type="button" data-preset="smith">Remembering moves sent</button>'
        '</div>'
        '<label class="sim-slider"><span>Correction per frame</span>'
        '<input type="range" name="gain" min="2" max="40" step="1" value="8"><output>8%</output></label>'
        '<label class="sim-slider"><span>Delay</span>'
        '<input type="range" name="delay" min="0" max="400" step="1" value="219"><output>219 ms</output></label>'
        '<label class="sim-check"><input type="checkbox" name="smith"> Remember the moves already sent '
        '(a Smith predictor)</label>'
        '</div>'
        '<figcaption>A simulation of the camera\'s real loop, with the numbers I measured on 11 December: '
        '30 frames a second, 219 ms from move to picture, and 0.85° of turn for each degree asked. The solid '
        'frame is where the camera points; the dashed one is what its picture shows. Move your pointer over '
        'the grid, or tap it.</figcaption>'
        '<noscript><p>This figure needs JavaScript. The pan-tilt camera\'s page has the measurements.</p></noscript>'
        '</figure>'
    )


def media_html(path, label):
    """A photo, or a looping video (.mp4) with the poster of the same name, for a project's spread."""
    if path.endswith(".mp4"):
        return (f'<video data-autoplay muted loop playsinline preload="none" poster="{{root}}{path[:-4]}.jpg" '
                f'aria-label="{esc(label)}"><source src="{{root}}{path}" type="video/mp4"></video>')
    return f'<img src="{{root}}{path}" alt="{esc(label)}" loading="lazy" decoding="async">'


def strip_html(meta, href):
    if not meta["strip"]:
        return ""
    imgs = "".join(f'<img src="{{root}}{thumb_path(p)}" alt="" width="560" height="560" loading="lazy" '
                   f'decoding="async">' for p in meta["strip"])
    return f'<a class="strip" href="{href}" tabindex="-1" aria-hidden="true">{imgs}</a>'


def spread(meta, flip):
    """One project across the page: a big photo or video on one side, the story and numbers on the other."""
    href = f'{{root}}projects/{meta["slug"]}/'
    feature = meta.get("feature") or meta.get("cover", "")
    specs = "".join(f'<div><dt>{esc(label)}</dt><dd>{esc(v)}</dd></div>' for v, label in meta["stats"][:4])
    return (
        f'<article class="spread{" flip" if flip else ""}">'
        f'<a class="spread-media reveal" href="{href}" tabindex="-1" aria-hidden="true">'
        f'{media_html(feature, meta["title"]) if feature else ""}</a>'
        f'<div class="spread-text">'
        f'<p class="record-meta"><span class="record-num">{esc(meta.get("number", ""))}</span>'
        f'<span>{esc(meta.get("period", short_date(meta["date"])))}</span>'
        f'<span class="status {"now" if building(meta) else "done"}">{status_text(meta)}</span></p>'
        f'<h3><a href="{href}">{esc(meta["title"])}</a></h3>'
        f'<p class="record-summary">{esc(meta["summary"])}</p>'
        + (f'<dl class="specs">{specs}</dl>' if specs else "")
        + f'{strip_html(meta, href)}'
        f'<p class="spread-link"><a href="{href}">Read how it went</a></p>'
        f'</div></article>'
    )


def titleblock(meta):
    """The project's details, set out like the title block in the corner of a drawing."""
    cells = [("Project", meta.get("number", ""), ""), ("Built", meta.get("period", ""), ""),
             ("Status", status_text(meta), " now" if building(meta) else "")]
    if meta.get("parts"):
        cells.append(("Made from", meta["parts"], " wide"))
    cells += [(label, value, " num") for value, label in meta["stats"]]
    if meta["tags"]:
        cells.append(("Tools", ", ".join(meta["tags"]), " wide"))
    cells = [c for c in cells if c[1]]
    singles = [i for i, c in enumerate(cells) if "wide" not in c[2]]
    if len(singles) % 2:  # on narrow screens (2 columns) the odd one out takes a whole row
        k, v, cls = cells[singles[-1]]
        cells[singles[-1]] = (k, v, cls + " odd")
    col = 0  # on wide screens the block has 6 columns: let the last cell fill out its row
    for _, _, cls in cells:
        span = 2 if "wide" in cls else 1
        col = span if col + span > 6 else col + span
    fill = 6 - col + (2 if "wide" in cells[-1][2] else 1)
    items = "".join(f'<div class="cell{cls}"' + (f' style="--fill:{fill}"' if i == len(cells) - 1 else "")
                    + f'><dt>{esc(k)}</dt><dd>{esc(v)}</dd></div>' for i, (k, v, cls) in enumerate(cells))
    return f'<dl class="titleblock">{items}</dl>'


def plan_list(projects):
    """The plan as a list: for phones, and for screen readers everywhere."""
    rows = []
    for m, _ in sorted(projects, key=lambda mb: mb[0].get("number", "")):
        cls, word = ("now", "Now") if building(m) else ("done", "Done")
        rows.append((cls, word, m.get("period", ""), f'<a href="{{root}}projects/{m["slug"]}/">{esc(m["title_short"])}</a>'))
    for what, when, status, _, _ in PLAN:
        word = {"next": "Next", "later": "Later", "goal": "The goal"}[status]
        rows.append((status, word, when, esc(what)))
    items = "".join(f'<li class="{cls}"><span class="plan-status">{word}</span><span class="plan-when">{esc(when)}</span>'
                    f'<span class="plan-what">{what}</span></li>' for cls, word, when, what in rows)
    return f'<ol class="plan">{items}</ol>'


def timeline_svg(projects, today):
    """The plan drawn to scale, with a broken axis as on a drawing: December 2026 by the day, then
    2027 by the month, then an arrow to the goal."""
    a0, a1, b0, b1 = date(2026, 12, 1), date(2027, 1, 1), date(2027, 1, 1), date(2028, 1, 1)
    xa0, xa1, xb0, xb1, axis = 20, 610, 680, 1100, 196

    def x(d):
        if d < a1:
            return xa0 + (d - a0).days / (a1 - a0).days * (xa1 - xa0)
        return xb0 + (min(d, b1) - b0).days / (b1 - b0).days * (xb1 - xb0)

    out = [f'<line class="tl-axis" x1="{xa0}" x2="{xa1}" y1="{axis}" y2="{axis}"/>',
           f'<line class="tl-axis" x1="{xb0}" x2="{xb1}" y1="{axis}" y2="{axis}"/>',
           f'<path class="tl-break" d="M{xa1 + 18} {axis + 9} l10 -18 M{xa1 + 34} {axis + 9} l10 -18"/>']
    for day in range(1, 32):
        tx = x(date(2026, 12, day))
        big = day in (1, 8, 15, 22, 29)
        out.append(f'<line class="tl-tick" x1="{tx:.1f}" x2="{tx:.1f}" y1="{axis}" y2="{axis + (8 if big else 4)}"/>')
        if big:
            out.append(f'<text class="tl-label" x="{tx:.1f}" y="{axis + 24}" text-anchor="middle">{day}</text>')
    for m in range(1, 13):
        tx = x(date(2027, m, 1))
        out.append(f'<line class="tl-tick" x1="{tx:.1f}" x2="{tx:.1f}" y1="{axis}" y2="{axis + 8}"/>')
        out.append(f'<text class="tl-label" x="{tx + 3:.1f}" y="{axis + 24}">{date(2027, m, 1).strftime("%b")}</text>')
    out.append(f'<text class="tl-year" x="{xa0}" y="{axis + 46}">December 2026, by the day</text>')
    out.append(f'<text class="tl-year" x="{xb0}" y="{axis + 46}">2027, by the month</text>')

    bars = []
    for i, (m, _) in enumerate(sorted(projects, key=lambda mb: mb[0].get("number", ""))):
        start = m.get("start") or m["date"]
        end = today if building(m) else m["date"]
        bars.append((x(start), max(x(end), x(start) + 6), m["title_short"], "now" if building(m) else "done",
                     f'{{root}}projects/{m["slug"]}/'))
    for what, _, status, start, end in PLAN:
        if start:
            bars.append((x(start), x(end), what, "planned", None))
    for i, (bx0, bx1, label, kind, href) in enumerate(bars):
        y = axis - 30 - (i % 3) * 38
        tall = 24 if kind == "planned" else 12  # planned bars are open boxes, tall enough to hold their name
        inside = bx1 + 8 + len(label) * 8.6 > 1195  # a name that would run off the edge goes inside its bar
        tx = bx0 + 10 if inside else bx1 + 8
        bar = (f'<rect class="tl-bar {kind}" style="--i:{i}" x="{bx0:.1f}" y="{y - tall / 2:.0f}" width="{bx1 - bx0:.1f}" height="{tall}"/>'
               f'<line class="tl-lead" x1="{bx0:.1f}" x2="{bx0:.1f}" y1="{y + tall / 2:.0f}" y2="{axis}"/>'
               f'<text class="tl-name {kind}" x="{tx:.1f}" y="{y + 5}">{esc(label)}</text>')
        out.append(f'<a href="{href}">{bar}</a>' if href else bar)
    goal = next((p[0] for p in PLAN if p[2] == "goal"), "")
    out.append(f'<path class="tl-arrow" d="M{xb1 + 8} {axis - 106} H{xb1 + 84} m-9 -6 l9 6 l-9 6"/>')
    out.append(f'<text class="tl-name goal" x="{xb1 + 84}" y="{axis - 120}" text-anchor="end">{esc(goal)}</text>')
    nx = x(today)
    out.append(f'<line class="tl-now" x1="{nx:.1f}" x2="{nx:.1f}" y1="{axis - 150}" y2="{axis + 10}"/>'
               f'<text class="tl-now-label" x="{nx + 6:.1f}" y="{axis - 140}">Now, {today.day} {today.strftime("%b")}</text>')
    return (f'<svg class="timeline" viewBox="0 0 1200 262" role="img" aria-label="Timeline of the projects so far '
            f'and the plan, drawn to scale">{"".join(out)}</svg>')


def notes_html(logs):
    return "".join(
        f'<li><time datetime="{m["date"]}">{short_date(m["date"])}</time>'
        f'<a href="{{root}}log/{m["slug"]}/">{esc(m["title"])}</a><p>{esc(m["summary"])}</p></li>'
        for m, _ in logs)


def person_json():
    """Tells search engines whose site this is, so a search for the name can find it."""
    data = {"@context": "https://schema.org", "@type": "Person", "name": SITE["name"],
            "jobTitle": "Software engineer", "description": SITE["description"]}
    if SITE["url"]:
        data["url"] = SITE["url"]
    if SITE["links"]:
        data["sameAs"] = [href for _, href in SITE["links"]]
    if SITE.get("email"):
        data["email"] = SITE["email"]
    return f'<script type="application/ld+json">{json.dumps(data, ensure_ascii=False)}</script>'


def search_files(pages):
    """robots.txt and sitemap.xml, so search engines find every page. They need the public address."""
    if not SITE["url"]:
        return
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE['url']}sitemap.xml\n")
    urls = "".join(f"<url><loc>{SITE['url']}{rel + '/' if rel else ''}</loc><lastmod>{when.isoformat()}</lastmod></url>"
                   for rel, when in pages)
    (OUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n'
                                     f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>\n')


def not_found_page():
    """GitHub Pages shows docs/404.html for any address that doesn't exist. Links in it start
    from the site's own address, since it can appear at any depth."""
    if not SITE["url"]:
        return
    body = ('<section class="block wrap list-page"><div class="block-head"><h1>Not on the drawing</h1>'
            '<p>There\'s no page at this address. It may have moved.</p></div>'
            '<p class="more"><a href="{root}">The home page</a> · <a href="{root}projects/">All projects</a></p></section>')
    write("", "Page not found", "There's no page at this address.", body, "page-list")
    home = OUT / "index.html"
    (OUT / "404.html").write_text(home.read_text(encoding="utf-8").replace('href="./', f'href="{SITE["url"]}')
                                  .replace('src="./', f'src="{SITE["url"]}'), encoding="utf-8")


def contact_links():
    links = ([("Email", f"mailto:{SITE['email']}")] if SITE.get("email") else []) + SITE["links"]
    return "".join(f'<p><a href="{esc(href)}">{label}</a></p>' for label, href in links)


def og_tags(rel_dir, title, description, image, kind):
    tags = [f'<meta property="og:title" content="{esc(title)}">',
            f'<meta property="og:description" content="{esc(description)}">',
            f'<meta property="og:type" content="{kind}">',
            f'<meta property="og:site_name" content="{esc(SITE["name"])}">',
            '<meta name="twitter:card" content="summary_large_image">']
    if SITE["url"]:
        page = SITE["url"] + (f"{rel_dir}/" if rel_dir else "")
        tags += [f'<link rel="canonical" href="{page}">', f'<meta property="og:url" content="{page}">',
                 f'<meta property="og:image" content="{SITE["url"]}{image}">',
                 '<meta property="og:image:width" content="1200">', '<meta property="og:image:height" content="630">',
                 f'<meta property="og:image:alt" content="Photos of {esc(title)}">']
    return "\n".join(tags)


def write(rel_dir, title, description, body, page_class="", image="img/og/home.jpg", kind="website", scripts=""):
    """Writes docs/REL_DIR/index.html from the base template."""
    depth = len(Path(rel_dir).parts) if rel_dir else 0
    root = "../" * depth or "./"
    section = rel_dir.split("/")[0] if rel_dir else ""
    current = ' aria-current="page"'
    nav = "".join(f'<a href="{{root}}{href}"{current if href.rstrip("/") == section else ""}>{label}</a>'
                  for label, href in NAV)
    if "data-sim" in body:
        scripts += f'<script defer src="{asset("js/sim.js")}"></script>'
    if "data-wire" in body:
        scripts += f'<script defer src="{asset("js/hero.js")}"></script>'
    page = Template((HERE / "templates" / "base.html").read_text(encoding="utf-8")).substitute(
        title=esc(title), description=esc(description), site_name=esc(SITE["name"]), place=esc(SITE["place"]),
        nav=nav, body=body, page_class=page_class, year=date.today().year, og=og_tags(rel_dir, title, description, image, kind),
        built=nice_date(date.today()), lines=len((HERE / "build.py").read_text(encoding="utf-8").splitlines()),
        scripts=scripts, css=asset("css/style.css"), js=asset("js/site.js"), contact=contact_links())
    out = OUT / rel_dir / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page.replace("{root}", root), encoding="utf-8")


def prepare(body):
    return inline_charts(body).replace("{sim}", sim_html())


def sections(body):
    """Gives each <h2> an id, and returns the body with the list of (id, title) for the contents."""
    found = []

    def name(m):
        text = re.sub(r"<[^>]+>", "", m.group(1))
        sid = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:50] or f"part-{len(found) + 1}"
        found.append((sid, text))
        return f'<h2 id="{sid}">{m.group(1)}</h2>'
    return re.sub(r"<h2>(.*?)</h2>", name, body), found


def lead_figure(body):
    """Splits off a page's opening figure, which is shown across the whole width."""
    m = re.match(r"\s*(<figure\b.*?</figure>)\s*(.*)", body, re.S)
    return (m.group(1), m.group(2)) if m else ("", body)


def project_page(meta, body, older, newer):
    lead, body = lead_figure(prepare(body))
    body, toc = sections(body)
    contents = "".join(f'<li><a href="#{sid}"><span class="toc-n">{i}</span>{esc(t)}</a></li>'
                       for i, (sid, t) in enumerate(toc, 1))
    nav = []
    for cls, other, word in (("prev", older, "Previous"), ("next", newer, "Next")):
        if other:
            nav.append(f'<a class="{cls}" href="{{root}}projects/{other["slug"]}/"><span>{word} · '
                       f'{esc(other.get("number", ""))}</span>{esc(other["title"])}</a>')
        elif cls == "next" and PLAN:
            nav.append(f'<a class="next" href="{{root}}#plan"><span>Coming next</span>{esc(PLAN[0][0])}</a>')
        else:
            nav.append("<span></span>")
    return (
        f'<article class="project">'
        f'<header class="page-head wrap">'
        f'<p class="crumbs"><a href="{{root}}projects/">Projects</a> <span aria-hidden="true">/</span> '
        f'{esc(meta.get("number", ""))}</p>'
        f'<h1>{esc(meta["title"])}</h1>'
        f'<p class="lede">{esc(meta["summary"])}</p>'
        f'{titleblock(meta)}'
        f'</header>'
        + (f'<div class="lead wrap reveal">{lead}</div>' if lead else "")
        + f'<div class="doc wrap">'
        f'<aside class="doc-rail" aria-label="On this page"><nav class="rail-inner">'
        f'<p class="rail-title">On this page</p><ol class="toc">{contents}</ol></nav></aside>'
        f'<div class="prose">{body}</div>'
        f'</div>'
        f'<nav class="project-nav wrap" aria-label="More projects">{"".join(nav)}</nav>'
        f'</article>'
    )


def article_page(meta, body, crumb_label, crumb_href, dated=True):
    when = f'<p class="dateline"><time datetime="{meta["date"]}">{nice_date(meta["date"])}</time></p>' if dated else ""
    return (
        f'<article class="article">'
        f'<header class="page-head wrap narrow">'
        f'<p class="crumbs"><a href="{{root}}{crumb_href}">{crumb_label}</a></p>'
        f'<h1>{esc(meta["title"])}</h1>{when}<p class="lede">{esc(meta["summary"])}</p>'
        f'</header><div class="doc wrap plain"><div class="prose">{prepare(body)}</div></div></article>'
    )


def hero_html(now, updated):
    data = (STATIC / HERO["wire"]).read_text(encoding="utf-8")
    cols = "".join(f"<span>{i}</span>" for i in range(1, 9))
    rows = "".join(f"<span>{c}</span>" for c in "ABCD")
    block = "".join(f"<div><dt>{esc(k)}</dt><dd>{esc(v)}</dd></div>" for k, v in HERO["block"])
    now_line = (f'<p class="hero-now"><span class="now-word">Now</span> building the '
                f'<a href="{{root}}projects/{now["slug"]}/">{esc(now["title_short"])}</a>'
                f'<span class="sep" aria-hidden="true">·</span><span class="updated">updated {nice_date(updated)}</span></p>'
                if now else "")
    return (
        '<section class="hero">'
        '<canvas class="hero-wire" data-wire aria-hidden="true"></canvas>'
        f'<script type="application/json" id="wire-data">{data}</script>'
        f'<div class="hero-frame" aria-hidden="true"><div class="zones top">{cols}</div><div class="zones bottom">{cols}</div>'
        f'<div class="zones left">{rows}</div><div class="zones right">{rows}</div></div>'
        '<div class="hero-inner wrap"><div class="hero-text">'
        '<h1 class="hero-lead">I write ground software for satellites, and at home I build small machines that sense and move.</h1>'
        '<p class="hero-sub">I\'m David Vargas, a software engineer in Madrid. I\'m teaching myself hardware '
        'one project at a time, because I want to work on brain-computer interfaces. Each project here is designed, '
        'printed, wired, programmed and measured, and the dead ends are included.</p>'
        f'{now_line}'
        '</div></div>'
        f'<dl class="hero-block">{block}</dl>'
        '</section>'
    )


def home_page(projects, newest_first, logs):
    now = next((m for m, _ in newest_first if building(m)), None)
    updated = max([m["date"] for m, _ in projects] + [m["date"] for m, _ in logs])
    today = max(date.today(), updated)
    return (
        hero_html(now, updated)
        + '<section class="block wrap" id="projects">'
        '<div class="block-head"><h2>Projects</h2><p>Newest first, with what I measured and what went wrong.</p></div>'
        f'<div class="spreads">{"".join(spread(m, i % 2) for i, (m, _) in enumerate(newest_first))}</div>'
        '</section>'
        '<section class="band" id="delay"><div class="wrap band-inner">'
        '<div class="band-head"><p class="band-kicker">What every project so far has taught me</p>'
        '<h2>The delay in the loop</h2></div>'
        '<div class="band-text">'
        '<p>Both of my control projects ran into the same thing. On the self-levelling platform, a tenth of a second '
        'of servo lag was enough to make the arm wobble. My pan-tilt camera sees the world 219 ms late, about seven '
        'frames, so a controller that only reacts to the picture keeps correcting an offset it has already dealt '
        'with. If it\'s eager, it swings from side to side.</p>'
        '<p>Try it with the numbers I measured. Start with my first plan, then the gentler gain I settled on, then '
        'the fix: the tracker remembers the moves it has sent, so it stops counting them twice.</p>'
        '</div>'
        f'{sim_html()}'
        '<p class="band-coda">A brain-computer interface has the same problem, with more at stake: a delay between '
        'what a person intends and what the machine does. With too much of it, the person ends up correcting for the '
        'machine instead of using it. That\'s the part I most want to work on.</p>'
        '</div></section>'
        '<section class="block wrap" id="plan">'
        '<div class="block-head"><h2>Where this is going</h2><p>Drawn to scale. The axis breaks after December, '
        'as it would on a drawing.</p></div>'
        f'<div class="plan-wrap reveal">{timeline_svg(projects, today)}{plan_list(projects)}</div>'
        '</section>'
        '<section class="block wrap" id="notes">'
        '<div class="block-head"><h2>Notes</h2><p>Short entries as things happen.</p></div>'
        f'<ul class="notes">{notes_html(logs[:6])}</ul>'
        '<p class="more"><a href="{root}log/">All notes</a></p>'
        '</section>'
    )


def build():
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(STATIC, OUT)
    (OUT / ".nojekyll").write_text("")  # serve every file as it is on GitHub Pages

    projects = [read_page(p) for p in (CONTENT / "projects").glob("*.html")]
    by_number = sorted(projects, key=lambda mb: mb[0].get("number", ""))
    newest_first = list(reversed(by_number))
    logs = sorted((read_page(p) for p in (CONTENT / "log").glob("*.html")),
                  key=lambda mb: (mb[0]["date"], mb[0]["slug"]), reverse=True)

    for i, (meta, body) in enumerate(by_number):
        older = by_number[i - 1][0] if i > 0 else None
        newer = by_number[i + 1][0] if i + 1 < len(by_number) else None
        og = f"img/og/{meta['slug']}.jpg" if (STATIC / "img" / "og" / f"{meta['slug']}.jpg").exists() else "img/og/home.jpg"
        write(f"projects/{meta['slug']}", meta["title"], meta["summary"],
              project_page(meta, body, older, newer), "page-project", og, "article")
    for meta, body in logs:
        write(f"log/{meta['slug']}", meta["title"], meta["summary"],
              article_page(meta, body, "Notes", "log/"), "page-article", kind="article")

    about_meta, about_body = read_page(CONTENT / "about.html")
    write("about", about_meta["title"], about_meta["summary"],
          article_page(about_meta, about_body, SITE["name"], "", dated=False), "page-article")

    write("projects", "Projects", "Every project, newest first.",
          '<section class="block wrap list-page"><div class="block-head"><h1>Projects</h1>'
          '<p>Newest first, with what I measured and what went wrong.</p></div>'
          f'<div class="spreads">{"".join(spread(m, i % 2) for i, (m, _) in enumerate(newest_first))}</div></section>',
          "page-list")
    write("log", "Notes", "Short entries as the projects go.",
          '<section class="block wrap list-page"><div class="block-head"><h1>Notes</h1>'
          '<p>Short entries as things happen.</p></div>'
          f'<ul class="notes">{notes_html(logs)}</ul></section>', "page-list")

    not_found_page()
    write("", SITE["name"], SITE["description"], home_page(projects, newest_first, logs) + person_json(), "page-home")
    pages = [("", max(m["date"] for m, _ in projects + logs)), ("projects", max(m["date"] for m, _ in projects)),
             ("log", max(m["date"] for m, _ in logs)), ("about", about_meta["date"])]
    pages += [(f"projects/{m['slug']}", m["date"]) for m, _ in projects] + [(f"log/{m['slug']}", m["date"]) for m, _ in logs]
    search_files(pages)
    print(f"built {len(projects)} project(s), {len(logs)} log entr{'y' if len(logs) == 1 else 'ies'} "
          f"and the about page into {OUT}")
    if not SITE["url"]:
        print("note: SITE['url'] is empty, so pages have no link-preview image yet; set it before publishing")


if __name__ == "__main__":
    build()
    if "--serve" in sys.argv:
        import functools
        import http.server

        handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(OUT))
        print("serving http://localhost:8000 (Ctrl-C stops)")
        http.server.ThreadingHTTPServer(("127.0.0.1", 8000), handler).serve_forever()
