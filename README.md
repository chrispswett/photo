# Photoblog

Drop photos into `photos/`, commit, and the site rebuilds with the newest on top.

## Setup (once)

1. Create a GitHub repository and upload everything in this folder to it (branch `main`).
2. In the repo go to **Settings → Pages** and set **Source** to **GitHub Actions**.
3. Edit the settings at the top of `build.py` (title, description, `SITE_URL` for RSS).
4. The first build runs on your next push, or run it from the **Actions** tab.

Your site will be at `https://<username>.github.io/<repo>/`.

## Posting

Add images to `photos/` (GitHub's **Add file → Upload files** works on desktop and mobile).
The site updates in about a minute.

- **Order** uses the EXIF date taken. Without EXIF, a filename starting `YYYY-MM-DD`
  (e.g. `2026-12-05-harbor.jpg`) is used, then the file's modified date.
- **Captions**: add a text file with the same name, e.g. `harbor.jpg` + `harbor.txt`.
- **Formats**: JPG, PNG, WebP. iPhone HEIC files need converting first
  (or set the camera to "Most Compatible").
- **Privacy**: published copies are re-encoded with all metadata removed, including GPS.
  Your originals in the repo keep theirs, so make the repo private if that matters
  (Pages from private repos needs a paid GitHub plan; otherwise strip metadata before uploading).

## Preview locally

    pip install -r requirements.txt
    python build.py
    python -m http.server -d dist

Then open http://localhost:8000.

## Customising

Colours and type live in the `CSS` string in `build.py`. Sizes and the number of
photos on the front page are the settings at the top.
