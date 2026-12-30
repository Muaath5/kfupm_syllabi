#!/usr/bin/env python3
"""Download the COE233 collection published at https://www.coe233.info into the archive.

Run on your own computer from the repository root:  python3 tools/archive_coe233.py
It does not commit or push. Look through the new files first: student copies of exams
can carry names, IDs and marks.

PDF exams and quizzes go to old_exams/ and appear on the course page by their name.
Word files are turned into PDF when LibreOffice is on the PATH, otherwise kept as they are;
tools/coe233_to_pdf.py converts them and the form quizzes afterwards.
Google Forms are saved as text (questions and choices; forms do not publish answers).
Files already downloaded are skipped, so run it again after a failure.
"""
import argparse
import html
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
SITE = 'https://www.coe233.info/'
CREDIT = f'# Source\n\nCollected by [@someone_swe](https://t.me/someone_swe) and published at <{SITE}>. Copied on request of the maintainer.\n'

# (term, assessment, Drive file ID), as linked from the site's Old Exams and Old Quizzes pages.
EXAMS = [
    (252, 'major1', '1JIy9VVvgX1H9j40fNC4IVLWMS4YOdoNe'), (252, 'major2', '1K8MPSNMyBgoN6e_KUc5HmDJ3nUxITkD7'),
    (251, 'major1', '1yKPp_G_rEdERW20G2qwTwfGXoY1oiHp3'), (251, 'major2', '1fz7O5nqTL_KhyHZjPmO5GgJHalo7O6_8'),
    (242, 'major1', '1cbVsxHM81lhEkaEy7rdeAASH-Ywm9L3j'), (242, 'major2', '1aj-vMiY2BqIJT_HtmpTXLvdL7ubDpy3j'),
    (242, 'final', '1Pns51FallcSe2-CVwLVUmGuD7qv9bZeF'),
    (232, 'major1', '1bA9gNnPqoR3kd-V0Qoo1eOKVF5H5jufd'), (232, 'major2', '1-I9quKzJDUsQb0LaOJ_kLU-91O_q60Q0'),
    (232, 'final', '1z7UefshD3jj0AyWaIt3R-ejWUxa9u7Rk'),
    (231, 'major1', '1nQIfz_Zx3PbyFMSuvO-GQskJNdH6v-cN'), (231, 'major2', '1Jg5G6mahrXg-ORuI_EPiLjoI9idKoxNO'),
    (222, 'major1', '1Yt5N4Z7be8nDzRFW5XAQE6-n8bsPXGTB'), (222, 'major2', '1mwyOMdxCCJ-5uxQ1AGEomIR0HrqvMp_c'),
    (222, 'final', '17fyYY3mMzv2octZ9WemB08HM3wc5U467'),
    (221, 'major1', '1IDeF6SY0SIa8T7prvi9bVA0Zv5ve9G0b'), (221, 'major2', '1gPD-qJ-ee5yuhu7MhvaR1xITmcbvXEFM'),
    (221, 'final', '14YLN9-HqPYBJkpEI6eHmtopwa8pJfnkJ'),
    (212, 'midterm', '1e8V71jtEUpcZXvzZtAEXL-zc5DjcPixa'), (212, 'final', '1yC9jOP1Y012fLixhTaC6QWslDDO0SY_-'),
]
QUIZZES = {
    252: ['1Byu4Jsw7VFPjfKLz9dX7IZ75uCAMfVw4', '13OtQgDedfXLhfVGDT5WzGQ5Cq5FS0-s1', '19vDxx6CxxmNuEHPP9nkL0iexJq8yIqGB',
          '1JfJrJQTqzNZh-EuGtoe4Xqj3W26WibG-', '1wL4vukajbbQP5hcVoL4zYzgLU9PQ5uV0', '1XRqqSgoQzC_yA0geZxGhvGInHLLw4Ixq',
          '1KdOk1l2xdlZNffO5HM7LEhYKLm-T27RG', '1UWIjLtTkxRdWAqnJ8aFKFhXXV-k-alFc', '1WdGHgyLXYXH4jDIFOo9xuY-RKZCt-ZS3'],
    251: ['1NEpzL1p-XlfcTQIplSoBO7OBntEV4Icr', '1IuoiRAXcn-YYyWMYikWIy2d-upzm81wB', '1BWZhBBDe1rj3su_quXEwGuXsatX9CWqn',
          '1uCqF6En_JgWd2GXyyetEPLh46cAF1Mqd', '1y0bRD3xryiPJmIGELkbtCApLCq72SOTD', '1HU1-h1Sig8orPZ_OycRu0ePsLvLs67FY',
          '1-lGAdYajFyoc1d0FiXg1Miz2AGPLCnBv', '17SzB1ZS530Ed3XDNP99dLfm_4HhTfFQs', '1GLmgguLDd5DR_mJYfB7LfwaFqe1TenO0'],
    232: ['1bKfIL0njBJj3ltKN4yOI0Gk1KMkV3V-X', '1O0G1h6b_Q7HkElHOuJFOJnza2xni8G7X', '19PK9Xz2JLTtcRIFgqB3eT0txzmUKUSbD',
          '1gSj1Vb4T1dkPqJQaUP5bvSvJeJIDFFX9', '1uWRCZBDHk7vDQxcDvCB_p23A9pdhwm04'],
}
# Term 242 quizzes sit in two shared folders that both number from 1.
FOLDER_FILES = [(242, 'Part 1', name, file_id) for name, file_id in [
    ('Quiz 1', '1rs2Kq-hzoS5ZgRipPfRzSmr373QaO-MM'), ('Quiz 2', '1xTYOthxv4AbCi-8jPi51jlPlX5z9-yCa'),
    ('Quiz 3 key', '185s4ZzDOWdBuL_jR1-96TjAUwgtBMd0i'), ('Quiz 4 solution', '12E9Z2w7Yx6Cv6WRQZC-Yw5hJhCw73J7d'),
    ('Quiz 5 key', '1uJOim0U1Sbkv50IDmQwnHuZNgOmyGacK'), ('Quiz 6 solution', '1AzamjbUcJQNNkTqyPq8dlQLNADJYuE5s'),
    ('Quiz 7 key', '1QAlW0AT3R_DLIZnn6UGS9rMTT9BsM5Wv'), ('Quiz 8 key', '1nh2i94gnKZNyTVWHoqQhB0MsmAzJmZMZ')]]
