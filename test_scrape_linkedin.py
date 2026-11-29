import contextlib
import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from zipfile import ZipFile

import scrape_linkedin


PROFILE_HTML = """
<html><body>
<h1 class="top-card-layout__title">Example Person</h1>
<h2 class="top-card-layout__headline">Engineer</h2>
<span class="top-card__subline-item">Singapore</span>
<section class="summary"><p class="summary__text">Hello <b>world</b>.</p></section>
<section class="experience"><ul>
  <li><div class="profile-section-card">
    <h3 class="profile-section-card__title">Developer</h3>
    <h4 class="profile-section-card__subtitle">Example Co</h4>
    <span class="date-range">2020 - Present</span>
    <p class="profile-section-card__description">Builds things.</p>
  </div></li>
</ul></section>
<section id="education"><ul>
  <li><h3 class="profile-section-card__title">Example University</h3>
    <h4 class="profile-section-card__subtitle">Computer Science</h4>
    <span class="date-range">2016 - 2020</span>
  </li>
</ul></section>
</body></html>
"""


class ProfileScraperTests(unittest.TestCase):
    def test_extracts_public_profile_and_sections(self):
        profile = scrape_linkedin.parse_profile(PROFILE_HTML)
        self.assertEqual(profile["name"], "Example Person")
        self.assertEqual(profile["headline"], "Engineer")
        self.assertEqual(profile["location"], "Singapore")
        self.assertEqual(profile["about"], "Hello world.")
        self.assertEqual(profile["experience"], [{
            "title": "Developer", "organization": "Example Co",
            "dates": "2020 - Present", "description": "Builds things.",
        }])
        self.assertEqual(profile["education"], [{
            "school": "Example University", "degree": "Computer Science",
            "dates": "2016 - 2020", "description": None,
        }])

    def test_unavailable_sections_are_not_mistaken_for_empty_lists(self):
        html = '<h1 class="top-card-layout__title">Example Person</h1><section class="experience"></section>'
        with patch.object(scrape_linkedin, "fetch_profile", return_value=html):
            stdout, stderr = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                result = scrape_linkedin.main([])
        self.assertEqual(result, 0)
        self.assertIsNone(json.loads(stdout.getvalue())["experience"])
        self.assertIsNone(json.loads(stdout.getvalue())["education"])
        self.assertIn("experience, education", stderr.getvalue())

    def test_current_public_layout_excludes_sign_in_and_blurred_content(self):
        html = """
        <h1 class="top-card-layout__title">Example Person</h1>
        <div class="profile-info-subheader">
          <span>Singapore</span><button>Contact Info</button>
          <div class="contextual-sign-in-modal">Sign in</div>
        </div>
        <section class="core-section-container">
          <h2 class="core-section-container__title">About</h2>
          <div class="core-section-container__content">
            <div>Visible introduction… <div class="sign-in-modal">Sign in to see more</div></div>
          </div>
        </section>
        <section class="core-section-container">
          <h2 class="core-section-container__title">Experience &amp; Education</h2>
          <div class="blurred-overlay experience-education__list">
            <li><h3>Gated content</h3></li>
          </div>
        </section>
        """
        profile = scrape_linkedin.parse_profile(html)
        self.assertEqual(profile["location"], "Singapore")
        self.assertEqual(profile["about"], "Visible introduction…")
        self.assertIsNone(profile["experience"])
        self.assertIsNone(profile["education"])

    def test_challenge_page_fails(self):
        with self.assertRaisesRegex(ValueError, "login or challenge"):
            scrape_linkedin.parse_profile("<html><h1>Sign in</h1></html>")

    def test_blurred_section_is_not_extracted(self):
        html = """
        <h1 class="top-card-layout__title">Example Person</h1>
        <section class="experience"><div class="blurred-overlay"><ul>
          <li><h3 class="profile-section-card__title">Gated content</h3></li>
        </ul></div></section>
        """
        self.assertIsNone(scrape_linkedin.parse_profile(html)["experience"])

    def test_http_block_returns_error_without_json(self):
        error = HTTPError(scrape_linkedin.PROFILE_URL, 999, "blocked", {}, None)
        with patch.object(scrape_linkedin, "fetch_profile", side_effect=error):
            stdout, stderr = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                result = scrape_linkedin.main([])
        self.assertEqual(result, 1)
        self.assertEqual(stdout.getvalue(), "")
        self.assertIn("HTTP 999", stderr.getvalue())


