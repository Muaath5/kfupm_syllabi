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
from urllib.parse import urlparse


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
        courses.append({"code": code, "department": department, "number": number,
                        "title": title, "documents": []})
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


def download(course: dict, kind: str, doc: dict | None) -> str:
    label = "Lab syllabus" if kind == "lab" else "Course syllabus"
    if doc is None:
        return (f'<button class="download-button" type="button" disabled>'
                f'{DOWNLOAD_ICON}<span>{label}</span><span class="file-meta">Unavailable</span></button>')
    filename = f'{course["code"]}_T{doc["term"]}{"_lab" if kind == "lab" else ""}.pdf'
    return (f'<a class="download-button available" href="{escape(doc["path"])}" '
            f'download="{escape(filename)}" aria-label="Download {escape(course["code"])} '
            f'{label.lower()}, T{doc["term"]}, PDF, {size_label(doc["bytes"])}">'
            f'{DOWNLOAD_ICON}<span>{label}</span><span class="file-meta">T{doc["term"]} · PDF</span></a>')


def download_panel(course: dict, term: str, *, fallback: bool = False) -> str:
    documents = course["documents"]
    selected = documents if term == "latest" else [doc for doc in documents if doc["term"] == term]
    course_doc = next((doc for doc in selected if doc["kind"] == "course"), None)
    lab_doc = next((doc for doc in selected if doc["kind"] == "lab"), None)
    has_lab = any(doc["kind"] == "lab" for doc in documents)
    links = download(course, "course", course_doc)
    if has_lab:
        links += download(course, "lab", lab_doc)
    if fallback:
        return f'<div class="archive-term"><h4>T{term} <span>{term_label(term)}</span></h4>{links}</div>'
    hidden = " hidden" if term != "latest" else ""
    return (f'<div class="download-panel" data-term-panel="{term}"{hidden}>{links}</div>')


def render_card(course: dict) -> str:
    code = course["code"]
    latest = course["latest_term"]
    status = f"[T{latest}]" if latest else "[Coming Soon]"
    badge_title = f"Latest available syllabus: T{latest}" if latest else "No syllabus uploaded yet"
    status_class = "term-badge" if latest else "term-badge coming-soon"
    documents = course["documents"]
    tags = '<span class="course-type">Course + lab</span>' if any(doc["kind"] == "lab" for doc in documents) else ''
    picker, panels = "", download_panel(course, "latest")
    if len(course["terms"]) > 1:
        options = ''.join(f'<option value="{term}">T{term} — {term_label(term)}</option>' for term in course["terms"])
        picker = (f'<div class="term-picker" hidden><label class="sr-only" for="term-{code}">'
                  f'Syllabus term for {code}</label><select id="term-{code}" class="term-select">'
                  f'<option value="latest">Latest available</option>{options}</select></div>')
        panels += ''.join(download_panel(course, term) for term in course["terms"])
        archives = ''.join(download_panel(course, term, fallback=True) for term in course["terms"])
        panels += f'<noscript><details class="archive"><summary>All available terms</summary>{archives}</details></noscript>'
    search = f'{code} {course["department"]} {course["number"]} {course["title"]}'
    return f'''<article class="course-card{' has-files' if latest else ''}" id="{code.lower()}"
        data-search="{escape(search)}" data-department="{course['department']}"
        data-available="{'true' if latest else 'false'}" aria-labelledby="title-{code}">
      <div class="card-top"><span class="course-code">{course['department']} {course['number']}</span>
        <span class="{status_class}" title="{escape(badge_title)}">{status}</span></div>
      <h3 id="title-{code}">{escape(course['title'])}</h3>
      <div class="card-bottom"><div class="card-meta"><span>Syllabus collection</span>{tags}</div>
        {picker}{panels}</div>
    </article>'''


def build(project: Path = PROJECT) -> dict:
    project = project.resolve()
    site, courses = load_catalog(project)
    discover(project, courses)
    documents = [document for course in courses for document in course["documents"]]
    departments = sorted({course["department"] for course in courses})
    department_filter = ''
    if len(departments) > 1:
        options = ''.join(f'<option value="{department}">{department}</option>' for department in departments)
        department_filter = ('<label class="sr-only" for="department">Department</label>'
                             '<select id="department"><option value="all">All departments</option>' + options + '</select>')
    replacements = {key: escape(value) for key, value in site.items()}
    replacements.update({
        "canonical_url": escape(site["url"].rstrip("/") + "/"),
        "term_description": term_label(site["current_term"]),
        "course_count": str(len(courses)),
        "document_count": str(len(documents)),
        "department_filter": department_filter,
        "cards": '\n'.join(render_card(course) for course in courses),
        "availability_summary": f'{sum(bool(course["documents"]) for course in courses)} with syllabi',
    })
    page = Template((project / "templates" / "index.html").read_text(encoding="utf-8")).substitute(replacements)
    output = project / "root"
    if output.is_symlink():
        raise CatalogError("root/ must not be a symbolic link.")
    # Finish rendering before replacing a prior build. Stage on the same filesystem.
    with tempfile.TemporaryDirectory(prefix=".syllabi-build-", dir=project) as temporary:
        staging = Path(temporary)
        (staging / "index.html").write_text(page, encoding="utf-8")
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
