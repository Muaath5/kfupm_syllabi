#!/usr/bin/env python3
"""Build the catalog using only Python's standard library (Python 3.11+)."""

from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path
from string import Template
from textwrap import shorten
from urllib.parse import urlparse
from xml.etree import ElementTree as ET


PROJECT = Path(__file__).resolve().parents[1]
TERM = re.compile(r"[0-9]{2}[123]\Z")
FILENAME = re.compile(r"([a-z]{2,8})_([0-9]{3})(_lab)?\.pdf\Z")
DOWNLOAD_ICON = '<svg aria-hidden="true"><use href="assets/icons.svg#download"/></svg>'


class CatalogError(ValueError):
    """A readable input error that must prevent a deployment."""


def escape(value: object) -> str:
    return html.escape(str(value), quote=True)


def text(value: object, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise CatalogError(f"{field} must be a nonempty string.")
    return value.strip()


def term_key(term: str) -> tuple[int, int]:
    if not isinstance(term, str) or not TERM.fullmatch(term):
        raise CatalogError(f"Invalid term {term!r}; use three digits, e.g. 251, 252, 253, 261.")
    return int(term[:2]), int(term[2])


def term_label(term: str) -> str:
    year, semester = term_key(term)
    season = {1: "First semester", 2: "Second semester", 3: "Summer semester"}[semester]
    return f"{season} · {2000 + year}"


def load_catalog(project: Path) -> tuple[dict, list[dict]]:
    try:
        data = json.loads((project / "courses.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise CatalogError(f"Cannot read courses.json: {error}") from error
    if not isinstance(data, dict) or not isinstance(data.get("site"), dict):
        raise CatalogError("courses.json must contain a site object and a courses array.")
    site = data["site"].copy()
    for field in ("title", "description", "url", "current_term", "telegram_url"):
        site[field] = text(site.get(field), f"site.{field}")
    term_key(site["current_term"])
    for field in ("url", "telegram_url"):
        url = urlparse(site[field])
        if url.scheme != "https" or not url.hostname or url.username or url.password:
            raise CatalogError(f"site.{field} must be an absolute HTTPS URL.")
    base_url = urlparse(site['url'])
    if base_url.query or base_url.fragment:
        raise CatalogError('site.url must be a base URL without a query or fragment.')
    for field in ('google_analytics_id', 'google_site_verification'):
        value = site.get(field, '')
        if not isinstance(value, str):
            raise CatalogError(f'site.{field} must be a string.')
        site[field] = value.strip()
    if site['google_analytics_id'] and not re.fullmatch(r'G-[A-Z0-9]+', site['google_analytics_id']):
        raise CatalogError('site.google_analytics_id must be empty or a GA4 measurement ID starting G-.')
    if not isinstance(data.get("courses"), list) or not data["courses"]:
        raise CatalogError("courses must be a nonempty array.")
    courses, seen = [], set()
    for index, item in enumerate(data["courses"]):
        if not isinstance(item, dict):
            raise CatalogError(f"courses[{index}] must be an object.")
        department = text(item.get("department"), f"courses[{index}].department")
        number = text(item.get("number"), f"courses[{index}].number")
        if not re.fullmatch(r"[A-Z]{2,8}", department):
            raise CatalogError(f"Invalid department {department!r}; use uppercase letters, e.g. ICS.")
        if not re.fullmatch(r"[0-9]{3}", number):
            raise CatalogError(f"Invalid course number {number!r}; use a three-digit string.")
        code = department + number
        if code in seen:
            raise CatalogError(f"Duplicate course: {code}.")
        seen.add(code)
        title = item.get("title")
        if title is None or title == "":
            title = f"{department} {number}"
        else:
            title = text(title, f"{code}.title")
        description = item.get("description", "")
        if not isinstance(description, str):
            raise CatalogError(f"{code}.description must be a string.")
        source_url = item.get("source_url", "")
        if source_url:
            if not isinstance(source_url, str):
                raise CatalogError(f"{code}.source_url must be an HTTPS URL.")
            parsed = urlparse(source_url)
            if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
                raise CatalogError(f"{code}.source_url must be an HTTPS URL.")
        courses.append({"code": code, "department": department, "number": number,
                        "title": title, "description": description.strip(),
                        "source_url": source_url, "documents": []})
    return site, sorted(courses, key=lambda course: (course["department"], course["number"]))


def discover(project: Path, courses: list[dict]) -> None:
    directory = project / "syllabi"
    if directory.is_symlink() or not directory.is_dir():
        raise CatalogError("syllabi/ must be a real directory.")
    supported = {course["code"]: course for course in courses}
    for folder in sorted(directory.iterdir()):
        if folder.name == ".gitkeep":
            continue
        if folder.is_symlink() or not folder.is_dir():
            raise CatalogError(f"Expected a term folder in syllabi/: {folder.name}")
        term_key(folder.name)
        for pdf in sorted(folder.iterdir()):
            if pdf.name == ".gitkeep":
                continue
            if pdf.is_symlink() or not pdf.is_file():
                raise CatalogError(f"Expected a PDF file: {pdf.relative_to(project)}")
            match = FILENAME.fullmatch(pdf.name)
            if not match:
                raise CatalogError(f"Invalid filename: {pdf.relative_to(project)}; "
                                   "use ics_344.pdf or ics_344_lab.pdf (lowercase).")
            department, number, lab = match.groups()
            code = department.upper() + number
            if code not in supported:
                raise CatalogError(f"{pdf.relative_to(project)}: add {code} to courses.json first.")
            with pdf.open("rb") as stream:
                if not stream.read(1024).lstrip().startswith(b"%PDF-"):
                    raise CatalogError(f"Not a PDF: {pdf.relative_to(project)}")
            supported[code]["documents"].append({
                "term": folder.name,
                "kind": "lab" if lab else "course",
                "path": pdf.relative_to(project).as_posix(),
                "bytes": pdf.stat().st_size,
            })
    for course in courses:
        documents = course["documents"]
        documents.sort(key=lambda document: (term_key(document["term"]), document["kind"]), reverse=True)
        course["terms"] = sorted({doc["term"] for doc in documents}, key=term_key, reverse=True)
        course["latest_term"] = course["terms"][0] if documents else None


def size_label(byte_count: int) -> str:
    return f"{byte_count / 1024 / 1024:.1f} MB" if byte_count >= 1024 * 1024 else f"{max(1, round(byte_count / 1024))} KB"


def download(course: dict, kind: str, doc: dict | None, prefix: str = '') -> str:
    label = "Lab" if kind == "lab" else "Syllabus"
    style = "download-button lab-button" if kind == "lab" else "download-button syllabus-button"
    icon = DOWNLOAD_ICON.replace('href="assets/', f'href="{prefix}assets/')
    if doc is None:
        return (f'<button class="{style}" type="button" disabled '
                f'aria-label="{escape(course["code"])} {label.lower()} unavailable">'
                f'{icon}<span>{label}</span></button>')
    filename = f'{course["code"]}_{doc["term"]}{"_lab" if kind == "lab" else ""}.pdf'
    return (f'<a class="{style} available" href="{prefix}{escape(doc["path"])}" '
            f'data-course="{course["code"]}" data-term="{doc["term"]}" data-kind="{kind}" '
            f'download="{escape(filename)}" aria-label="Download {escape(course["code"])} '
            f'{label.lower()}, term {doc["term"]}, PDF">'
            f'{icon}<span>{label} ({doc["term"]})</span></a>')


def download_panel(course: dict, term: str, *, fallback: bool = False, prefix: str = '') -> str:
    documents = course["documents"]
    selected = documents if term == "latest" else [doc for doc in documents if doc["term"] == term]
    course_doc = next((doc for doc in selected if doc["kind"] == "course"), None)
    lab_doc = next((doc for doc in selected if doc["kind"] == "lab"), None)
    has_lab = any(doc["kind"] == "lab" for doc in documents)
    links = download(course, "lab", lab_doc, prefix) if has_lab else ""
    links += download(course, "course", course_doc, prefix)
    if fallback:
        return f'<div class="archive-term"><h4>{term} <span>{term_label(term)}</span></h4>{links}</div>'
    hidden = " hidden" if term != "latest" else ""
    return (f'<div class="download-panel" data-term-panel="{term}"{hidden}>{links}</div>')


def render_card(course: dict, *, prefix: str = '', link_to_course: bool = True) -> str:
    code = course["code"]
    latest = course["latest_term"]
    status = '<span class="coming-soon">[Coming Soon]</span>' if not latest else ''
    picker, panels = "", download_panel(course, "latest", prefix=prefix)
    if len(course["terms"]) > 1:
        options = ''.join(f'<option value="{term}">{term} — {term_label(term)}</option>' for term in course["terms"])
        picker = (f'<div class="term-picker" hidden><label class="sr-only" for="term-{code}">'
                  f'Syllabus term for {code}</label><select id="term-{code}" class="term-select">'
                  f'<option value="latest">Latest available</option>{options}</select></div>')
        panels += ''.join(download_panel(course, term, prefix=prefix) for term in course["terms"])
        archives = ''.join(download_panel(course, term, fallback=True, prefix=prefix) for term in course["terms"])
        panels += f'<noscript><details class="archive"><summary>All available terms</summary>{archives}</details></noscript>'
    description = course.get("description", "")
    search = f'{code} {course["department"]} {course["number"]} {course["title"]} {description}'
    title = escape(course['title'])
    if link_to_course:
        title = f'<a href="courses/{code.lower()}/">{title}</a>'
    elif course.get("source_url"):
        title = (f'<a href="{escape(course["source_url"])}" target="_blank" '
                 f'rel="noopener noreferrer" title="Official KFUPM Bulletin">{title}</a>')
    return f'''<article class="course-card{' has-files' if latest else ''}" id="{code.lower()}"
        data-search="{escape(search)}" data-department="{course['department']}"
        data-available="{'true' if latest else 'false'}" aria-labelledby="title-{code}">
      <div class="card-top"><span class="course-code">{code}</span>{status}</div>
      <h2 id="title-{code}">{title}</h2>
      <p class="course-description">{escape(description)}</p>
      <div class="card-bottom">{picker}{panels}</div>
    </article>'''


def course_url(site: dict, course: dict) -> str:
    return site['url'].rstrip('/') + '/courses/' + course['code'].lower() + '/'


def json_for_script(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026')


def analytics_tags(site: dict) -> str:
    measurement_id = site.get('google_analytics_id', '')
    if not measurement_id:
        return ''
    # GA4's documented direct-tag implementation; omit entirely until configured.
    return f'''<!-- analytics:start -->
  <script async src="https://www.googletagmanager.com/gtag/js?id={measurement_id}"></script>
  <script>
    window.dataLayer = window.dataLayer || [];
    function gtag(){{dataLayer.push(arguments);}}
    gtag('js', new Date());
    gtag('config', '{measurement_id}');
  </script>
  <!-- analytics:end -->'''


def render_page(project: Path, site: dict, courses: list[dict], course: dict | None = None) -> str:
    base = site['url'].rstrip('/') + '/'
    prefix = '../../' if course else ''
    canonical = course_url(site, course) if course else base
    website = {'@type': 'WebSite', '@id': base + '#website', 'name': site['title'],
               'url': base, 'description': 'Unofficial student-maintained KFUPM syllabus archive.',
               'inLanguage': 'en'}
    webpage = {'@type': 'WebPage' if course else 'CollectionPage', '@id': canonical + '#webpage',
               'url': canonical, 'isPartOf': {'@id': base + '#website'}, 'inLanguage': 'en'}
    if course:
        seo_title = f"{course['code']} {course['title']} Syllabus | {site['title']}"
        if course['documents']:
            description = f"Download {course['code']} {course['title']} syllabus PDFs for KFUPM. {course['description']}"
        else:
            description = f"View {course['code']} {course['title']} course details and syllabus availability at KFUPM. Unofficial student archive."
        description = shorten(description, width=160, placeholder='…')
        heading = f"<span class=\"course-heading-code\">{course['code']}</span> syllabus"
        content = (f'<nav class="breadcrumbs" aria-label="Breadcrumb"><a href="../../">All course syllabi</a>'
                   f'<span aria-hidden="true">/</span><span aria-current="page">{course["code"]}</span></nav>'
                   f'<div class="single-course" id="courses">{render_card(course, prefix=prefix, link_to_course=False)}</div>')
        course_entity = {'@type': 'Course', 'courseCode': course['code'], 'name': course['title'],
                         'description': course['description'], 'provider': {
                             '@type': 'CollegeOrUniversity', 'name': 'King Fahd University of Petroleum & Minerals',
                             'url': 'https://www.kfupm.edu.sa/'}}
        if course.get('source_url'):
            course_entity['sameAs'] = course['source_url']
        webpage['about'] = course_entity
        webpage['hasPart'] = [{'@type': 'DigitalDocument',
                              'name': f"{course['code']} {'Lab' if doc['kind'] == 'lab' else 'Course'} Syllabus — {doc['term']}",
                              'url': base + doc['path'], 'encodingFormat': 'application/pdf'}
                             for doc in course['documents']]
        webpage['breadcrumb'] = {'@type': 'BreadcrumbList', 'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': site['title'], 'item': base},
            {'@type': 'ListItem', 'position': 2, 'name': course['code'], 'item': canonical}]}
    else:
        departments = ', '.join(sorted({item['department'] for item in courses}))
        seo_title = f"{site['title']} | {departments} Course & Lab Syllabus PDFs"
        description = site['description']
        heading = 'Download KFUPM course syllabi.'
        controls = department_filter(courses)
        content = f'''<div class="catalog-controls" hidden>
          <div class="search-field"><svg aria-hidden="true"><use href="assets/icons.svg#search"/></svg>
            <label class="sr-only" for="search">Search courses</label>
            <input id="search" type="search" placeholder="Search courses" autocomplete="off" spellcheck="false"></div>
          {controls}{theme_button()}
        </div><p id="result-count" class="sr-only" role="status" aria-live="polite" aria-atomic="true">{len(courses)} courses</p>
        <div class="course-grid" id="courses">{''.join(render_card(item) for item in courses)}</div>
        <p class="empty-state" hidden>No courses found.</p>'''
        webpage['mainEntity'] = {'@type': 'ItemList', 'numberOfItems': len(courses),
                                 'itemListElement': [{'@type': 'ListItem', 'position': index,
                                                      'name': f"{item['code']} — {item['title']}",
                                                      'url': course_url(site, item)}
                                                     for index, item in enumerate(courses, 1)]}
    webpage.update(name=seo_title, description=description)
    verification = site.get('google_site_verification', '')
    values = {key: escape(value) for key, value in site.items()}
    values.update(seo_title=escape(seo_title), meta_description=escape(description),
                  canonical_url=escape(canonical), image_url=escape(base + 'assets/social-card.png'),
                  image_alt='KFUPM CS Syllabi — an unofficial course and lab syllabus archive',
                  asset_prefix=prefix, heading=heading, page_content=content,
                  detail_tools=(f'<div class="detail-tools">{theme_button(prefix)}</div>' if course else ''),
                  analytics_tags=analytics_tags(site),
                  verification_tag=(f'<meta name="google-site-verification" content="{escape(verification)}">' if verification else ''),
                  structured_data=json_for_script({'@context': 'https://schema.org', '@graph': [website, webpage]}))
    return Template((project / 'templates/index.html').read_text(encoding='utf-8')).substitute(values)


def theme_button(prefix: str = '') -> str:
    return (f'<button class="theme-toggle" type="button" aria-label="Switch to dark mode">'
            f'<svg class="moon-icon" aria-hidden="true"><use href="{prefix}assets/icons.svg#moon"/></svg>'
            f'<svg class="sun-icon" aria-hidden="true"><use href="{prefix}assets/icons.svg#sun"/></svg></button>')


def department_filter(courses: list[dict]) -> str:
    departments = sorted({course["department"] for course in courses})
    if len(departments) > 1:
        options = ''.join(f'<option value="{department}">{department}</option>' for department in departments)
        return ('<label class="sr-only" for="department">Department</label>'
                '<select id="department"><option value="all">All departments</option>' + options + '</select>')
    return ''


def build(project: Path = PROJECT) -> dict:
    project = project.resolve()
    site, courses = load_catalog(project)
    discover(project, courses)
    documents = [document for course in courses for document in course['documents']]
    page = render_page(project, site, courses)
    detail_pages = {item['code'].lower(): render_page(project, site, courses, item) for item in courses}
    output = project / "root"
    if output.is_symlink():
        raise CatalogError("root/ must not be a symbolic link.")
    # Finish rendering before replacing a prior build. Stage on the same filesystem.
    with tempfile.TemporaryDirectory(prefix=".syllabi-build-", dir=project) as temporary:
        staging = Path(temporary)
        (staging / "index.html").write_text(page, encoding="utf-8")
        for code, detail_page in detail_pages.items():
            folder = staging / 'courses' / code
            folder.mkdir(parents=True)
            (folder / 'index.html').write_text(detail_page, encoding='utf-8')
        shutil.copytree(project / "assets", staging / "assets")
        for document in documents:
            target = staging / document["path"]
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(project / document["path"], target)
        (staging / "data").mkdir()
        (staging / "data" / "catalog.json").write_text(
            json.dumps({"site": site, "courses": courses}, ensure_ascii=False, indent=2) + '\n', encoding="utf-8")
        (staging / "courses.json").write_text((project / "courses.json").read_text(encoding="utf-8"), encoding="utf-8")
        (staging / ".nojekyll").touch()
        base = site['url'].rstrip('/') + '/'
        namespace = 'http://www.sitemaps.org/schemas/sitemap/0.9'
        ET.register_namespace('', namespace)
        sitemap = ET.Element(f'{{{namespace}}}urlset')
        urls = [base] + [course_url(site, item) for item in courses] + [base + doc['path'] for doc in documents]
        for url in urls:
            node = ET.SubElement(sitemap, f'{{{namespace}}}url')
            ET.SubElement(node, f'{{{namespace}}}loc').text = url
        ET.ElementTree(sitemap).write(staging / 'sitemap.xml', encoding='utf-8', xml_declaration=True)
        (staging / 'robots.txt').write_text(f'User-agent: *\nAllow: /\n\nSitemap: {base}sitemap.xml\n', encoding='utf-8')
        if output.exists():
            shutil.rmtree(output)
        shutil.copytree(staging, output)
    return {"courses": len(courses), "documents": len(documents), "output": str(output)}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=PROJECT, help="Project directory (defaults to this checkout)")
    args = parser.parse_args()
    try:
        result = build(args.project)
    except (CatalogError, OSError, KeyError) as error:
        print(f"Build failed: {error}", file=sys.stderr)
        return 1
    print(f"Built {result['courses']} courses with {result['documents']} PDFs → {result['output']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
