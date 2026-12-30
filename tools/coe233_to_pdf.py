#!/usr/bin/env python3
"""Turn the downloaded COE233 Word files and form quizzes into PDFs and re-file them.

Run from the repository root, after archive_coe233.py:  python3 tools/coe233_to_pdf.py
Needs LibreOffice. A PDF you saved yourself next to a file (same name) is used as it is.
The Word or text original is removed once its PDF is in place.
"""
import html
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
OFFICE_PATHS = ('/Applications/LibreOffice.app/Contents/MacOS/soffice',
                r'C:\Program Files\LibreOffice\program\soffice.exe')


def find_office():
    found = shutil.which('soffice') or shutil.which('libreoffice')
    return found or next((path for path in OFFICE_PATHS if pathlib.Path(path).is_file()), None)


def markdown_page(text):
    """HTML for the headings, choices and bold lines that the form quizzes use."""
    body = []
    for line in text.splitlines():
        heading = re.match(r'(#+) (.*)', line)
        if heading:
            body.append(f'<h{len(heading[1])}>{html.escape(heading[2])}</h{len(heading[1])}>')
        elif line.startswith('- '):
            body.append(f'<p style="margin-left:1cm">&#9675; {html.escape(line[2:])}</p>')
        elif line.startswith('**') and line.endswith('**'):
            body.append(f'<p><b>{html.escape(line[2:-2])}</b></p>')
        elif line:
            body.append(f'<p>{html.escape(line)}</p>')
    return '<!doctype html><meta charset="utf-8"><body>' + '\n'.join(body)


def convert(source, office):
    if not office:
        raise OSError('LibreOffice not found')
    with tempfile.TemporaryDirectory() as tmp:
        work = pathlib.Path(tmp)
        if source.suffix == '.md':
            copy = work / 'in.html'
            copy.write_text(markdown_page(source.read_text(encoding='utf-8')), encoding='utf-8')
        else:
            copy = work / f'in{source.suffix}'
            shutil.copy(source, copy)
        command = [office, '--headless', '--convert-to', 'pdf', '--outdir', tmp, str(copy)]
        if source.suffix == '.md':
            command.insert(2, '--infilter=HTML (StarWriter)')
        subprocess.run(command, capture_output=True, timeout=180)
        output = work / 'in.pdf'
        if not output.is_file():
            raise OSError('LibreOffice could not convert it (close any open LibreOffice window)')
        return output.read_bytes()


def exam_stem(relative):
    """old_exams name for a file that the course page can list as an exam, else None."""
    exam = re.fullmatch(r'exams/(\d{3})/(major\d|midterm|final)\.\w+', relative)
    if exam:
        return f'{exam[1]}_{exam[2]}_source'
    quiz = re.fullmatch(r'quizzes/(\d{3})/quiz-([1-9]\d*)\.(?!md)\w+', relative)
    return f'{quiz[1]}_quiz{quiz[2]}_paper' if quiz else None


def run(root, convert_file):
    folder = root / 'archive' / 'courses' / 'coe' / '233'
    path = root / 'data' / 'courses.json'
    text = path.read_text(encoding='utf-8')
    courses = json.loads(text)
    course = next(c for c in courses if c['department'] == 'COE' and c['number'] == '233')
    kept, done, failed = [], 0, []
    for row in course.get('quizzes', []):
        source = folder / row.get('file', '')
        if source.suffix.lower() not in ('.docx', '.doc', '.md'):
            kept.append(row)
            continue
        stem = exam_stem(row['file'])
        target = folder / 'old_exams' / f'{stem}.pdf' if stem else source.with_suffix('.pdf')
        own = source.with_suffix('.pdf')
        try:
            if own.is_file():
                data = own.read_bytes()
            elif target.is_file():
                data = target.read_bytes()
            else:
                data = convert_file(source)
        except (OSError, subprocess.SubprocessError) as error:
            failed.append(f'{row["file"]}: {error}')
            kept.append(row)
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        if own != target:
            own.unlink(missing_ok=True)
        source.unlink(missing_ok=True)
        done += 1
        print('pdf', target.relative_to(root))
        if not stem:
            kept.append({**row, 'file': target.relative_to(folder).as_posix()})
    if done:
        if kept:
            course['quizzes'] = kept
        else:
            course.pop('quizzes', None)
        path.write_text(json.dumps(courses, indent=2, ensure_ascii=False) + ('\n' if text.endswith('\n') else ''),
                        encoding='utf-8', newline='\n')
    return done, failed


def main():
    if not (ROOT / 'archive' / 'courses' / 'coe' / '233' / 'archive_notes' / 'source.md').is_file():
        sys.exit('No downloaded files yet. Run first: python3 tools/archive_coe233.py')
    office = find_office()
    done, failed = run(ROOT, lambda source: convert(source, office))
    print(f'\n{done} PDFs, {len(failed)} failed.')
    for line in failed:
        print('  FAILED', line)
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
