"""Makes the small images the pages need from the full-size photos in static/:

- square thumbnails for each project's photo strip (the "strip:" setting), in static/img/thumbs/
- 1200 x 630 link-preview images (Open Graph) in static/img/og/: one per project from its
  cover, and one for the home page from three projects side by side

    python3 tools/make_images.py

Run it after adding photos or changing a strip. Needs Pillow (pip install pillow); build.py
itself still needs nothing but Python.
"""

import re
from pathlib import Path

from PIL import Image, ImageOps

HERE = Path(__file__).resolve().parent.parent
STATIC, CONTENT = HERE / "static", HERE / "content"
THUMB_SIZE = 560  # shown at up to about 280 px wide, so sharp on retina screens
# The home page preview: one photo from each project, newest last
HOME_PREVIEW = ["img/platform/bench.jpg", "img/pan-tilt/cover.jpg", "img/microscope/body-front.jpg"]


def settings(path):
    m = re.match(r"\s*<!--(.*?)-->", path.read_text(encoding="utf-8"), re.S)
    out = {}
    for line in m.group(1).strip().splitlines():
        key, _, value = line.partition(":")
        out[key.strip()] = value.strip()
    return out


def thumb_path(rel):
    """Where the thumbnail of static/REL goes. build.py uses the same rule."""
    rel = rel[4:] if rel.startswith("img/") else rel
    return "img/thumbs/" + str(Path(rel).with_suffix(".jpg"))


def load(rel):
    return ImageOps.exif_transpose(Image.open(STATIC / rel)).convert("RGB")


def save(im, rel, quality):
    out = STATIC / rel
    out.parent.mkdir(parents=True, exist_ok=True)
    im.save(out, "JPEG", quality=quality, optimize=True, progressive=True)
    return out


def main():
    made = 0
    for page in sorted((CONTENT / "projects").glob("*.html")):
        meta = settings(page)
        for rel in [s.strip() for s in meta.get("strip", "").split(",") if s.strip()]:
            im = ImageOps.fit(load(rel), (THUMB_SIZE, THUMB_SIZE), Image.LANCZOS)
            save(im, thumb_path(rel), 74)
            made += 1
        if meta.get("cover"):
            im = ImageOps.fit(load(meta["cover"]), (1200, 630), Image.LANCZOS, centering=(0.5, 0.45))
            save(im, f"img/og/{page.stem}.jpg", 82)
            made += 1
    # Home: three photos side by side with white gutters, like prints laid on the desk
    w, h, gap = 1200, 630, 10
    panel = (w - 2 * gap) // 3
    home = Image.new("RGB", (w, h), "white")
    for i, rel in enumerate(HOME_PREVIEW):
        im = ImageOps.fit(load(rel), (panel, h), Image.LANCZOS, centering=(0.5, 0.5))
        home.paste(im, (i * (panel + gap), 0))
    save(home, "img/og/home.jpg", 82)
    made += 1
    print(f"made {made} images in static/img/thumbs and static/img/og")


if __name__ == "__main__":
    main()
