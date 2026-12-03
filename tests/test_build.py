"""Behavior checks for publishing real files and selecting the correct terms."""

import json
import re
import shutil
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET
from html.parser import HTMLParser
from urllib.parse import urlsplit

from builder.build import CatalogError, build, discover, load_catalog, render_card


SOURCE = Path(__file__).resolve().parents[1]


class CatalogTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.project = Path(self.temporary.name)
        self.data = {
            "site": {
                "title": "KFUPM CS Syllabi", "description": "Test collection",
                "url": "https://syllabi.muaath.dev", "current_term": "261",
                "telegram_url": "https://t.me/Muaath_5",
            },
            "courses": [{"department": "ICS", "number": "344", "title": "Information Security"}],
        }
        self.write_catalog()
        (self.project / "syllabi").mkdir()
        shutil.copytree(SOURCE / "templates", self.project / "templates")
        shutil.copytree(SOURCE / "assets", self.project / "assets")

    def write_catalog(self):
        (self.project / "courses.json").write_text(json.dumps(self.data), encoding="utf-8")

    def pdf(self, term, filename, contents=b"%PDF-1.4\n% temporary test document\n%%EOF\n"):
        folder = self.project / "syllabi" / term
        folder.mkdir(exist_ok=True)
        path = folder / filename
        path.write_bytes(contents)
        return path

    def course(self):
        _, courses = load_catalog(self.project)
        discover(self.project, courses)
        return courses[0]

    def test_empty_catalog_has_disabled_button_without_download_link(self):
        result = build(self.project)
        self.assertEqual(result["documents"], 0)
        page = (self.project / "root/index.html").read_text()
        self.assertIn("[Coming Soon]", page)
        self.assertIn('type="button" disabled', page)
        self.assertNotIn('href="syllabi/', page)

    def test_latest_lecture_and_lab_are_chosen_independently(self):
        self.pdf("253", "ics_344.pdf")
        self.pdf("261", "ics_344.pdf")
        self.pdf("252", "ics_344_lab.pdf")
        course = self.course()
        self.assertEqual(course["terms"], ["261", "253", "252"])
        card = render_card(course)
        latest_panel = card.split('data-term-panel="latest">', 1)[1].split('</div>', 1)[0]
        self.assertIn('href="syllabi/261/ics_344.pdf"', latest_panel)
        self.assertIn('href="syllabi/252/ics_344_lab.pdf"', latest_panel)
        self.assertIn('>Lab (252)</span>', latest_panel)
        self.assertNotIn('[T261]', card)
        self.assertLess(latest_panel.index('ics_344_lab.pdf'), latest_panel.index('ics_344.pdf'))
        self.assertIn('<select', card)

    def test_term_selection_never_labels_an_older_file_as_a_newer_term(self):
        self.pdf("261", "ics_344.pdf")
        self.pdf("252", "ics_344_lab.pdf")
        card = render_card(self.course())
        panel = card.split('data-term-panel="261" hidden>', 1)[1].split('</div>', 1)[0]
        self.assertIn('href="syllabi/261/ics_344.pdf"', panel)
        self.assertIn('Lab</span>', panel)
        self.assertIn('unavailable', panel)
        self.assertNotIn('252', panel)
        self.assertIn('<noscript><details', card)

    def test_lab_only_course_is_available(self):
        self.pdf("261", "ics_344_lab.pdf")
        course = self.course()
        self.assertEqual(course["latest_term"], "261")
        card = render_card(course)
        self.assertIn('href="syllabi/261/ics_344_lab.pdf"', card)
        self.assertIn('type="button" disabled', card)
        self.assertNotIn('[Coming Soon]', card)

    def test_future_departments_need_only_metadata_and_pdfs(self):
        self.data["courses"].append({"department": "SWE", "number": "316", "title": "Editable title"})
        self.write_catalog()
        self.pdf("261", "swe_316.pdf")
        build(self.project)
        page = (self.project / "root/index.html").read_text()
        self.assertIn('id="department"', page)
        self.assertIn('href="syllabi/261/swe_316.pdf"', page)

    def test_invalid_input_does_not_replace_previous_output(self):
        build(self.project)
        original = (self.project / "root/index.html").read_bytes()
        self.pdf("261", "swe_316.pdf")
        with self.assertRaisesRegex(CatalogError, 'add SWE316'):
            build(self.project)
        self.assertEqual((self.project / "root/index.html").read_bytes(), original)

    def test_invalid_term_is_rejected(self):
        self.pdf("264", "ics_344.pdf")
        with self.assertRaisesRegex(CatalogError, 'Invalid term'):
            build(self.project)

    def test_wrong_filename_case_is_rejected(self):
        self.pdf("261", "ICS_344.pdf")
        with self.assertRaisesRegex(CatalogError, 'Invalid filename'):
            build(self.project)

    def test_renamed_non_pdf_is_rejected(self):
        self.pdf("261", "ics_344.pdf", b"This is not a PDF")
        with self.assertRaisesRegex(CatalogError, 'Not a PDF'):
            build(self.project)

    def test_duplicate_course_is_rejected(self):
        self.data["courses"].append(self.data["courses"][0])
        self.write_catalog()
        with self.assertRaisesRegex(CatalogError, 'Duplicate course'):
            build(self.project)

    def test_pdf_bytes_and_paths_are_preserved_and_removed_files_disappear(self):
        source = self.pdf("261", "ics_344.pdf")
        build(self.project)
        copied = self.project / "root/syllabi/261/ics_344.pdf"
        self.assertEqual(source.read_bytes(), copied.read_bytes())
        manifest = json.loads((self.project / "root/data/catalog.json").read_text())
        self.assertEqual(manifest["courses"][0]["documents"][0]["path"], 'syllabi/261/ics_344.pdf')
        source.unlink()
        build(self.project)
        self.assertFalse(copied.exists())

    def test_html_in_editable_titles_is_escaped(self):
        self.data["courses"][0]["title"] = '<script>alert("x")</script> & Security'
        self.write_catalog()
        page = render_card(self.course())
        self.assertNotIn('<script>', page)
        self.assertIn('&lt;script&gt;', page)

    def test_descriptions_survive_build_and_escape_html(self):
        self.data['courses'][0]['description'] = 'Cryptography & <b>secure coding</b>'
        self.data['courses'][0]['source_url'] = 'https://bulletin.kfupm.edu.sa/course-detail?course_code=ICS344'
        self.write_catalog()
        build(self.project)
        page = (self.project / 'root/index.html').read_text()
        self.assertIn('Cryptography &amp; &lt;b&gt;secure coding&lt;/b&gt;', page)
        manifest = json.loads((self.project / 'root/data/catalog.json').read_text())
        self.assertEqual(manifest['courses'][0]['description'], self.data['courses'][0]['description'])

    def test_executable_source_urls_are_rejected(self):
        self.data['courses'][0]['source_url'] = 'javascript:alert(1)'
        self.write_catalog()
        with self.assertRaisesRegex(CatalogError, 'HTTPS URL'):
            build(self.project)

    def test_course_pages_keep_relative_assets_and_pdf_links(self):
        self.pdf('261', 'ics_344.pdf')
        build(self.project)
        home = (self.project / 'root/index.html').read_text()
        detail = (self.project / 'root/courses/ics344/index.html').read_text()
        self.assertIn('href="courses/ics344/"', home)
        self.assertIn('href="../../assets/style.css"', detail)
        self.assertIn('src="../../assets/kfupm-logo-green.png"', detail)
        self.assertIn('href="../../syllabi/261/ics_344.pdf"', detail)
        self.assertIn('href="https://syllabi.muaath.dev/courses/ics344/"', detail)
        self.assertIn('ICS344 Information Security Syllabus', detail)

    def test_sitemap_uses_the_configured_base_path(self):
        self.data['site']['url'] = 'https://example.org/kfupm_syllabi'
        self.write_catalog()
        self.pdf('261', 'ics_344.pdf')
        build(self.project)
        sitemap = ET.parse(self.project / 'root/sitemap.xml')
        urls = [node.text for node in sitemap.findall('.//{*}loc')]
        self.assertEqual(urls, [
            'https://example.org/kfupm_syllabi/',
            'https://example.org/kfupm_syllabi/courses/ics344/',
            'https://example.org/kfupm_syllabi/syllabi/261/ics_344.pdf'])
        self.assertIn('Sitemap: https://example.org/kfupm_syllabi/sitemap.xml',
                      (self.project / 'root/robots.txt').read_text())

    def test_analytics_is_opt_in_and_injected_once_on_each_page(self):
        build(self.project)
        home = self.project / 'root/index.html'
        self.assertNotIn('googletagmanager.com', home.read_text())
        self.data['site']['google_analytics_id'] = 'G-TEST123456'
        self.data['site']['google_site_verification'] = 'example-verification-token'
        self.write_catalog()
        build(self.project)
        for page in (self.project / 'root').rglob('*.html'):
            content = page.read_text()
            self.assertEqual(content.count('googletagmanager.com/gtag/js?id=G-TEST123456'), 1)
            self.assertEqual(content.count("gtag('config', 'G-TEST123456')"), 1)
            self.assertIn('content="example-verification-token"', content)

    def test_analytics_id_cannot_inject_markup(self):
        self.data['site']['google_analytics_id'] = "G-TEST'></script>"
        self.write_catalog()
        with self.assertRaisesRegex(CatalogError, 'measurement ID'):
            build(self.project)

    def test_jsonld_safely_encodes_editable_site_text(self):
        value = '</script><img src=x onerror=alert(1)>'
        self.data['site']['title'] = value
        self.write_catalog()
        build(self.project)
        home = (self.project / 'root/index.html').read_text()
        self.assertNotIn(value, home)
        structured = re.search(r'<script type="application/ld\+json">(.*?)</script>', home, re.S)
        graph = json.loads(structured[1])['@graph']
        self.assertEqual(graph[0]['name'], value)
        self.assertEqual(graph[1]['@type'], 'CollectionPage')

    def test_canonical_base_does_not_accept_queries(self):
        self.data['site']['url'] = 'https://example.org/?tracker=1'
        self.write_catalog()
        with self.assertRaisesRegex(CatalogError, 'query or fragment'):
            build(self.project)

    def test_generated_pages_and_styles_reference_existing_local_assets(self):
        class AssetParser(HTMLParser):
            def __init__(self):
                super().__init__()
                self.references = []

            def handle_starttag(self, tag, attrs):
                values = dict(attrs)
                if tag in {'img', 'script'} and values.get('src'):
                    self.references.append(values['src'])
                if tag == 'link' and values.get('rel') in {'stylesheet', 'icon', 'preload'}:
                    self.references.append(values['href'])
                if tag == 'meta' and values.get('property') == 'og:image':
                    self.references.append(values['content'])

        self.pdf('261', 'ics_344.pdf')
        build(self.project)
        root = self.project / 'root'
        site_base = self.data['site']['url'].rstrip('/') + '/'
        for page in root.rglob('*.html'):
            parser = AssetParser()
            parser.feed(page.read_text())
            for reference in parser.references:
                if reference.startswith(site_base):
                    asset = root / reference[len(site_base):]
                elif not urlsplit(reference).scheme:
                    asset = page.parent / reference
                else:
                    continue
                self.assertTrue(asset.is_file(), f'Missing asset in {page.name}: {reference}')
        for style in (root / 'assets').rglob('*.css'):
            for match in re.finditer(r'url\(["\']?([^\)"\']+)', style.read_text()):
                reference = match[1]
                if urlsplit(reference).scheme or reference.startswith('#'):
                    continue
                self.assertTrue((style.parent / reference).is_file(), f'Missing CSS asset: {reference}')

    def test_symlinked_pdf_is_rejected(self):
        target = self.project / "private.pdf"
        target.write_bytes(b"%PDF-1.4\n")
        folder = self.project / "syllabi/261"
        folder.mkdir()
        (folder / "ics_344.pdf").symlink_to(target)
        with self.assertRaisesRegex(CatalogError, 'Expected a PDF file'):
            build(self.project)


if __name__ == "__main__":
    unittest.main()
