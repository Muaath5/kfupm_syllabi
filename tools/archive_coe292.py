#!/usr/bin/env python3
"""Download the COE292 coordinator's public Drive folder into the archive.

Run on your own computer from the repository root:  python3 tools/archive_coe292.py
It does not commit or push. Look through the new files before you commit.

Old exams and quizzes are listed one by one (Word files become PDF when LibreOffice is
installed). Slides and code become one ZIP per folder. Identical files in the 251 and 253
folders are stored once. Files already downloaded are skipped, so run it again after a failure.

Older 251 copies and question-only PDFs were removed from the archive afterwards. Running this again
would download them again.
"""
import argparse
import hashlib
import html
import json
import pathlib
import re
import subprocess
import sys
import tempfile
import urllib.request

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import coe233_to_pdf

ROOT = pathlib.Path(__file__).resolve().parents[1]
DRIVE = '1xQP4hETI9oVUY6xEESQ_v_fnZzpxZstl'
LINK = f'https://drive.google.com/drive/folders/{DRIVE}'
CREDIT = f"# Source\n\nShared with students by a COE292 course coordinator (terms 251 and 253) at <{LINK}>.\n"
# Nothing a browser would run as a page or a program is stored.
ALLOWED = {'pdf', 'doc', 'docx', 'ppt', 'pptx', 'xls', 'xlsx', 'csv', 'tsv', 'txt', 'md', 'ipynb', 'py', 'json',
           'zip', 'png', 'jpg', 'jpeg', 'gif', 'mp4'}
LIMIT = 50 * 1024 * 1024
ENTRY = re.compile(r'<a href="([^"]+)"(?:(?!</a>).)*?class="flip-entry-title">(.*?)</div>', re.S)


def fetch(url):
    request = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (KFUPM Course Archive)'})
    with urllib.request.urlopen(request, timeout=120) as response:
        return response.read()


def slug(text):
    return re.sub(r'[^a-z0-9]+', '-', text.lower()).strip('-') or 'file'


def walk(folder_id, get, parents=()):
    """Yield (folder names, file name, link) for every file under a public folder."""
    page = get(f'https://drive.google.com/embeddedfolderview?id={folder_id}').decode('utf-8', 'replace')
    if 'flip-' not in page:
        raise OSError(f'could not read folder {"/".join(parents) or folder_id} (sign-in page or changed layout)')
    for link, name in ENTRY.findall(page):
        link, name = html.unescape(link), html.unescape(name).strip()
        folder = re.search(r'/folders/([\w-]+)', link)
        if folder:
            yield from walk(folder[1], get, parents + (name,))
        else:
            yield parents, name, link


def download(name, link, get):
    """(data, extension) of a Drive file or Google document."""
    file_id = re.search(r'/d/([\w-]+)', link)
    if not file_id:
        raise OSError(f'not a file link: {link}')
    file_id = file_id[1]
    if 'docs.google.com/document' in link:
        url, extension = f'https://docs.google.com/document/d/{file_id}/export?format=pdf', 'pdf'
    elif 'docs.google.com/presentation' in link:
        url, extension = f'https://docs.google.com/presentation/d/{file_id}/export/pdf', 'pdf'
    elif 'docs.google.com/spreadsheets' in link:
        url, extension = f'https://docs.google.com/spreadsheets/d/{file_id}/export?format=xlsx', 'xlsx'
    else:
        url = f'https://drive.usercontent.google.com/download?id={file_id}&export=download&confirm=t'
        extension = pathlib.PurePosixPath(name).suffix.lower().lstrip('.')
    if extension not in ALLOWED:
        raise ValueError(f'skipped file type .{extension}')
    data = get(url)
    if data.lstrip()[:15].lower().startswith((b'<!doctype html', b'<html')):
        raise OSError('got a web page instead of the file')
    if len(data) > LIMIT:
        raise ValueError(f'skipped: {len(data) // 1048576} MB is too large for the repository')
    return data, extension