FOLDER_FILES += [(242, 'Part 2', f'Quiz {n} solution', file_id) for n, file_id in enumerate([
    '18LoT1pjsJh78GepVrUgUFzCFESQwVUnH', '1l3swz1y5LWRqWeuE-KqBzVHWLJdD1xyI', '1pVz6Qf4VPZDNak9QwjYFBgLam44BX_8g',
    '1HBWgDBFoeyZVSYnAySdnCR0FaifopeMZ', '1nf-MWfvL1_xGR81uyKatWRtZrILOlctY', '1eJ2rKwUwiQG6ZbJtMSxlXyLkkp1zx0XX',
    '1JM8VwTJjgy6-vhH7dPyVZ67ByBDyUuiZ', '1WGgYzpsLf4nOMJ19CF5J5Lv6qh_001n9'], 1)]
# Term 231 quizzes are Google Forms, numbered 0 to 13.
FORMS = ['dQhEgiB72mwiGjTq6', 'Z12A7LY1arFFCGe98', 'HCuKahqZHZ3TSvn67', 'f42wzfq8D7CnNpY9A', '6txHKCsmw3aLCUXCA',
         'arucnjqgzhnqftiF6', 'L9WQcicf1gGx5uC26', 'o3v9amHL1hjfGsjL9', 'zNkT8mYes3vaCT3y6', 'UYoLbmjDNaQRuyzP7',
         '7tLVnrGg3b5DVx5u8', 'a9pghhxdBRTPfPdy5', 'C57ZJjzz8r9DC2Wj7', 'C9cBtiRdyenH68GW7']


def fetch(url):
    request = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (KFUPM Course Archive)'})
    with urllib.request.urlopen(request, timeout=90) as response:
        return response.read()


def kind_of(data):
    """File extension from the content, or None for a web page (sign-in, quota or error)."""
    if data[:5] == b'%PDF-':
        return 'pdf'
    if data[:2] == b'PK':
        for marker, extension in ((b'word/', 'docx'), (b'ppt/', 'pptx'), (b'xl/', 'xlsx')):
            if marker in data:
                return extension
        return 'zip'
    if data[:4] == b'\xd0\xcf\x11\xe0':
        return 'doc'
    return None


def drive_file(file_id, get):
    urls = (f'https://drive.usercontent.google.com/download?id={file_id}&export=download&confirm=t',
            f'https://docs.google.com/document/d/{file_id}/export?format=pdf')
    errors = []
    for url in urls:
        try:
            data = get(url)
        except OSError as error:
            errors.append(str(error))
            continue
        if kind_of(data):
            return data, kind_of(data)
        errors.append('got a web page instead of a file')
    raise OSError('; '.join(errors))


def to_pdf(data, extension):
    office = shutil.which('soffice') or shutil.which('libreoffice')
    if extension not in ('docx', 'doc') or not office:
        return data, extension
    with tempfile.TemporaryDirectory() as tmp:
        source = pathlib.Path(tmp) / f'in.{extension}'
        source.write_bytes(data)
        subprocess.run([office, '--headless', '--convert-to', 'pdf', '--outdir', tmp, str(source)], capture_output=True, timeout=180)
        output = source.with_suffix('.pdf')
        return (output.read_bytes(), 'pdf') if output.is_file() else (data, extension)


