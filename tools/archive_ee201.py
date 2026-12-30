#!/usr/bin/env python3
"""Download the EE201 old majors and term 261 homeworks from their public Drive folders.

Run from the repository root:  python3 tools/archive_ee201.py
It does not commit or push. Solved copies may carry student names: look before you commit.
Majors go to old_exams/ as <term>_major<n>_paper.pdf (blank) and _solution.pdf (solved).
"""
import json
import pathlib
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import archive_coe292 as drive
import coe233_to_pdf

ROOT = pathlib.Path(__file__).resolve().parents[1]
MAJORS = '1plqawAQmRvxOfjsF4HRWkKm0Prg-gYZq'
HOMEWORKS = '1w7e4H8Eo4kYGEfFXPpjc1L2nU0ZY6bzJ'
HOMEWORK_TERM = 261


def as_pdf(data, extension, office):
    if extension == 'pdf':
        return data
    if extension not in ('doc', 'docx'):
        raise ValueError(f'unexpected .{extension} file')
    with tempfile.TemporaryDirectory() as tmp:
        source = pathlib.Path(tmp) / f'in.{extension}'
        source.write_bytes(data)
        return coe233_to_pdf.convert(source, office)


def targets(get):
    """Yield (path under the course folder, Drive name, link, homework number or None)."""
    for parents, name, link in drive.walk(MAJORS, get):
        match = re.match(r'(\d{3}) Major (\d)', name)
        if not match:
            yield None, name, link, None
            continue
        kind = 'solution' if parents and parents[-1].lower() == 'solved' else 'paper'
        yield f'old_exams/{match[1]}_major{match[2]}_{kind}.pdf', name, link, None
    for _, name, link in drive.walk(HOMEWORKS, get):
        match = re.match(r'HW ?(\d+)', name)
        path = f'homeworks/{HOMEWORK_TERM}/hw-{match[1]}.pdf' if match else None
        yield path, name, link, int(match[1]) if match else None


def archive(root, get=drive.fetch, office=None):
    folder = root / 'archive' / 'courses' / 'ee' / '201'
    saved, failed, homeworks = 0, [], []
    for relative, name, link, number in targets(get):
        if not relative:
            failed.append(f'{name}: the name has no term and number; add it by hand')
            continue
        path = folder / relative
        if not path.is_file():
            try:
                data = as_pdf(*drive.download(name, link, get), office)
                if not data.startswith(b'%PDF-'):
                    raise ValueError('not a PDF')
            except (OSError, ValueError, subprocess.SubprocessError) as error:
                failed.append(f'{name}: {error}')
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            saved += 1
            print('saved', path.relative_to(root))
        if number:
            homeworks.append({'id': f'ee201-{HOMEWORK_TERM}-hw{number}', 'term': HOMEWORK_TERM,
                              'title': f'Homework {number}', 'file': relative})
    if homeworks:
        data_path = root / 'data' / 'courses.json'
        text = data_path.read_text(encoding='utf-8')
        courses = json.loads(text)
        course = next(c for c in courses if c['department'] == 'EE' and c['number'] == '201')
        ids = {row['id'] for row in homeworks}
        course['homeworks'] = [row for row in course.get('homeworks', []) if row.get('id') not in ids] + homeworks
        data_path.write_text(json.dumps(courses, indent=2, ensure_ascii=False) + ('\n' if text.endswith('\n') else ''),
                             encoding='utf-8', newline='\n')
    return saved, failed


def main():
    try:
        saved, failed = archive(ROOT, office=coe233_to_pdf.find_office())
    except OSError as error:
        sys.exit(f'Failed: {error}')
    print(f'\n{saved} files saved, {len(failed)} failed.')
    for line in failed:
        print('  FAILED', line)
    print('Check the new files, then: git add -A && git commit -m "Archive EE201 majors and homeworks"')
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
