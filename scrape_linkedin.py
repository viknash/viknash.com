"""Get LinkedIn profile details as JSON from the web or a data export."""

import argparse
import csv
import io
import json
import sys
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen
from zipfile import BadZipFile, ZipFile


PROFILE_URL = "https://www.linkedin.com/in/viknash/"
VOID_TAGS = {
    "area", "base", "br", "col", "embed", "hr", "img", "input", "link",
    "meta", "param", "source", "track", "wbr",
}


@dataclass
class Element:
    tag: str
    attrs: dict[str, str]
    children: list = field(default_factory=list)

    def descendants(self):
        for child in self.children:
            if isinstance(child, Element):
                yield child
                yield from child.descendants()

    def text(self) -> str:
        parts = []
        for child in self.children:
            if isinstance(child, Element):
                text = child.text()
                if child.tag in {"br", "div", "p", "li"}:
                    text = f" {text} "
                parts.append(text)
            else:
                parts.append(child)
        return " ".join("".join(parts).split())

    def has_class(self, name: str) -> bool:
        return name in self.attrs.get("class", "").split()


class ProfileHTMLParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Element("document", {})
        self.stack = [self.root]

    def handle_starttag(self, tag, attrs):
        node = Element(tag, {key: value or "" for key, value in attrs})
        self.stack[-1].children.append(node)
        if tag not in VOID_TAGS:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID_TAGS:
            self.stack.pop()

    def handle_endtag(self, tag):
        for index in range(len(self.stack) - 1, 0, -1):
            if self.stack[index].tag == tag:
                del self.stack[index:]
                return

    def handle_data(self, data):
        if self.stack[-1].tag not in {"script", "style"}:
            self.stack[-1].children.append(data)


def first_text(root, *, classes=(), tag=None):
    for node in root.descendants():
        if (tag is not None and node.tag == tag) or any(
            node.has_class(name) for name in classes
        ):
            text = node.text()
            if text:
                return text
    return None


def parse_section(root, section_name):
    section = next(
        (
            node for node in root.descendants()
            if node.tag == "section"
            and (
                node.has_class(section_name)
                or node.attrs.get("id") == section_name
                or node.attrs.get("data-section") == section_name
            )
        ),
        None,
    )
    if section is None:
        return None
    if any(node.has_class("blurred-overlay") for node in section.descendants()):
        return None

    entries = []
    for node in section.descendants():
        if node.tag != "li":
            continue
        if any(child.has_class("blur") for child in node.descendants()):
            continue
        title = first_text(
            node, classes=("profile-section-card__title", f"{section_name}-item__title")
        )
        if not title:
            continue
        subtitle = first_text(
            node, classes=("profile-section-card__subtitle", f"{section_name}-item__subtitle")
        )
        entry = {
            "title" if section_name == "experience" else "school": title,
            "organization" if section_name == "experience" else "degree": subtitle,
            "dates": first_text(
                node, classes=("date-range", f"{section_name}-item__duration")
            ),
            "description": first_text(
                node, classes=("profile-section-card__description", f"{section_name}-item__description")
            ),
        }
        entries.append(entry)
    return entries or None


def parse_about(root):
    about = first_text(root, classes=("summary__text",))
    if about:
        return about
    for section in root.descendants():
        if section.tag != "section" or not section.has_class("core-section-container"):
            continue
        if first_text(section, classes=("core-section-container__title",)) != "About":
            continue
        for content in section.descendants():
            if content.has_class("core-section-container__content"):
                for child in content.children:
                    if isinstance(child, Element) and child.tag == "div":
                        text = " ".join(
                            "".join(part for part in child.children if isinstance(part, str)).split()
                        )
                        return text or None
    return None


def parse_location(root):
    location = first_text(root, classes=("top-card__subline-item",))
    if location:
        return location
    for node in root.descendants():
        if node.has_class("profile-info-subheader"):
            return first_text(node, tag="span")
    return None


def parse_profile(html):
    parser = ProfileHTMLParser()
    parser.feed(html)
    root = parser.root
    name = first_text(root, classes=("top-card-layout__title",))
    if not name:
        raise ValueError("No public profile name found; LinkedIn may have returned a login or challenge page.")
    return {
        "profile_url": PROFILE_URL,
        "name": name,
        "headline": first_text(root, classes=("top-card-layout__headline",)),
        "location": parse_location(root),
        "about": parse_about(root),
        "experience": parse_section(root, "experience"),
        "education": parse_section(root, "education"),
    }