def form_text(page):
    """Markdown of a public Google Form: title, questions and choices."""
    match = re.search(r'FB_PUBLIC_LOAD_DATA_ = (.*?);\s*</script>', page, re.S)
    if not match:
        raise OSError('the form is closed or needs a sign-in')
    data = json.loads(match[1])
    body = data[1]
    title = (body[8] if len(body) > 8 and body[8] else None) or (data[3] if len(data) > 3 else '') or 'Quiz'
    lines = [f'# {title}', '', body[0] or '', '']
    number = 0
    for item in body[1] or []:
        text = html.unescape(item[1] or '')
        if len(item) > 4 and item[4]:
            number += 1
            lines += [f'## {number}. {text}', '']
            for entry in item[4]:
                lines += [f'- {option[0]}' for option in (entry[1] or []) if option and option[0]]
            lines.append('')
        elif text:
            lines += [f'**{text}**', '']
    if not number:
        raise OSError('no questions found in the form')
    return '\n'.join(lines).rstrip() + '\n'


def archive(root, get=fetch):
    folder = root / 'archive' / 'courses' / 'coe' / '233'
    records, failed, saved = [], [], 0

    def record(path, term, title):
        records.append({'id': f'coe233-{path.parent.name}-{path.stem}'.lower(), 'term': term, 'title': title,
                        'file': path.relative_to(folder).as_posix()})

    def existing(stem):
        return next((p for p in sorted(stem.parent.glob(stem.name + '.*'))), None)

    def keep(stem, data, extension):
        nonlocal saved
        stem.parent.mkdir(parents=True, exist_ok=True)
        path = stem.parent / f'{stem.name}.{extension}'
        path.write_bytes(data)
        saved += 1
        print('saved', path.relative_to(root))
        return path

    # (term, label, Drive ID, old_exams stem or None, stem used when it cannot be a PDF exam)
    jobs = []
    for term, assessment, file_id in EXAMS:
        label = assessment.replace('major', 'Exam ').title()
        jobs.append((term, label, file_id, f'{term}_{assessment}_source', f'exams/{term}/{assessment}'))
    for term, ids in QUIZZES.items():
        for number, file_id in enumerate(ids, 1):
            jobs.append((term, f'Quiz {number}', file_id, f'{term}_quiz{number}_paper', f'quizzes/{term}/quiz-{number}'))
    for term, part, name, file_id in FOLDER_FILES:
        jobs.append((term, f'{name} ({part})', file_id, None, f'quizzes/{term}/{part}/{name}'.lower().replace(' ', '-')))

    for term, label, file_id, exam_stem, other in jobs:
        stem = folder / other
        if exam_stem and existing(folder / 'old_exams' / exam_stem):
            continue
        found = existing(stem)
        if found:
            record(found, term, label)
            continue
        try:
            data, extension = to_pdf(*drive_file(file_id, get))
        except (OSError, subprocess.SubprocessError) as error:
            failed.append(f'{term} {label}: {error}')
            continue
        if exam_stem and extension == 'pdf':
            keep(folder / 'old_exams' / exam_stem, data, extension)
        else:
            record(keep(stem, data, extension), term, label)

    for number, code in enumerate(FORMS):
        stem = folder / 'quizzes' / '231' / f'quiz-{number}'
        found = existing(stem)
        if not found:
            try:
                text = form_text(get(f'https://forms.gle/{code}').decode('utf-8', 'replace'))
            except (OSError, ValueError, IndexError, TypeError) as error:
                failed.append(f'231 Quiz {number} (form): {error}')
                continue
            found = keep(stem, text.encode('utf-8'), 'md')
        record(found, 231, f'Quiz {number}')

    if saved or records:
        register(root, folder, records)
    return saved, failed


def register(root, folder, records):
    """Credit the source and list the files that the course page cannot find by name."""
    note = folder / 'archive_notes' / 'source.md'
    note.parent.mkdir(parents=True, exist_ok=True)
    note.write_text(CREDIT, encoding='utf-8')
    path = root / 'data' / 'courses.json'
    text = path.read_text(encoding='utf-8')
    marker = '"title": "Digital Logic and Computer Organization",'
    course = next(c for c in json.loads(text) if c['department'] == 'COE' and c['number'] == '233')
    additions = {}
    for key, rows in (('quizzes', records), ('archive_notes', [
            {'id': 'coe233-source', 'title': 'Source of the COE233 collection', 'file': 'archive_notes/source.md'}])):
        if key not in course and rows:
            additions[key] = rows
        elif rows and {row['id'] for row in rows} - {row.get('id') for row in course[key]}:
            print(f'COE233 already has "{key}" in courses.json; add these by hand:\n{json.dumps(rows, indent=2)}')
    if additions:
        if text.count(marker) != 1:
            sys.exit('Could not find the COE233 record in data/courses.json')
        body = json.dumps(additions, indent=2, ensure_ascii=False)[1:-1].rstrip().replace('\n', '\n  ')
        path.write_text(text.replace(marker, marker + body + ','), encoding='utf-8', newline='\n')


def main():
    argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()
    saved, failed = archive(ROOT)
    print(f'\n{saved} files saved, {len(failed)} failed.')
    for line in failed:
        print('  FAILED', line)
    print('Check the new files for student names, then: git add -A && git commit -m "Archive the coe233.info collection"')
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
