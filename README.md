# viknash.com

Personal resume website for viknash.com: a single static page (HTML, CSS and a little JS), no build step and no external requests. The layout and styling are modelled on https://rakeshkumar.me/ (structure and CSS/JS only; none of its content or images).

| Path | What it is |
|---|---|
| `site/index.html` | The page: nav, hero, about, projects, skills, experience, contact. Edit the `[placeholders]`. |
| `site/style.css` | Styles (purple dark/light themes via CSS variables, responsive, print layout). |
| `site/script.js` | Mobile menu, scroll reveal, skill-bar animation, active nav link. |
| `main.py` | Local preview server. |
| `scrape_linkedin.py` | Fetches available public LinkedIn profile details as JSON. |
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

The page has a purple theme with a dark/light toggle (top right; follows the system setting until you choose, then remembers it), adapts to phones, and has a print stylesheet that hides the navigation (use the browser's Print / Save as PDF for a PDF resume).

## LinkedIn profile data

```bash
python scrape_linkedin.py
python scrape_linkedin.py > /path/outside/the/repo/profile.json
```

The script fetches the public profile at `https://www.linkedin.com/in/viknash/` and prints JSON with the name, headline, location, about, experience and education when available. It uses only Python's standard library and does not sign in or use credentials. Missing or unrecognized sections are `null` and produce a warning on stderr; they do not necessarily mean there are no entries. LinkedIn can block automated requests (including HTTP 999), require sign-in, limit public visibility or change its markup; in those cases the script may fail or omit fields. For example, the current public page gates the combined experience and education section and may truncate the about text. Review the output before using it, and keep personal data outside the repository.

## Publishing

`site/` is the folder to deploy. The public repo is https://github.com/viknash/viknash.com (remote `github`); pushing to `main` runs `.github/workflows/pages.yml`, which publishes `site/` to GitHub Pages. GitLab (`origin`) stays the private working copy.
