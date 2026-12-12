# Portfolio

David Vargas Timón's project site: hardware and software built by hand, on the way to brain-computer interfaces.

Plain HTML and CSS, put together by `build.py`, which uses only Python's standard library. The finished site goes into `docs/`, which GitHub Pages serves as it is: there's no build step online and nothing to install.

## Folders

| Folder | What's in it |
|---|---|
| `content/` | The writing. `about.html`, plus one file per project in `projects/` and per entry in `log/` |
| `templates/base.html` | The page frame: header, navigation, footer |
| `static/` | Copied into the site as it is: `css/`, `img/` (one folder per project), `models/` (3D models as GLB) |
| `data/` | Measurements behind the charts, such as the pan-tilt step responses |
| `tools/` | Scripts that make figures, such as `step_chart.py` |
| `inbox/` | Drop photos and videos here. Not published, and ignored by git |
| `docs/` | The built site. Don't edit it: `build.py` rewrites it each time |

## Adding a page

Each content file starts with its settings in a comment:

```html
<!--
title: A camera that follows a face
date: 2026-12-11
summary: One or two sentences for the cards and link previews.
cover: img/pan-tilt/cover.jpg
tags: ESP32, Python, OpenCV
-->
<p>The page...</p>
```

A project page can also set `number`, `period`, `short`, `parts` (what it's made from), `stats` (`value | label; …`) and `strip` (the photos in a row under it on the home page, comma-separated). The page header turns these into a title block, like the one in the corner of an engineering drawing. Give a project that isn't finished `status: building`: its row and page say "Building", and the home page's "Now" line points to it.

Inside a page, `{sim}` drops in the delay simulation (`static/js/sim.js`), and a chart written as `<img src="{root}….svg">` inside `<figure class="chart">` is copied into the page so it uses the page's fonts. Every `<figcaption>` is numbered automatically (Fig. 1, Fig. 2…).

Write `{root}` before any link to the site's own files, such as `{root}img/pan-tilt/cover.jpg`, so links work wherever the site is served from.

## Build and preview

```bash
python3 build.py --serve
```

Then open http://localhost:8000.

## Media

- **Photos:** made with `sips -Z 1400 -s format jpeg -s formatOptions 78 IN --out OUT` (built into macOS), so each is about 200 to 300 KB.
- **Videos:** short clips are compressed with ffmpeg to H.264 MP4 at 720p, silent where sound adds nothing. Longer videos belong on YouTube.
- **Thumbnails and link previews:** `python3 tools/make_images.py` makes the square thumbnails for each project's `strip` and the 1200 × 630 preview images in `static/img/og/` (needs Pillow). Run it after adding photos or changing a strip.
- **Charts:** `tools/step_chart.py` and `tools/pid_chart.py` draw the SVG charts from `data/`.
- **3D models:** exported from the build123d CAD with `cad/parts/export_web.py`, which also turns the material into matte plastic (otherwise glTF draws black parts as black metal). The pages show them with Google's `<model-viewer>`.

## Publishing

The site is live at **https://davidvart.github.io/**, served by GitHub Pages from the `docs/` folder of the `main` branch of [DavidVart/DavidVart.github.io](https://github.com/DavidVart/DavidVart.github.io).

To update it:

1. Rebuild: `python3 build.py`. Run `python3 tools/make_images.py` first if photos or strips changed.
2. Commit, then push: `git push origin main`.
3. Pages republishes in a minute or two.

Commits use GitHub's no-reply address, set in this repository's git config, so your email isn't in the history.

`SITE["url"]` in `build.py` holds the address. It makes the link previews, the canonical links, `sitemap.xml`, `robots.txt` and `404.html`.

- **LinkedIn:** after changing a page's title, description or picture, paste its link into LinkedIn's Post Inspector, which refreshes the cached preview.
- **Google:** adding the site in Google Search Console and submitting `https://davidvart.github.io/sitemap.xml` gets it indexed sooner.

## Design

Drawings, ink and one red: the colours of a white desk, black PLA and a breadboard's red rail (its blue rail turns up in the charts). Source Serif 4 is for reading and Source Sans 3 for labels, both from Google Fonts.

- **The home page opens on a drawing sheet:** squared paper, a frame with zone marks and a title block, and the pan-tilt mount turning as a live wireframe straight from the CAD. `cad/parts/export_wire.py` exports the edges to `static/models/pan-tilt-wire.json`, and `static/js/hero.js` draws them.
- **Projects are spreads across the page.** The delay simulation sits in a black band.
- **"Where this is going" is a timeline drawn to scale,** with a broken axis.
- **Project pages read like a report:** a title block, the first figure across the full width, contents in the left margin that follow your reading, and captions in the right margin.

Motion has a reason or it isn't there:
- photos appear layer by layer as if printed;
- section rules draw across;
- the timeline's bars grow;
- charts trace their measurements;
- the drawing and the simulation move.

Everything is still for visitors who ask for reduced motion. On purpose there's no glow, no gradient text, no pill-shaped tags, no counters that tick up and no generic fade-in: those made the first version look generated.

The previous design is kept in `archive/` (not in git) if it's ever needed.
