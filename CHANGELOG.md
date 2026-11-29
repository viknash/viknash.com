# Changelog

All notable changes to this project are recorded here, newest first.

## 2026-11-29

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