class ExportTests(unittest.TestCase):
    def test_imports_nested_zip_and_preserves_multiline_fields(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "export.zip"
            with ZipFile(path, "w") as archive:
                archive.writestr(
                    "data/Profile.csv",
                    "\ufeffFirst Name,Last Name,Headline,Geo Location,Summary\n"
                    'Example,Person,Engineer,Singapore,"First line\nSecond line"\n',
                )
                archive.writestr(
                    "data/Positions.csv",
                    'Company Name,Title,Started On,Finished On,Description\n'
                    'Example Co,Developer,Jan 2020,,"Built, tested"\n',
                )
                archive.writestr(
                    "data/Education.csv",
                    "School Name,Degree Name,Start Date,End Date,Notes,Activities\n"
                    "Example University,BSc,2016,2020,Studies,Club\n",
                )
            result = scrape_linkedin.parse_export(path)
        self.assertEqual(result["name"], "Example Person")
        self.assertEqual(result["about"], "First line\nSecond line")
        self.assertEqual(result["experience"][0]["organization"], "Example Co")
        self.assertEqual(result["experience"][0]["dates"], "Jan 2020")
        self.assertEqual(result["experience"][0]["description"], "Built, tested")
        self.assertEqual(result["education"][0]["school"], "Example University")
        self.assertEqual(result["education"][0]["degree"], "BSc")
        self.assertEqual(result["education"][0]["dates"], "2016 - 2020")
        self.assertEqual(result["education"][0]["source_fields"]["Activities"], "Club")
        self.assertEqual(result["missing_export_files"], [])

    def test_partial_extracted_directory_reports_missing_and_empty_sections(self):
        with tempfile.TemporaryDirectory() as directory:
            Path(directory, "Positions.csv").write_text("Company Name,Title\n", encoding="utf-8")
            stdout, stderr = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                result = scrape_linkedin.main(["--export", directory])
        self.assertEqual(result, 0)
        self.assertEqual(json.loads(stdout.getvalue())["experience"], [])
        self.assertIsNone(json.loads(stdout.getvalue())["education"])
        self.assertIn("Profile.csv, Education.csv", stderr.getvalue())

    def test_invalid_export_and_ambiguous_zip_fail(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ValueError, "No Profile.csv"):
                scrape_linkedin.parse_export(directory)
            path = Path(directory) / "export.zip"
            with ZipFile(path, "w") as archive:
                archive.writestr("a/Profile.csv", "First Name\nExample\n")
                archive.writestr("b/Profile.csv", "First Name\nOther\n")
            with self.assertRaisesRegex(ValueError, "multiple copies"):
                scrape_linkedin.parse_export(path)
        with self.assertRaisesRegex(ValueError, "unexpected number"):
            scrape_linkedin.parse_export_csv(b"Title,Company Name\nDeveloper\n", "Positions.csv")
        with self.assertRaisesRegex(ValueError, "no recognized columns"):
            scrape_linkedin.parse_export_csv(b"Unrelated\nvalue\n", "Education.csv")


@unittest.skipUnless(importlib.util.find_spec("playwright"), "Playwright is not installed")
class SignedInProfileTests(unittest.TestCase):
    def test_extracts_visible_cards_and_detects_show_all(self):
        from playwright.sync_api import sync_playwright

        html = """
        <main>
          <section><h1>Example Person</h1>
            <div class="text-body-medium break-words">Engineer</div>
            <span class="text-body-small inline t-black--light break-words">Singapore</span>
          </section>
          <section><div id="about"></div>
            <h2><span aria-hidden="true">About</span></h2>
            <span aria-hidden="true">Introduction</span>
          </section>
          <section><div id="experience"></div><ul>
            <li><span aria-hidden="true">Developer</span><span aria-hidden="true">Example Co</span>
              <span class="visually-hidden">Duplicate accessible text</span>
              <ul><li><span aria-hidden="true">2020 - Present</span></li></ul>
            </li></ul>
            <a href="/in/viknash/details/experience/">Show all experiences</a>
          </section>
          <section><div id="education"></div><ul>
            <li><span aria-hidden="true">Example University</span></li>
          </ul></section>
        </main>
        """
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            try:
                page = browser.new_page()
                page.set_content(html)
                profile = scrape_linkedin.parse_signed_in_profile(page)
            finally:
                browser.close()
        self.assertEqual(profile["name"], "Example Person")
        self.assertEqual(profile["headline"], "Engineer")
        self.assertEqual(profile["location"], "Singapore")
        self.assertEqual(profile["about"], "Introduction")
        self.assertEqual(profile["experience"], [{"details": ["Developer", "Example Co", "2020 - Present"]}])
        self.assertEqual(profile["education"], [{"details": ["Example University"]}])
        self.assertEqual(profile["truncated_sections"], ["experience"])


if __name__ == "__main__":
    unittest.main()
