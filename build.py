#!/usr/bin/env python3
"""Build a minimalist photoblog from the images in ./photos into ./dist."""
import html
import re
import shutil
from datetime import datetime
from email.utils import format_datetime
from pathlib import Path

from PIL import Image, ImageOps

# ---- Settings ---------------------------------------------------------------
SITE_TITLE = "Swett Archive"
SITE_DESCRIPTION = ""
SITE_URL = "https://cswett.com"       # e.g. "https://yourname.github.io/my-photoblog" (no trailing slash). Enables RSS.
HOME_COUNT = 20     # how many photos appear on the front page
LARGE_PX = 1400     # long edge of the main image
THUMB_PX = 100      # long edge of archive thumbnails
JPEG_QUALITY = 91
# -----------------------------------------------------------------------------

ROOT = Path(__file__).parent
SRC = ROOT / "photos"
OUT = ROOT / "dist"
EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}

CSS = """
:root{--bg:#fff;--fg:#1a1a1a;--muted:#767676}
@media (prefers-color-scheme:dark){:root{--bg:#141414;--fg:#e8e8e8;--muted:#8a8a8a}}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--fg);
  font:17px/1.55 Georgia,"Times New Roman",serif}
a{color:inherit}
a:focus-visible{outline:2px solid var(--fg);outline-offset:3px}
.wrap{max-width:1400px;margin:0 auto;padding:2.5rem 1rem 5rem}
header{display:flex;justify-content:space-between;align-items:baseline;
  gap:1rem;margin-bottom:3.5rem}
header .title{font-size:1.1rem;text-decoration:none}
header nav a{color:var(--muted);text-decoration:none;font-size:.95rem}
header nav a:hover{color:var(--fg)}
figure{margin:0 0 4.5rem}
figure img{display:block;width:100%;height:auto;background:rgba(128,128,128,.12)}
figcaption{margin-top:.7rem;color:var(--muted);font-size:.9rem}
figcaption p{margin:0 0 .2rem;color:var(--fg)}
h2{font-size:1rem;font-weight:normal;color:var(--muted);margin:3rem 0 .8rem}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:6px}
.grid img{display:block;width:100%;aspect-ratio:1;object-fit:cover;
  background:rgba(128,128,128,.12)}
.pager{display:flex;justify-content:space-between;color:var(--muted);font-size:.95rem}
.pager a{text-decoration:none}
.pager a:hover{color:var(--fg)}
.more{text-align:center;margin-top:1rem}
.empty{color:var(--muted)}
footer{margin-top:5rem;color:var(--muted);font-size:.85rem}
"""


class Photo:
    def __init__(self, slug, when, caption, large, thumb, size):
        self.slug, self.when, self.caption = slug, when, caption
        self.large, self.thumb, self.size = large, thumb, size  # file names in img/

    @property
    def page(self):
        return f"photo/{self.slug}.html"

    @property
    def date_text(self):
        return f"{self.when.day} {self.when:%B %Y}"

    @property
    def alt(self):
        return self.caption.splitlines()[0] if self.caption else ""


def date_taken(path, img):
    """EXIF date taken, else a YYYY-MM-DD filename prefix, else file mtime."""
    try:
        exif = img.getexif()
        raw = exif.get_ifd(0x8769).get(0x9003) or exif.get(0x0132)
        if raw:
            return datetime.strptime(str(raw).strip(), "%Y:%m:%d %H:%M:%S")
    except Exception:
        pass
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", path.stem)
    if m:
        try:
            return datetime(*map(int, m.groups()))
        except ValueError:
            pass
    return datetime.fromtimestamp(path.stat().st_mtime)


def make_slug(stem, used):
    base = re.sub(r"[^a-z0-9]+", "-", stem.lower()).strip("-") or "photo"
    slug, n = base, 2
    while slug in used:
        slug, n = f"{base}-{n}", n + 1
    used.add(slug)
    return slug


def process(path, used):
    with Image.open(path) as im:
        when = date_taken(path, im)  # read before rotating
        im = ImageOps.exif_transpose(im).convert("RGB")
        slug = make_slug(path.stem, used)
        large = im.copy()
        large.thumbnail((LARGE_PX, LARGE_PX), Image.LANCZOS)
        thumb = im.copy()
        thumb.thumbnail((THUMB_PX, THUMB_PX), Image.LANCZOS)
        # Saving without an exif argument drops all metadata, including GPS.
        opts = dict(quality=JPEG_QUALITY, optimize=True, progressive=True)
        large.save(OUT / "img" / f"{slug}.jpg", "JPEG", **opts)
        thumb.save(OUT / "img" / f"{slug}-thumb.jpg", "JPEG", **opts)
    caption_file = path.with_suffix(".txt")
    caption = caption_file.read_text(encoding="utf-8").strip() if caption_file.exists() else ""
    return Photo(slug, when, caption, f"{slug}.jpg", f"{slug}-thumb.jpg", large.size)


def esc(text):
    return html.escape(text, quote=True)