def fetch_profile():
    request = Request(PROFILE_URL, headers={"User-Agent": "Mozilla/5.0"})
    with urlopen(request, timeout=20) as response:
        final_url = urlparse(response.geturl())
        if final_url.hostname not in {"www.linkedin.com", "linkedin.com"} or not final_url.path.startswith("/in/"):
            raise ValueError("LinkedIn redirected away from the public profile, possibly to a login or challenge page.")
        charset = response.headers.get_content_charset() or "utf-8"
        return response.read().decode(charset)


def parse_export_csv(data, filename):
    reader = csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline=""), strict=True)
    try:
        if not reader.fieldnames or any(not name.strip() for name in reader.fieldnames):
            raise ValueError(f"{filename} has no valid CSV header.")
        reader.fieldnames = [name.strip() for name in reader.fieldnames]
        columns = {name.casefold() for name in reader.fieldnames}
        if len(columns) != len(reader.fieldnames):
            raise ValueError(f"{filename} has duplicate CSV columns.")
        expected = {
            "Profile.csv": {"first name", "last name", "headline", "summary"},
            "Positions.csv": {"title", "company name"},
            "Education.csv": {"school name", "school"},
        }
        if not columns.intersection(expected[filename]):
            raise ValueError(f"{filename} has no recognized columns.")
        rows = list(reader)
    except csv.Error as exc:
        raise ValueError(f"Could not parse {filename}: {exc}") from exc
    if any(None in row or any(value is None for value in row.values()) for row in rows):
        raise ValueError(f"{filename} contains a row with an unexpected number of columns.")
    return rows


def export_value(row, *names):
    values = {key.casefold(): value.strip() for key, value in row.items()}
    return next((values[name.casefold()] for name in names if values.get(name.casefold())), None)


def export_dates(row):
    start = export_value(row, "Started On", "Start Date")
    end = export_value(row, "Finished On", "End Date")
    return " - ".join(value for value in (start, end) if value) or None


def parse_export(path):
    path = Path(path)
    filenames = ("Profile.csv", "Positions.csv", "Education.csv")
    files = {}
    if path.is_dir():
        for filename in filenames:
            file = path / filename
            if file.is_file():
                files[filename] = file.read_bytes()
    else:
        try:
            with ZipFile(path) as archive:
                for member in archive.infolist():
                    if member.is_dir():
                        continue
                    for filename in filenames:
                        if PurePosixPath(member.filename).name.casefold() == filename.casefold():
                            if filename in files:
                                raise ValueError(f"The archive contains multiple copies of {filename}.")
                            files[filename] = archive.read(member)
        except BadZipFile as exc:
            raise ValueError("The export must be a LinkedIn ZIP archive or an extracted directory.") from exc
    if not files:
        raise ValueError("No Profile.csv, Positions.csv, or Education.csv found in the export.")
    rows = {name: parse_export_csv(data, name) for name, data in files.items()}
    profile_rows = rows.get("Profile.csv", [])
    if len(profile_rows) > 1:
        raise ValueError("Profile.csv contains more than one profile.")
    profile = profile_rows[0] if profile_rows else {}
    name = " ".join(
        value for value in (export_value(profile, "First Name"), export_value(profile, "Last Name")) if value
    ) or None

    def entries(filename, education=False):
        if filename not in rows:
            return None
        result = []
        for row in rows[filename]:
            if education:
                details = {
                    "school": export_value(row, "School Name", "School"),
                    "degree": export_value(row, "Degree Name", "Degree"),
                    "description": export_value(row, "Notes", "Description"),
                }
            else:
                details = {
                    "title": export_value(row, "Title"),
                    "organization": export_value(row, "Company Name"),
                    "description": export_value(row, "Description"),
                }
            result.append({
                **details,
                "dates": export_dates(row),
                "source_fields": row,
            })
        return result

    return {
        "profile_url": export_value(profile, "Public Profile URL"),
        "name": name,
        "headline": export_value(profile, "Headline"),
        "location": export_value(profile, "Geo Location", "Location"),
        "about": export_value(profile, "Summary"),
        "experience": entries("Positions.csv"),
        "education": entries("Education.csv", education=True),
        "missing_export_files": [filename for filename in filenames if filename not in files],
    }


