# viknash.com

Personal resume website for viknash.com: a single static page (HTML, CSS and a little JS), no build step and no external requests. The layout and styling are modelled on https://rakeshkumar.me/ (structure and CSS/JS only; none of its content or images).

| Path | What it is |
|---|---|
| `site/index.html` | The page: nav, hero, about, projects, skills, experience, contact. Edit the `[placeholders]`. |
| `site/style.css` | Styles (purple dark/light themes via CSS variables, responsive, print layout). |
| `site/images/` | Artwork for the featured project cards and the About portrait. Skull and Bones and Ghost Recon Phantoms use official art from their Steam store pages; Worms 3D and TMNT Re-Shelled use official screenshots listed on IGDB; Assassin's Creed and Chuzzle use box art. All are cropped to 2:3. |
| `site/script.js` | Mobile menu, scroll reveal, skill-bar animation, active nav link. |
| `main.py` | Local preview server. |
| `scrape_linkedin.py` | Turns a LinkedIn data export into JSON: `python scrape_linkedin.py --export data/<export>.zip > data/profile.json`. |
| `data/` | Git-ignored: the raw LinkedIn export and `profile.json` (personal data, never committed). |
| `scrape_linkedin.py` | Fetches LinkedIn profile details as JSON, publicly or after interactive sign-in. |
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

To avoid browser automation, request your data in LinkedIn: **Settings & Privacy > Data Privacy > Download your data**. Select Profile, Positions and Education (or the full archive), request it and download the ZIP when LinkedIn emails you. See [LinkedIn's instructions](https://www.linkedin.com/help/linkedin/answer/a1339364). Keep the ZIP and its contents outside this repository; they may contain sensitive information.

```bash
python3 scrape_linkedin.py --export /path/to/linkedin-export.zip > /path/outside/the/repo/profile.json
```

`--export` also accepts an extracted directory containing `Profile.csv`, `Positions.csv` and `Education.csv`. It runs locally without signing in or making network requests. Missing files are reported and their sections are `null`; an empty CSV section is `[]`. Experience and education entries include their original CSV columns in `source_fields`, so fields that do not map to the common JSON keys are retained. The export may not contain the profile URL or every field shown on LinkedIn.

Alternatively, fetch the public profile:

```bash
python scrape_linkedin.py
python scrape_linkedin.py > /path/outside/the/repo/profile.json
```

The default mode fetches the public profile at `https://www.linkedin.com/in/viknash/` using only Python's standard library. To sign in first, run the following from an interactive terminal on a graphical desktop or with working X11 forwarding:

```bash
source .venv/bin/activate
python scrape_linkedin.py --login > /path/outside/the/repo/profile.json
```

Sign in and complete any verification in the browser, then press Enter in the terminal. The browser uses a temporary session and closes after scraping; the script does not export credentials, cookies or browser profiles. Playwright normally removes its temporary browser files on exit. The signed-in mode requires Playwright and its Chromium browser (installed by `./setup.sh`). Its experience and education entries contain a `details` array of visible text from each card; grouped positions stay grouped. It reads the profile page, not the separate "show all" pages, and warns if entries may be omitted.

Both modes print JSON with the name, headline, location, about, experience and education when available. Missing or unrecognized sections are `null` and produce a warning on stderr; they do not necessarily mean there are no entries. LinkedIn can block automated requests (including HTTP 999), require sign-in, limit visibility or change its markup; in those cases the script may fail or omit fields. Review the output before using it, and keep personal data outside the repository.

## Publishing

`site/` is the folder to deploy. The public repo is https://github.com/viknash/viknash.com (remote `github`); pushing to `main` runs `.github/workflows/pages.yml`, which publishes `site/` to GitHub Pages. GitLab (`origin`) stays the private working copy.

### Custom domain (viknash.com)

`site/CNAME` and the repo's Pages setting point GitHub Pages at `viknash.com` (the old `viknash/web` site no longer uses the domain). DNS is on Cloudflare: four A records for `@` (`185.199.108.153`, `185.199.109.153`, `185.199.110.153`, `185.199.111.153`) and a CNAME `www` -> `viknash.github.io`, set to DNS only until GitHub has issued the HTTPS certificate. If you later proxy them (orange cloud), set Cloudflare SSL/TLS to **Full**, not Flexible. Remove the old redirect of the apex to hobbiz.com.