def layout(title, body, root=""):
    full_title = SITE_TITLE if not title else f"{title} · {SITE_TITLE}"
    feed = (f'<link rel="alternate" type="application/rss+xml" title="{esc(SITE_TITLE)}" '
            f'href="{root}feed.xml">' if SITE_URL else "")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(full_title)}</title>
<meta name="description" content="{esc(SITE_DESCRIPTION)}">
{feed}
<link rel="stylesheet" href="{root}style.css">
</head>
<body>
<div class="wrap">
<header>
<a class="title" href="{root}index.html">{esc(SITE_TITLE)}</a>
<nav><a href="{root}archive.html">Archive</a></nav>
</header>
<main>
{body}
</main>
</div>
</body>
</html>
"""


def img_tag(photo, root, lazy=True):
    w, h = photo.size
    loading = ' loading="lazy"' if lazy else ""
    return (f'<img src="{root}img/{photo.large}" width="{w}" height="{h}" '
            f'alt="{esc(photo.alt)}"{loading}>')


def caption_html(photo):
    text = f"<p>{esc(photo.caption).replace(chr(10), '<br>')}</p>" if photo.caption else ""
    return f"<figcaption>{text}{photo.date_text}</figcaption>"


def home_page(photos):
    if not photos:
        return layout("", '<p class="empty">No photos yet. Add some to the photos folder.</p>')
    figures = []
    for i, p in enumerate(photos[:HOME_COUNT]):
        figures.append(
            f'<figure><a href="{p.page}">{img_tag(p, "", lazy=i > 0)}</a>'
            f"{caption_html(p)}</figure>"
        )
    more = ""
    if len(photos) > HOME_COUNT:
        more = '<p class="more"><a href="archive.html">See all photos</a></p>'
    return layout("", "\n".join(figures) + more)


def archive_page(photos):
    if not photos:
        return layout("Archive", '<p class="empty">Nothing here yet.</p>')
    parts, current = [], None
    for p in photos:
        month = f"{p.when:%B %Y}"
        if month != current:
            if current is not None:
                parts.append("</div>")
            parts.append(f"<h2>{month}</h2>\n<div class=\"grid\">")
            current = month
        parts.append(
            f'<a href="{p.page}"><img src="img/{p.thumb}" width="{THUMB_PX}" '
            f'height="{THUMB_PX}" alt="{esc(p.alt)}" loading="lazy"></a>'
        )
    parts.append("</div>")
    return layout("Archive", "\n".join(parts))


def photo_page(photos, i):
    p = photos[i]
    newer = photos[i - 1] if i > 0 else None
    older = photos[i + 1] if i < len(photos) - 1 else None
    nav_new = f'<a href="{newer.slug}.html">Newer</a>' if newer else "<span></span>"
    nav_old = f'<a href="{older.slug}.html">Older</a>' if older else "<span></span>"
    body = (f'<figure>{img_tag(p, "../", lazy=False)}{caption_html(p)}</figure>\n'
            f'<div class="pager">{nav_new}{nav_old}</div>')
    return layout(p.alt or p.date_text, body, root="../")


def feed_xml(photos):
    items = []
    for p in photos[:30]:
        url = f"{SITE_URL}/{p.page}"
        desc = (f'<img src="{SITE_URL}/img/{p.large}" alt="{esc(p.alt)}">'
                f'<p>{esc(p.caption)}</p>')
        items.append(
            f"<item><title>{esc(p.alt or p.date_text)}</title><link>{url}</link>"
            f"<guid>{url}</guid><pubDate>{format_datetime(p.when.astimezone())}</pubDate>"
            f"<description>{esc(desc)}</description></item>"
        )
    return (
        '<?xml version="1.0" encoding="utf-8"?>\n<rss version="2.0"><channel>'
        f"<title>{esc(SITE_TITLE)}</title><link>{SITE_URL}/</link>"
        f"<description>{esc(SITE_DESCRIPTION)}</description>" + "".join(items) +
        "</channel></rss>"
    )


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "img").mkdir(parents=True)
    (OUT / "photo").mkdir()

    used, photos = set(), []
    for path in sorted(SRC.iterdir()):
        if path.suffix.lower() in EXTENSIONS and not path.name.startswith("."):
            try:
                photos.append(process(path, used))
            except Exception as err:
                print(f"Skipping {path.name}: {err}")
    photos.sort(key=lambda p: (p.when, p.slug), reverse=True)  # newest first

    (OUT / "style.css").write_text(CSS.strip(), encoding="utf-8")
    (OUT / "index.html").write_text(home_page(photos), encoding="utf-8")
    (OUT / "archive.html").write_text(archive_page(photos), encoding="utf-8")
    for i, p in enumerate(photos):
        (OUT / p.page).write_text(photo_page(photos, i), encoding="utf-8")
    if SITE_URL:
        (OUT / "feed.xml").write_text(feed_xml(photos), encoding="utf-8")

    print(f"Built {len(photos)} photo(s) into {OUT}")


if __name__ == "__main__":
    main()