def parse_signed_in_profile(page):
    profile = page.evaluate("""() => {
        const main = document.querySelector('main');
        if (!main) return null;
        const text = node => node ? node.innerText.trim().replace(/\\s+/g, ' ') : null;
        const heading = main.querySelector('h1');
        const top = heading && heading.closest('section');
        const section = name => {
            const anchor = main.querySelector(`[id="${name}"]`);
            return anchor && (anchor.closest('section') || (anchor.tagName === 'SECTION' ? anchor : null));
        };
        const visibleTexts = node => {
            const spans = [...node.querySelectorAll('span[aria-hidden="true"]')]
                .filter(span => !span.querySelector('span[aria-hidden="true"]'));
            return spans.map(text).filter(Boolean);
        };
        const entries = name => {
            const container = section(name);
            if (!container) return null;
            const items = [...container.querySelectorAll('li')].filter(item => {
                const parentItem = item.parentElement.closest('li');
                return !parentItem || !container.contains(parentItem);
            });
            const results = items.map(item => {
                const details = visibleTexts(item);
                return details.length ? {details} : null;
            }).filter(Boolean);
            return results.length ? results : null;
        };
        const aboutSection = section('about');
        const aboutTexts = aboutSection
            ? [...aboutSection.querySelectorAll('span[aria-hidden="true"]')]
                .filter(span => !span.closest('h2, h3, button') && !span.querySelector('span[aria-hidden="true"]'))
                .map(text).filter(Boolean)
            : [];
        return {
            name: text(heading),
            headline: text(top && top.querySelector('.text-body-medium.break-words')),
            location: text(top && top.querySelector('.text-body-small.inline.t-black--light.break-words')),
            about: aboutTexts.length ? aboutTexts.join(' ') : null,
            experience: entries('experience'),
            education: entries('education'),
            truncated_sections: ['experience', 'education'].filter(name => {
                const container = section(name);
                return container && container.querySelector(`a[href*="/details/${name}"]`);
            })
        };
    }""")
    if not profile or not profile["name"]:
        raise ValueError("Could not find the signed-in profile; LinkedIn may have changed its page or require sign-in.")
    profile["profile_url"] = PROFILE_URL
    return profile


def fetch_signed_in_profile():
    try:
        from playwright.sync_api import Error as PlaywrightError, sync_playwright
    except ImportError as exc:
        raise RuntimeError("Playwright is required for --login; run ./setup.sh and activate .venv.") from exc

    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=False)
            try:
                context = browser.new_context()
                page = context.new_page()
                page.goto("https://www.linkedin.com/login", wait_until="domcontentloaded")
                print("Sign in in the browser, complete any verification, then press Enter here.", file=sys.stderr)
                try:
                    input()
                except EOFError as exc:
                    raise RuntimeError("Interactive stdin is required to confirm sign-in.") from exc
                page.wait_for_selector("#global-nav, .global-nav", state="attached", timeout=10000)
                page.goto(PROFILE_URL, wait_until="domcontentloaded")
                page.wait_for_selector("main h1", state="visible", timeout=30000)
                if urlparse(page.url).path.rstrip("/") != "/in/viknash":
                    raise ValueError("LinkedIn redirected away from the requested signed-in profile.")
                expand_about = page.locator("#about").locator("xpath=ancestor::section[1]").locator(
                    "button.inline-show-more-text__button"
                )
                if expand_about.count() and expand_about.first.is_visible():
                    expand_about.first.click()
                return parse_signed_in_profile(page)
            finally:
                browser.close()
    except PlaywrightError as exc:
        raise RuntimeError(
            "Browser sign-in or profile loading failed. Check your graphical display, "
            f"complete sign-in, and ensure Playwright's Chromium is installed: {exc.message.splitlines()[0]}"
        ) from exc


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--login", action="store_true", help="sign in manually in a visible Playwright browser")
    mode.add_argument("--export", metavar="PATH", help="read a LinkedIn ZIP export or extracted directory")
    args = parser.parse_args(argv)
    try:
        if args.export:
            profile = parse_export(args.export)
        elif args.login:
            profile = fetch_signed_in_profile()
        else:
            profile = parse_profile(fetch_profile())
    except HTTPError as exc:
        print(f"LinkedIn returned HTTP {exc.code}; the public profile could not be fetched.", file=sys.stderr)
        return 1
    except (URLError, TimeoutError, UnicodeError, LookupError, ValueError, OSError, RuntimeError) as exc:
        print(f"Could not retrieve or parse the LinkedIn profile: {exc}", file=sys.stderr)
        return 1

    truncated = profile.pop("truncated_sections", [])
    if truncated:
        print(
            f"Warning: the profile may show only some entries for: {', '.join(truncated)}.",
            file=sys.stderr,
        )
    missing_files = profile.pop("missing_export_files", [])
    if missing_files:
        print(f"Warning: export does not contain: {', '.join(missing_files)}.", file=sys.stderr)
    if args.export and not profile["name"]:
        print("Warning: the export does not contain a recognized profile name.", file=sys.stderr)
    missing = [section for section in ("experience", "education") if profile[section] is None]
    if missing:
        print(
            f"Warning: could not find or parse sections: {', '.join(missing)}.",
            file=sys.stderr,
        )
    print(json.dumps(profile, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
