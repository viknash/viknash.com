# viknash.com

Personal resume website for viknash.com: a single static page, no build step and no external requests.

| Path | What it is |
|---|---|
| `site/index.html` | The whole site (HTML + inline CSS). Edit the `[placeholders]`. |
| `main.py` | Local preview server. |
| `CHANGELOG.md` | Record of changes, updated with every change. |

## Setup

```bash
./setup.sh                    # creates .venv, installs requirements.txt and Playwright's Chromium, creates a blank .env
source .venv/bin/activate
```

## Preview

```bash
python main.py                # http://127.0.0.1:8000/
```

The page follows the system light/dark setting, adapts to phones, and prints on one page (use the browser's Print / Save as PDF for a PDF resume).

## Publishing

`site/` is the folder to deploy (GitLab Pages, Cloudflare Pages, or any static host). No hosting is configured yet.