def kind(parents):
    """(record field, label, term) from the folder path, e.g. ('251-COE292', '03 Old Exams', 'Final')."""
    term = re.match(r'(\d{3})', parents[0]) if parents else None
    term = int(term[1]) if term else 251
    section = re.sub(r'^\d+\s*', '', parents[1]).strip() if len(parents) > 1 else 'Files'
    low = section.lower()
    if 'quiz' in low:
        return 'quizzes', 'Quiz', term
    if 'project' in low:
        return 'projects', 'Project', term
    if 'slides' in low:
        return 'slides', section.replace('Departmment', 'Department').replace('My Slides', 'Coordinator slides'), term
    if 'exam' in low:
        return 'other_resources', 'Old questions by topic', term
    if 'syllabus' in low:
        return 'other_resources', 'Syllabus', term
    return 'other_resources', 'Code', term


def archive(root, get=fetch, office=None):
    folder = root / 'archive' / 'courses' / 'coe' / '292'
    seen, records, failed, saved = {}, {}, [], 0
    for parents, name, link in walk(DRIVE, get):
        field, label, term = kind(parents)
        deeper = [re.sub(r'^\d+\s*', '', part) for part in parents[2:]]
        base = folder / 'drive' / str(term) / pathlib.Path(*[slug(part) for part in parents[1:]] or ['files'])
        stem = base / slug(pathlib.PurePosixPath(name).stem)
        existing = next(iter(sorted(base.glob(stem.name + '.*'))), None) if base.is_dir() else None
        try:
            if existing:
                data, extension = existing.read_bytes(), existing.suffix.lstrip('.')
            else:
                data, extension = download(name, link, get)
        except (OSError, ValueError) as error:
            failed.append(f'{"/".join(parents)}/{name}: {error}')
            continue
        digest = hashlib.sha256(data).hexdigest()
        if digest in seen:
            continue
        seen[digest] = True
        if not existing and office and extension in ('doc', 'docx') and field in ('quizzes', 'other_resources') and label != 'Code':
            with tempfile.TemporaryDirectory() as tmp:
                source = pathlib.Path(tmp) / f'in.{extension}'
                source.write_bytes(data)
                try:
                    data, extension = coe233_to_pdf.convert(source, office), 'pdf'
                except (OSError, subprocess.SubprocessError) as error:
                    print('kept as Word:', name, error)
        path = existing or base / f'{stem.name}.{extension}'
        if not existing:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            saved += 1
            print('saved', path.relative_to(root))
        bundled = field == 'slides' or label in ('Code', 'Project')
        title = ' · '.join([label, *deeper] + ([] if bundled else [pathlib.PurePosixPath(name).stem]))
        relative = path.relative_to(folder).as_posix()
        key = base.relative_to(folder).as_posix() if bundled else relative
        record = records.setdefault((field, key), {'id': f'coe292-drive-{slug(key)}', 'term': term,
                                                   'title': f'{title} ({term})', 'files': []})
        record['files'].append(relative)
    if records:
        register(root, folder, records)
    return saved, failed


def register(root, folder, records):
    path = root / 'data' / 'courses.json'
    text = path.read_text(encoding='utf-8')
    courses = json.loads(text)
    course = next(c for c in courses if c['department'] == 'COE' and c['number'] == '292')
    for (field, key), record in records.items():
        files = record.pop('files')
        if len(files) == 1:
            record['file'] = files[0]
        else:  # one ZIP of the folder, built with the site
            record['file'] = f'{key}.zip'
            record['zip_of'] = key
        course[field] = [row for row in course.get(field, []) if row.get('id') != record['id']] + [record]
    note = folder / 'archive_notes' / 'source.md'
    note.parent.mkdir(parents=True, exist_ok=True)
    note.write_text(CREDIT, encoding='utf-8')
    notes = course.setdefault('archive_notes', [])
    if not any(row.get('id') == 'coe292-source' for row in notes):
        notes.append({'id': 'coe292-source', 'title': 'Source of the COE292 collection', 'file': 'archive_notes/source.md'})
    path.write_text(json.dumps(courses, indent=2, ensure_ascii=False) + ('\n' if text.endswith('\n') else ''),
                    encoding='utf-8', newline='\n')


def main():
    argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()
    try:
        saved, failed = archive(ROOT, office=coe233_to_pdf.find_office())
    except OSError as error:
        sys.exit(f'Failed: {error}')
    size = sum(p.stat().st_size for p in (ROOT / 'archive/courses/coe/292').rglob('*') if p.is_file())
    print(f'\n{saved} files saved, {len(failed)} failed or skipped. COE292 is now {size // 1048576} MB.')
    for line in failed:
        print('  ', line)
    print('Check the new files, then: git add -A && git commit -m "Archive the COE292 drive"')
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
