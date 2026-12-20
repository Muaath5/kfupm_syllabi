import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'builder'))
import mdlite  # noqa: E402
import seo  # noqa: E402

SPEC = importlib.util.spec_from_file_location('build', ROOT/'builder/build.py')
build = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(build)
SITE = json.loads((ROOT/'data/site.json').read_text(encoding='utf-8'))['url'].rstrip('/') + '/'


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.title = ''
        self.description = ''
        self.canonical = ''
        self.robots = ''
        self.h1 = 0
        self.images = []
        self.json_ld = []
        self.crumbs = []
        self.refresh = False
        self._capture = None
        self._in_crumbs = False

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == 'title':
            self._capture = 'title'
        elif tag == 'meta' and values.get('name') == 'description':
            self.description = values.get('content', '')
        elif tag == 'meta' and values.get('name') == 'robots':
            self.robots = values.get('content', '')
        elif tag == 'meta' and values.get('http-equiv') == 'refresh':
            self.refresh = True
        elif tag == 'link' and values.get('rel') == 'canonical':
            self.canonical = values.get('href', '')
        elif tag == 'h1':
            self.h1 += 1
        elif tag == 'img':
            self.images.append(values)
        elif tag == 'script' and values.get('type') == 'application/ld+json':
            self._capture = 'ld'
            self.json_ld.append('')
        elif tag == 'nav' and values.get('aria-label') == 'Breadcrumb':
            self._in_crumbs = True
        elif tag == 'li' and self._in_crumbs:
            self._capture = 'crumb'
            self.crumbs.append('')

    def handle_endtag(self, tag):
        if tag in ('title', 'script', 'li'):
            self._capture = None
        if tag == 'nav':
            self._in_crumbs = False

    def handle_data(self, data):
        if self._capture == 'title':
            self.title += data
        elif self._capture == 'ld':
            self.json_ld[-1] += data
        elif self._capture == 'crumb':
            self.crumbs[-1] += data


class SeoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dist = ROOT/'dist'
        cls.pages = {}
        for path in sorted(cls.dist.rglob('index.html')):
            parser = Page()
            parser.feed(path.read_text(encoding='utf-8'))
            cls.pages[path.relative_to(cls.dist).parent.as_posix()] = parser
        cls.indexable = {key: page for key, page in cls.pages.items() if 'noindex' not in page.robots and not page.refresh}

    def url(self, key):
        return SITE + ('' if key == '.' else key + '/')

    def test_every_indexable_page_has_unique_title_description_and_canonical(self):
        self.assertGreater(len(self.indexable), 1000)
        descriptions = Counter(page.description for page in self.indexable.values())
        for key, page in self.indexable.items():
            with self.subTest(page=key):
                self.assertEqual(page.h1, 1)
                self.assertTrue(page.title.strip())
                self.assertLessEqual(len(page.title.strip()), 100)
                self.assertTrue(50 <= len(page.description) <= 170, page.description)
                self.assertEqual(descriptions[page.description], 1, page.description)
                self.assertEqual(page.canonical, self.url(key))

    def test_sitemap_lists_exactly_the_indexable_pages(self):
        tree = ElementTree.parse(self.dist/'sitemap.xml')
        namespace = {'s': 'http://www.sitemaps.org/schemas/sitemap/0.9'}
        listed = {node.text for node in tree.findall('.//s:loc', namespace)}
        self.assertEqual(listed, {self.url(key) for key in self.indexable})
        for node in tree.findall('.//s:lastmod', namespace):
            self.assertRegex(node.text, r'^\d{4}-\d{2}-\d{2}$')

    def test_structured_data_and_visible_breadcrumbs_agree(self):
        home = json.loads(self.indexable['.'].json_ld[0])
        kinds = {node['@type']: node for node in home['@graph']}
        self.assertEqual(kinds['WebSite']['potentialAction']['target']['urlTemplate'], SITE + '?q={search_term_string}')
        self.assertEqual(kinds['Organization']['url'], SITE)
        course = json.loads(self.indexable['courses/ics108'].json_ld[0])
        kinds = {node['@type']: node for node in course['@graph']}
        self.assertEqual(kinds['Course']['courseCode'], 'ICS108')
        for key, page in self.indexable.items():
            graph = json.loads(page.json_ld[0])['@graph']
            lists = [node for node in graph if node['@type'] == 'BreadcrumbList']
            if key == '.':
                self.assertFalse(lists)
                continue
            if not page.crumbs:
                continue
            self.assertEqual(len(lists), 1, key)
            items = lists[0]['itemListElement']
            self.assertEqual([item['position'] for item in items], list(range(1, len(items) + 1)))
            self.assertEqual([item['name'] for item in items], [text.strip() for text in page.crumbs], key)
            self.assertEqual(items[-1]['item'], self.url(key))

    def test_landing_pages_and_crawlable_exams_exist(self):
        for key in ('departments', 'departments/ics', 'majors', 'majors/cs', 'courses/ics321/exams', 'courses/ics321/exams/251-final'):
            self.assertIn(key, self.indexable)
        page = (self.dist/'courses/ics321/exams/251-final/index.html').read_text(encoding='utf-8')
        total = sum(len(json.loads(path.read_text(encoding='utf-8'))) for path in (ROOT/'archive/courses/ics/321/old_exams').glob('251_final_*.json'))
        self.assertEqual(page.count('class="static-question"'), total)
        self.assertIn('Show answer', page)
        self.assertIn('exam/?exam=251-final&amp;format=mcq', page)
        interactive = self.pages['courses/ics321/exam']
        self.assertIn('noindex', interactive.robots)
        self.assertTrue(interactive.canonical.endswith('/courses/ics321/exams/'))

    def test_images_on_indexable_pages_declare_dimensions(self):
        seen = 0
        for key, page in self.indexable.items():
            for image in page.images:
                seen += 1
                self.assertTrue(image.get('width') and image.get('height'), f'{key}: {image}')
        self.assertGreater(seen, 100)

    def test_headers_file_marks_fingerprinted_assets_immutable(self):
        text = (self.dist/'_headers').read_text(encoding='utf-8')
        self.assertRegex(text, r'/assets/app\.[0-9a-f]{16}\.js\n  Cache-Control: public, max-age=31536000, immutable')

    def test_helpers(self):
        self.assertEqual(seo.trim('word ' * 60, 40).endswith('…'), True)
        self.assertLessEqual(len(seo.trim('word ' * 60, 40)), 40)
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            png = bytes.fromhex('89504e470d0a1a0a0000000d49484452') + (640).to_bytes(4, 'big') + (480).to_bytes(4, 'big') + b'\x08\x02\x00\x00\x00'
            (folder/'a.png').write_bytes(png)
            self.assertEqual(seo.image_size(folder/'a.png'), (640, 480))
            jpeg = b'\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00\xff\xc0\x00\x11\x08\x01\xe0\x02\x80\x03\x01\x22\x00\x02\x11\x01\x03\x11\x01'
            (folder/'b.jpg').write_bytes(jpeg)
            self.assertEqual(seo.image_size(folder/'b.jpg'), (640, 480))
            self.assertIsNone(seo.image_size(folder/'missing.png'))
        out = mdlite.render('<script>alert(1)</script> **bold** $a_1*b_2$\n\n![x](a.png)', lambda url: (url, 3, 4))
        self.assertNotIn('<script>', out)
        self.assertIn('&lt;script&gt;', out)
        self.assertIn('<strong>bold</strong>', out)
        self.assertIn('$a_1*b_2$', out)
        self.assertIn('width="3" height="4"', out)

    @unittest.skipUnless(shutil.which('git'), 'git is required')
    def test_git_lastmods_reports_latest_commit_per_file_and_ignores_shallow_clones(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            run = lambda *args, **env: subprocess.run(['git', *args], cwd=folder, check=True, capture_output=True, env={'PATH': '/usr/bin:/bin:/usr/local/bin', 'HOME': str(folder), **env})
            run('init', '-q')
            run('config', 'user.email', 'a@b.c'); run('config', 'user.name', 'n')
            (folder/'data').mkdir(); (folder/'archive').mkdir()
            (folder/'data/x.json').write_text('1'); (folder/'archive/y.txt').write_text('1')
            run('add', '.')
            run('commit', '-q', '-m', 'one', GIT_COMMITTER_DATE='2026-01-02T12:00:00', GIT_AUTHOR_DATE='2026-01-02T12:00:00')
            (folder/'data/x.json').write_text('2')
            run('commit', '-q', '-am', 'two', GIT_COMMITTER_DATE='2026-03-04T12:00:00', GIT_AUTHOR_DATE='2026-03-04T12:00:00')
            dates = seo.git_lastmods(folder)
            self.assertEqual(dates['data/x.json'], '2026-03-04')
            self.assertEqual(dates['archive/y.txt'], '2026-01-02')
            self.assertEqual(seo.newest(dates, 'archive/'), '2026-01-02')
            self.assertIsNone(seo.git_lastmods(folder/'archive'.replace('archive', 'missing')))


if __name__ == '__main__':
    unittest.main()
