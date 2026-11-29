# Changelog

All notable changes to this project are recorded here, newest first.

## 2026-11-30

### Added (custom domain)
- `site/CNAME` and GitHub Pages custom domain set to `viknash.com`. The domain was first released from the old `viknash/web` Pages site (its `www.viknash.com` setting was cleared; that site is still at https://viknash.github.io/web/). DNS records are documented in the README. After the Cloudflare DNS change, GitHub issued the Let's Encrypt certificate and HTTPS is enforced; https://viknash.com serves the site and http redirects to https.

### Changed (TMNT image)
- AI-upscaled the TMNT: Turtles in Time Re-Shelled card image (Real-ESRGAN x4plus, run locally on CPU) from the 526x789 source crop to 720x1080, blended 50/50 with a sharpened conventional resize to avoid the model's painterly artefacts.

## 2026-11-29

### Changed (project artwork)
- Replaced the box art on the Skull and Bones, Ghost Recon Phantoms, Worms 3D and TMNT Re-Shelled cards with logo-free key art / in-game screenshots, cropped to the card's 2:3 shape. Assassin's Creed (kept as requested) and Chuzzle (no better high-resolution image found) still use box art.

### Removed
- Descriptions on the featured project cards; they now show only title, dates and up to three tags. Cards went back to a 2:3 ratio since they carry less text.

### Changed (About photo)
- Replaced the initials placeholder with a portrait (`site/images/profile.jpg`), cropped to 4:5 and resized to 800x1000 from the 2.5 MB original, with metadata stripped (57 KB).

### Changed (logo)
- Nav and footer logo changed from "VN." to "VIK".

### Added (publication links)
- An external-link icon to the right of each publication title that has a known page: Goodreads (2010 book, supplied by the owner), Amazon (Game Programming Gems 6), and ACM Digital Library (DIMEA '07, Computers in Entertainment 4(2), and the 2005 IE '05 paper). Links come from the LinkedIn export, checked against web search results.
- No verified page was found for four 2005 papers (GDTW, ICT Seminar, Bump-Mapping in JAVA, GPU Normals), so they show no icon.

### Changed (education section, card layout)
- Moved the three education entries out of the timeline into their own **Education** section (with a nav link); the work timeline is now titled "Work Experience".
- Featured project cards are image-first: the cover art fills the card and the text (title, dates, two-line summary, up to three tags) sits in the bottom ~25-30%. The full summary shows on hover or keyboard focus.

### Changed (project images)
- Featured project cards now show cover art, copied from `images/` into `site/images/` with web-friendly names (`.jfif` renamed to `.jpg`; they are standard JPEGs).
- Replaced the Ghost Recon Online and Otherland cards with Worms 3D (GUE Tech, Oct 2013) and Chuzzle (eFlyte, Jul 2007).

### Changed (content from LinkedIn)
- Populated `site/index.html` from the LinkedIn data export (via `scrape_linkedin.py --export`): name, headline, about, six featured titles, skills, 15 positions, 3 education entries and selected publications. Skill bars were replaced by tags because the export has no proficiency data.
- Added a Publications section and nav link.
- Contact buttons link to LinkedIn and GitHub only; no email address or phone number is published.

### Added (tooling)
- `scrape_linkedin.py` (reads a LinkedIn export zip/folder and prints profile JSON). The export and generated JSON live in `data/`, which is git-ignored because they contain personal details.

### Added (LinkedIn export)
- Added local ZIP and CSV export import as an alternative to browser sign-in and CAPTCHA challenges.

### Added (LinkedIn sign-in)
- Added an optional Playwright browser flow for manual LinkedIn sign-in before extracting visible profile details, without persisting the browser session.

### Added (LinkedIn)
- Added a standard-library script to fetch available public LinkedIn profile details as JSON, with explicit errors for blocked requests and warnings for unavailable sections.

### Changed (theme)
- Replaced the green accent with a purple palette (dark: lavender `#a78bfa`; light: violet `#6d28d9`). All colours now come from CSS variables in `site/style.css`.
- Added a dark/light mode button at the top right of the nav. It defaults to the system setting, remembers the choice in `localStorage`, and is applied before first paint to avoid a flash.

### Added (GitHub)
- Public GitHub repo `viknash/viknash.com` and a GitHub Pages workflow that publishes `site/` on every push to `main`.

### Changed
- Replaced the plain resume skeleton with a template modelled on https://rakeshkumar.me/: fixed nav, hero, about with stats, project cards, skill bars, experience/education timeline, contact and footer. Content is placeholders only; no text, photos or links were copied. Styles moved to `site/style.css`, behaviour to `site/script.js`.
- Added a print stylesheet and a no-JS fallback so content shows without scripts.

### Added
- `CHANGELOG.md`, and a rule in `CLAUDE.md` to update the documentation and changelog after every prompt.

## Earlier

- Initial resume site skeleton (`site/index.html`, `main.py` preview server).
