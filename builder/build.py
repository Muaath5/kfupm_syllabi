#!/usr/bin/env python3
"""Build the course archive into dist/ using only the Python standard library."""
from __future__ import annotations

import datetime
import hashlib
import html
import json
import math
import re
import shutil
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path, PurePosixPath
from urllib.parse import quote, urlencode, urlsplit, unquote

sys.path.insert(0, str(Path(__file__).resolve().parent))
import planner
import instructors  # noqa: E402
import mdlite  # noqa: E402
import seo  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
COURSE = re.compile(r'[a-z]+\d{3}\Z')
TERM = re.compile(r'\d{2}[123]\Z')
IDENTIFIER = re.compile(r'[a-z0-9][a-z0-9_-]*\Z')
ASSESSMENT = r'(?:midterm|final|major\d+|quiz\d+)'
# Finals whose term is unknown are numbered: undated_final1, undated_final2, ...
UNDATED_FINAL = r'final[1-9]\d*'
QUESTION_FILE = re.compile(rf'(\d{{3}}|undated)_({UNDATED_FINAL}|{ASSESSMENT}|model[1-9]\d*)_(mcq|written|programming)\.json\Z')
PAPER_FILE = re.compile(rf'(\d{{3}}|undated)_({UNDATED_FINAL}|{ASSESSMENT})(?:_(paper|solution|source))?\.pdf\Z')
QUESTION_IMAGE = re.compile(r'!\[[^\]]*\]\(([^)]+)\)')
LINKED_QUESTION_IMAGE = re.compile(r'\[(!\[[^\]]*\]\(([^)]+)\))\]\(\2\)')
RESOURCE_FIELDS = {
    'quizzes': 'Quizzes', 'lab_quizzes': 'Lab quizzes', 'projects': 'Projects',
    'lab_reports': 'Lab reports', 'homeworks': 'Homework', 'slides': 'Slides',
    'presentations': 'Presentations', 'other_resources': 'Other resources',
    'books': 'Recommended books', 'archive_notes': 'Archive notes',
}
GROUPS = {
    'exams': [],
    'quizzes': ['quizzes', 'lab_quizzes'],
    'coursework': ['projects', 'homeworks', 'lab_reports'],
    'materials': ['books', 'slides', 'presentations', 'other_resources'],
    'archive-notes': ['archive_notes'],
}
# Pages and course sections shown only in developer mode (cookie kfupm_dev=1; client-side only).
DEV_ONLY_PAGES = {'completion', 'my-courses'}
QUESTION_FORMATS = ('mcq', 'written', 'programming')
DEV_ONLY_SECTIONS = {'archive-notes'}
SECTION_TITLES = {'exams':'Old exams','quizzes':'Old quizzes','coursework':'Coursework','materials':'Materials','archive-notes':'Archive notes'}
ELECTIVE_CODE = re.compile(r'[A-Z]+(?:/[A-Z]+)? (?:[1-9]xx|xxx)\Z')


class CatalogError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise CatalogError(message)


def read_json(path):
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError) as error:
        raise CatalogError(f'{path}: {error}') from error


def escape(value):
    return html.escape(str(value), quote=True)


def json_script(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':')).translate(
        {ord('<'): r'\u003c', ord('>'): r'\u003e', ord('&'): r'\u0026'}
    )


def valid_term(value):
    return type(value) is int and bool(TERM.fullmatch(str(value)))


def numeric(value):
    return type(value) in (int, float) and math.isfinite(value)


def web_url(value):
    if not isinstance(value, str) or any(c.isspace() for c in value):
        return False
    try:
        parts = urlsplit(value)
        return parts.scheme == 'https' and bool(parts.hostname) and not parts.username and not parts.password
    except ValueError:
        return False


def file_path(folder, value, directory=False):
    require(isinstance(value, str) and '\\' not in value, f'{folder}: invalid file path {value!r}')
    relative = PurePosixPath(value)
    require(not relative.is_absolute() and relative.parts and '..' not in relative.parts,
            f'{folder}: unsafe file path {value!r}')
    target = folder
    for part in relative.parts:
        target = target / part
        require(not target.is_symlink(), f'{target}: symlinks are forbidden')
    if directory:
        require(target.is_dir(), f'{target}: missing folder')
        return target
    require(target.is_file(), f'{target}: missing file')
    if target.suffix.lower() == '.pdf':
        with target.open('rb') as stream:
            require(stream.read(1024).lstrip().startswith(b'%PDF-'), f'{target}: invalid PDF')
    return target


def slug(value):
    return re.sub(r'[^a-z0-9]+', '-', value.lower()).strip('-')


def stamp_pdfs(folder, site_url):
    """Mark every published PDF copy with hidden metadata. Archived originals are not touched."""
    try:
        import pikepdf
    except ImportError:
        print('WARNING: pikepdf is not installed, so published PDFs are not marked (pip install -r requirements.txt)')
        return
    skipped = []
    for path in sorted(folder.rglob('*.pdf')):
        relative = path.relative_to(folder).as_posix()
        digest = hashlib.sha256(path.read_bytes()).hexdigest()[:12]
        temporary = path.with_name(path.name + '.tmp')
        try:
            with pikepdf.open(path) as pdf:
                if pdf.is_encrypted:
                    skipped.append(relative)
                    continue
                pdf.docinfo['/MKASource'] = site_url
                pdf.docinfo['/MKAFile'] = relative
                pdf.docinfo['/MKAID'] = digest
                pdf.save(temporary, deterministic_id=True)
            temporary.replace(path)
        except pikepdf.PdfError:
            temporary.unlink(missing_ok=True)
            skipped.append(relative)
    if skipped:
        print(f'WARNING: {len(skipped)} PDFs could not be marked: {", ".join(skipped[:10])}')


def course_file_url(cid, path):
    return 'courses/' + cid + '/' + quote(path, safe='/')


def archive_course_dir(root, cid):
    return root/'archive'/'courses'/cid[:-3]/cid[-3:]


def download_name(cid, path, term=None):
    """Name a downloaded copy gets, e.g. COE202_242_Midterm_Solved_MKA.pdf."""
    relative = PurePosixPath(path)
    folder = relative.parts[0]
    code = cid.upper()
    stem = re.sub(re.escape(cid), ' ', relative.stem, flags=re.IGNORECASE)
    found = re.search(r'(?<!\d)(\d{2}[123])(?!\d)', stem)
    if found:
        term, stem = found[1], stem[:found.start()] + stem[found.end():]
    words = [word for word in re.split(r'[\s_\-]+', stem) if word]
    renamed = {'solution': 'Solved', 'solved': 'Solved', 'key': 'Key', 'source': 'Original', 'paper': ''}
    words = [renamed.get(word.lower(), word[:1].upper() + word[1:]) for word in words]
    words = [part.replace('-', '').title() for part in relative.parts[1:-1] if part.startswith('part-')] + words
    if folder == 'syllabi':
        words.append('Syllabus')
    parts = [code, str(term or ''), *words, 'MKA']
    return '_'.join(part for part in parts if part) + relative.suffix.lower()


def named_download(url, term=None):
    match = re.search(r'courses/([a-z]+\d{3}[a-z]?)/(.+)$', url)
    return download_name(match[1], unquote(match[2]), term) if match else True


def action(url, label, download: bool | str = False, primary=False, *, course_code=None):
    classes = 'button primary' if primary else 'button quiet'
    if download is True:
        download = named_download(url)
    target = ' download' if download else ''
    if isinstance(download, str):
        target = f' download="{escape(download)}"'
    context = f' title="{escape(course_code)}" aria-label="{escape(f"{label} · {course_code}")}"' if course_code else ''
    return f'<a class="{classes}" href="{escape(url)}"{target}{context}>{escape(label)}</a>'


def assessment_title(assessment):
    if assessment.startswith('major'):
        return 'Major ' + assessment[5:]
    if assessment.startswith('quiz'):
        return ('Quiz ' + assessment[4:]).strip()
    return assessment.title()


def exam_type(exam):
    """Filter group of an exam: all numbered quizzes share one group."""
    if exam['term'] == 'undated':
        return 'final' if exam['assessment'].startswith('final') else 'midterm'
    return 'quiz' if exam['assessment'].startswith('quiz') else exam['assessment']


def exam_title(term, assessment):
    if term == 'undated':
        if assessment.startswith('final'):
            return f'Undated final · Model {assessment[5:]}'
        return f'Undated midterm · Model {assessment[5:]}'
    return f'{assessment_title(assessment)} ({term})'


def special_course(title):
    title = re.sub(r'\s+', ' ', title.strip()).casefold()
    if re.search(r'\binternship\b', title):
        return 'Internship'
    if re.search(r'\bsummer[- ]training\b', title):
        return 'Summer Training'
    match = re.search(r'\b(?:senior (?:design )?project|capstone (?:design )?project)(?:\s+(ii|i|2|1))?\b', title)
    if not match:
        return None
    phase = (match[1] or '').lower()
    if phase in ('ii', '2'):
        return 'Senior Project II'
    if phase in ('i', '1'):
        return 'Senior Project I'
    return 'Senior Project'


def valid_exam(term, assessment):
    if term == 'undated':
        return re.fullmatch(r'(?:model|final)[1-9]\d*', assessment)
    return valid_term(term) and re.fullmatch(ASSESSMENT, assessment)


def validate_questions(questions, fmt, label, folder):
    require(isinstance(questions, list) and questions, f'{label}: expected a nonempty question array')
    allowed = {'question_text', 'options', 'correct_index', 'section', 'hints', 'explanation', 'no_shuffle'} if fmt == 'mcq' else {'question_text', 'solution', 'section'}
    for number, question in enumerate(questions, 1):
        context = f'{label} question {number}'
        require(isinstance(question, dict) and not set(question) - allowed, f'{context}: invalid fields')
        require(isinstance(question.get('question_text'), str) and question['question_text'].strip(), f'{context}: missing text')
        require('section' not in question or isinstance(question['section'], str) and bool(question['section'].strip()), f'{context}: invalid section')
        if fmt == 'mcq':
            options = question.get('options')
            key = question.get('correct_index')
            require(isinstance(options, list) and len(options) >= 2 and all(isinstance(x, str) and x.strip() for x in options), f'{context}: invalid options')
            require(type(key) is int and 0 <= key < len(options), f'{context}: invalid zero-based answer')
            require(type(question.get('no_shuffle', True)) is bool, f'{context}: no_shuffle must be true or false')
            for field in ('hints', 'explanation'):
                if field in question:
                    require(isinstance(question[field], list) and all(isinstance(x, str) for x in question[field]), f'{context}: invalid {field}')
        else:
            require(isinstance(question.get('solution'), str) and question['solution'].strip(), f'{context}: missing solution')
        for value in question.values():
            for text in value if isinstance(value, list) else [value]:
                if isinstance(text, str):
                    for image in QUESTION_IMAGE.findall(text):
                        if not web_url(image):
                            file_path(folder, image)


def normalize_question_text(text, folder, image_hashes):
    def image_id(match):
        url = match[1]
        if web_url(url):
            return f'![image]({url})'
        path = file_path(folder, url)
        if path not in image_hashes:
            image_hashes[path] = hashlib.sha256(path.read_bytes()).hexdigest()
        return f'![image]({image_hashes[path]})'

    text = unicodedata.normalize('NFC', text).replace('\r\n', '\n')
    text = QUESTION_IMAGE.sub(image_id, LINKED_QUESTION_IMAGE.sub(r'\1', text))
    # Preserve meaningful indentation in programming questions.
    return text.strip('\n') if '`' in text or re.search(r'(?:^|\n)(?: {4}|\t)', text) else ' '.join(text.split())


def question_key(question, folder, image_hashes):
    """Content hash shared by identical questions, whatever the exam or choice order."""
    normalize = lambda text: normalize_question_text(text, folder, image_hashes)
    content = [normalize(question['question_text']), sorted(map(normalize, question['options']))]
    return hashlib.sha256(json_script(content).encode('utf-8')).hexdigest()[:32]


def question_ids(questions, cid, exam_key, fmt, folder, image_hashes):
    """Stable per-exam identifiers for bookmarks, mistakes and reports.

    The id depends on the course, exam, format and question content, never on the array position,
    so reordering or inserting questions keeps saved data attached to the right question.
    """
    ids, counts = [], {}
    for question in questions:
        content = normalize_question_text(question['question_text'], folder, image_hashes)
        if fmt == 'mcq':
            content = [content, sorted(normalize_question_text(option, folder, image_hashes) for option in question['options'])]
        digest = hashlib.sha256(json_script([cid, exam_key, fmt, content]).encode('utf-8')).hexdigest()[:12]
        counts[digest] = counts.get(digest, 0) + 1
        ids.append(digest if counts[digest] == 1 else f'{digest}-{counts[digest]}')
    return ids


def discover_course(root, cid, course):
    folder = archive_course_dir(root, cid)
    if 'formula_sheet' in course:
        sheet = course['formula_sheet']
        require(isinstance(sheet, dict) and isinstance(sheet.get('file'), str)
                and sheet['file'].endswith('.pdf') and isinstance(sheet.get('preview'), str)
                and web_url(sheet.get('source_url')),
                f'{cid}: invalid formula sheet')
        file_path(folder, sheet['file'])
        file_path(folder, sheet['preview'])
    syllabi = []
    for path in sorted((folder / 'syllabi').glob('*.pdf')):
        match = re.fullmatch(r'(\d{3})(_lab)?\.pdf', path.name)
        require(match and valid_term(int(match[1])), f'{path}: invalid syllabus filename')
        rel = f'syllabi/{path.name}'
        file_path(folder, rel)
        syllabi.append({'term': int(match[1]), 'lab': bool(match[2]), 'file': rel})
    chapter_sets = course.get('chapter_sets', {})
    require(isinstance(chapter_sets, dict), f'{cid}: chapter_sets must be an object')
    for key, value in chapter_sets.items():
        require(IDENTIFIER.fullmatch(key) and isinstance(value, dict) and isinstance(value.get('title'), str) and value['title'].strip(), f'{cid}: invalid chapter set {key}')
        chapters = value.get('chapters', {})
        require(isinstance(chapters, dict) and all(re.fullmatch(r'\d+', k) and isinstance(v, str) and v.strip() for k, v in chapters.items()), f'{cid}: invalid chapter labels in {key}')
        if 'source_file' in value:
            file_path(folder, value['source_file'])
        if 'source_page' in value:
            require(type(value['source_page']) is int and value['source_page'] > 0, f'{cid}: invalid source page in {key}')
    durations = course.get('exam_duration_minutes', {})
    require(isinstance(durations, dict) and all(
        re.fullmatch(ASSESSMENT, key) and type(value) is int and value > 0
        for key, value in durations.items()
    ), f'{cid}: invalid default exam durations')
    exam_records = {}
    image_hashes = {}
    for entry in course.get('exams', []):
        term, assessment = entry.get('term'), entry.get('assessment', '')
        require(valid_exam(term, assessment), f'{cid}: invalid exam metadata {entry}')
        key = (term, assessment)
        require(key not in exam_records, f'{cid}: duplicate exam metadata {key}')
        require(isinstance(entry.get('title', ''), str), f'{cid} {key}: title must be text')
        record = {**entry, 'title': entry.get('title') or exam_title(*key), 'files': {}}
        if 'duration_minutes' in entry:
            duration = entry['duration_minutes']
            require(type(duration) is int and duration > 0, f'{cid} {key}: duration_minutes must be a positive integer')
        if 'duration_source' in entry:
            source = entry['duration_source']
            file_path(folder, source['file'])
            require(type(source['page']) is int and source['page'] > 0, f'{cid} {key}: invalid duration source page')
        if 'chapter_set' in entry:
            require(entry['chapter_set'] in chapter_sets, f'{cid} {key}: unknown chapter_set')
        exam_records[key] = record
    for path in sorted((folder / 'old_exams').iterdir()) if (folder / 'old_exams').is_dir() else []:
        if not path.is_file() or path.suffix.lower() not in {'.pdf', '.json'}:
            continue
        match = QUESTION_FILE.fullmatch(path.name) or PAPER_FILE.fullmatch(path.name)
        require(match, f'{path}: expected a term, assessment and recognized format')
        code, assessment, fmt = match.groups()
        term = code if code == 'undated' else int(code)
        require(valid_exam(term, assessment), f'{path}: invalid exam term or assessment')
        key = (term, assessment)
        exam = exam_records.setdefault(key, {'term': term, 'assessment': assessment, 'title': exam_title(*key), 'files': {}})
        rel = f'old_exams/{path.name}'
        target = file_path(folder, rel)
        if path.suffix == '.json':
            questions = read_json(target)
            validate_questions(questions, fmt, f'{cid}/{rel}', path.parent)
            chapters = sorted({m[0] for q in questions if (m := re.match(r'^\d+(?=\.|$)', q.get('section', '').strip()))}, key=int)
            fingerprint = hashlib.sha256(target.read_bytes()).hexdigest()[:16]
            exam['files'][fmt] = {'file': rel, 'count': len(questions), 'chapters': chapters, 'revision': fingerprint}
            exam['files'][fmt]['question_ids'] = question_ids(questions, cid, f'{code}-{assessment}', fmt, path.parent, image_hashes)
            if fmt == 'mcq':
                exam['files'][fmt]['question_keys'] = [question_key(q, path.parent, image_hashes) for q in questions]
        else:
            role = fmt or 'source'
            require(role not in exam['files'], f'{cid} {key}: duplicate {role} PDF')
            exam['files'][role] = {'file': rel}
    for key, exam in exam_records.items():
        require(exam['files'], f'{cid} {key}: exam metadata has no matching files')
        kind = exam_type(exam)
        if kind in durations:
            exam.setdefault('duration_minutes', durations[kind])
    return sorted(syllabi, key=lambda item: (-item['term'], not item['lab'])), sorted(exam_records.values(), key=lambda item: (-item['term'] if type(item['term']) is int else 0, item['assessment']))


def check_link(folder, record, label, optional=False):
    if 'file' in record:
        file_path(folder, record['file'])
    if 'url' in record:
        require(web_url(record['url']), f'{label}: invalid HTTPS URL')
    if not optional:
        require(('file' in record) != ('url' in record), f'{label}: provide one file or URL')


def course_resources(root, cid, course):
    folder = archive_course_dir(root, cid)
    output = {}
    seen = set()
    for key, label in RESOURCE_FIELDS.items():
        records = course.get(key, [])
        require(isinstance(records, list), f'{cid}.{key}: expected an array')
        normalized = []
        for number, entry in enumerate(records, 1):
            context = f'{cid}.{key}[{number}]'
            require(isinstance(entry, dict), f'{context}: expected an object')
            row = entry.copy()
            if key not in {'books', 'archive_notes'} or 'term' in entry:
                require(valid_term(entry.get('term')), f'{context}: invalid term')
            if key in {'projects', 'lab_reports'}:
                requirements = entry.get('requirements', [])
                samples = entry.get('samples', [])
                require(isinstance(requirements, list) and isinstance(samples, list), f'{context}: requirements and samples must be arrays')
                for path in requirements:
                    file_path(folder, path)
                for sample in samples:
                    require(isinstance(sample, dict) and isinstance(sample.get('author'), str) and sample['author'].strip(), f'{context}: sample needs an author')
                    check_link(folder, sample, context)
                if 'file' in entry or 'url' in entry:
                    check_link(folder, entry, context)
                require(requirements or samples or 'file' in entry or 'url' in entry, f'{context}: no project files or links')
                require(isinstance(entry.get('title'), str) and entry['title'].strip(), f'{context}: missing title')
            elif key == 'books':
                require(isinstance(entry.get('title'), str) and entry['title'].strip(), f'{context}: missing book title')
                terms = entry.get('terms', [])
                authors = entry.get('authors', [])
                require(isinstance(terms, list) and all(valid_term(t) for t in terms) and len(set(terms)) == len(terms), f'{context}: invalid book terms')
                require(isinstance(authors, list) and all(isinstance(a, str) and a.strip() for a in authors), f'{context}: invalid authors')
                check_link(folder, entry, context, optional=True)
                if 'source_file' in entry:
                    file_path(folder, entry['source_file'])
            else:
                check_link(folder, entry, context)
            for field in ('title', 'instructor', 'edition', 'isbn'):
                if field in entry:
                    require(isinstance(entry[field], str) and entry[field].strip(), f'{context}: invalid {field}')
            title = entry.get('title') or (Path(entry['file']).stem.replace('_', ' ').replace('-', ' ') if 'file' in entry else label)
            row['title'] = title
            row['anchor'] = slug(entry.get('id', '')) or slug(f'{key}-{entry.get("term", "")}-{title}')
            require(row['anchor'] not in seen, f'{context}: duplicate resource anchor {row["anchor"]}; add a unique id')
            seen.add(row['anchor'])
            normalized.append(row)
        if normalized:
            output[key] = sorted(normalized, key=lambda row: (-max(row.get('terms', []) or [row.get('term', 0)]), row['title'].casefold()))
    standard = course.get('grading_standard', {})
    bounds = list(standard.values()) if isinstance(standard, dict) else [None]
    require(all(numeric(bound) and 0 <= bound <= 100 for bound in bounds) and bounds == sorted(bounds, reverse=True)
            and all(re.fullmatch(r'[A-F][+-]?', letter) for letter in standard), f'{cid}: invalid standard grading scale')
    terms = set()
    for cutoff in course.get('cutoffs', []):
        term, maximum, grades = cutoff.get('term'), cutoff.get('out_of'), cutoff.get('grades', {})
        require(valid_term(term) and term not in terms, f'{cid}: invalid or duplicate cutoff term')
        terms.add(term)
        require(numeric(maximum) and maximum > 0, f'{cid} cutoffs {term}: out_of must be positive')
        require(isinstance(grades, dict) and all(re.fullmatch(r'[A-F][+-]?', letter) and numeric(bound) and 0 <= bound <= maximum for letter, bound in grades.items()), f'{cid} cutoffs {term}: invalid grade or minimum bound')
        check_link(folder, cutoff, f'{cid} cutoff {term}', optional=True)
        for key in ('survey_url', 'source_url'):
            if key in cutoff:
                require(web_url(cutoff[key]), f'{cid} cutoff {term}: invalid {key}')
        require(grades or any(key in cutoff for key in ('file','url','survey_url','source_url')), f'{cid} cutoff {term}: no results or source')
    for group in course.get('telegram_groups', []):
        require(web_url(group.get('url')) and urlsplit(group['url']).hostname == 't.me', f'{cid}: invalid Telegram URL')
        require('term' not in group or valid_term(group['term']), f'{cid}: invalid Telegram group term')
    sections = course.get('sections', [])
    require(isinstance(sections, list), f'{cid}: sections must be an array')
    seen_sections = set()
    for record in sections:
        require(isinstance(record, dict) and valid_term(record.get('term')), f'{cid}: invalid section term')
        label = record.get('section')
        instructor = record.get('instructor')
        kind = record.get('type', 'Lecture')
        require(isinstance(label, str) and label.strip() and isinstance(instructor, str) and instructor.strip(), f'{cid}: section and instructor are required')
        require(kind in ('Lecture', 'Lab', 'Recitation'), f'{cid}: invalid section type')
        section_key = (record['term'], kind, label.casefold())
        require(section_key not in seen_sections, f'{cid}: duplicate section {section_key}')
        seen_sections.add(section_key)
        check_link(folder, record, f'{cid} section {label}', optional=True)
    return output


def link_lab_courses(root, courses):
    labs = defaultdict(list)
    for cid, course in courses.items():
        for lecture in course.get('linked_lectures', []):
            labs[lecture].append(cid)
    for cid, course in courses.items():
        related = sorted([*course.get('linked_lectures', []), *labs[cid]])
        course['linked_courses'] = related
        linked = [
            {**item, 'linked_course': other}
            for other in related
            for item in courses[other]['syllabi']
            if not item['lab']
        ]
        own = []
        for item in course['syllabi']:
            # An identically copied standalone lab already has its own code and download link.
            matches = [r for r in linked if r['term'] == item['term'] and r['linked_course'] in labs[cid]]
            if item['lab'] and matches:
                contents = (archive_course_dir(root, cid)/item['file']).read_bytes()
                if any((archive_course_dir(root, r['linked_course'])/r['file']).read_bytes() == contents for r in matches):
                    continue
            own.append(item)
        course['syllabus_links'] = own + linked


def load(root=ROOT):
    directory = root / 'data'
    site = read_json(directory / 'site.json')
    require(web_url(site.get('url')) and web_url(site.get('telegram_url')), 'Invalid site URL or Telegram contact URL')
    require(not site.get('feedback_url') or web_url(site['feedback_url']), 'Invalid feedback_url')
    require(not site.get('google_analytics_id') or re.fullmatch(r'G-[A-Z0-9]+', site['google_analytics_id']), 'Invalid Analytics measurement ID')
    require(site.get('current_term') is None or valid_term(site['current_term']), 'Invalid current_term')
    departments = read_json(directory / 'departments.json')
    courses = {}
    for original in read_json(directory / 'courses.json'):
        department, number = original['department'], original['number']
        code = department + number
        cid = code.lower()
        require(department in departments and COURSE.fullmatch(cid) and cid not in courses, f'{code}: invalid or duplicate course')
        require(original.get('credits') is None or numeric(original['credits']) and original['credits'] >= 0, f'{code}: invalid credits')
        require(isinstance(original.get('title'), str) and original['title'].strip() and web_url(original.get('source_url')), f'{code}: missing title or official source URL')
        require(isinstance(original.get('description', ''), str), f'{code}: invalid description')
        for field in ('has_lab','has_recitation','core','old'):
            require(field not in original or type(original[field]) is bool, f'{code}: {field} must be a boolean')
        for field in ('prerequisites','corequisites','linked_lectures','equivalents','replaces'):
            refs = original.get(field, [])
            require(isinstance(refs,list) and all(isinstance(ref,str) and ref != cid for ref in refs) and len(set(refs))==len(refs), f'{code}: invalid {field}')
        syllabi, exams = discover_course(root, cid, original)
        resources = course_resources(root, cid, original)
        courses[cid] = {**original, 'id': cid, 'code': code, 'syllabi': syllabi, 'exams': exams, 'resources': resources}
    for cid, course in courses.items():
        for ref in course.get('prerequisites', []) + course.get('corequisites', []) + course.get('linked_lectures', []) + course.get('equivalents', []) + course.get('replaces', []):
            require(ref in courses, f'{cid}: unknown course requirement {ref}')
        # A replacement is the same course under a new code; an equivalent is a different course that counts.
        for ref in course.get('replaces', []):
            require(ref not in course.get('equivalents', []) and cid not in courses[ref].get('equivalents', []), f'{cid}: {ref} is both replaced and equivalent')
            require('replaced_by' not in courses[ref], f'{ref}: replaced twice')
            courses[ref]['replaced_by'] = cid
        for ref in course.get('linked_lectures', []):
            require(not courses[ref].get('linked_lectures'), f'{cid}: {ref} must be a lecture course')
    for department in (root/'archive'/'courses').iterdir():
        require(department.is_dir() and not department.is_symlink() and department.name.upper() in departments
                and department.name.islower(), f'{department}: invalid archive department folder')
        for folder in department.iterdir():
            require(folder.is_dir() and not folder.is_symlink() and department.name+folder.name in courses,
                    f'{folder}: no matching course record')
    # Old (no longer taught) courses keep their records and files but are left out of everything published.
    old = {cid for cid, course in courses.items() if course.get('old')}
    courses = {cid: course for cid, course in courses.items() if cid not in old}
    for course in courses.values():
        for field in ('prerequisites','corequisites','linked_lectures','equivalents','replaces'):
            if field in course:
                course[field] = [ref for ref in course[field] if ref not in old]
    link_lab_courses(root, courses)
    majors = read_json(directory / 'majors.json')
    major_ids = {m['id'] for m in majors}
    require(len(major_ids) == len(majors), 'Duplicate major ID')
    plans = {}
    for path in sorted((directory / 'plans').glob('*.json')):
        plan = read_json(path)
        plan_id = plan['id']
        require(plan_id == path.stem and plan_id not in plans and plan['major_id'] in major_ids, f'{path}: invalid plan ID or major')
        require(web_url(plan['source_url']), f'{path}: invalid source URL')
        count = 0
        named = {}
        slots = []
        for semester in plan['semesters']:
            for item in semester['items']:
                hours = item['credits']
                require(numeric(hours) and hours >= 0, f'{path}: invalid credit hours')
                count += hours
                if item['kind'] == 'course':
                    cid = item['course_id']
                    require(cid not in old, f'{path}: {cid} is marked old but the plan still requires it')
                    require(cid in courses and cid not in named, f'{path}: unknown or duplicate course {cid}')
                    require('replaced_by' not in courses[cid], f'{path}: {cid} was replaced by {courses[cid].get("replaced_by")}; list the new code')
                    course = courses[cid]
                    named[cid] = {key: course[key] for key in ('id','code','title')}
                    named[cid].update(credits=hours, core=course.get('core', False), semester=semester['label'], special=special_course(course['title']))
                else:
                    require(item['kind'] == 'elective' and item.get('label') and not item.get('course_id'), f'{path}: invalid elective slot')
                    require(isinstance(item.get('group'),str) and IDENTIFIER.fullmatch(item['group']), f'{path}: invalid elective group')
                    require(isinstance(item.get('code'),str) and ELECTIVE_CODE.fullmatch(item['code']), f'{path}: invalid elective placeholder code')
                    slots.append(item)
        require(numeric(plan['credits']) and math.isclose(count, plan['credits']), f'{path}: credits add up to {count}, expected {plan["credits"]}')
        plans[plan_id] = {key: plan[key] for key in ('id','major_id','title','option','revision_label','credits','source_url')}
        plans[plan_id]['courses'] = sorted(named.values(), key=lambda course:course['code'])
        plans[plan_id]['elective_slots'] = slots
        pools = []
        seen_labels = set()
        for pool in plan.get('elective_pools', []):
            label, ids = pool.get('label'), pool.get('course_ids')
            if isinstance(ids, list) and ids:
                ids = [cid for cid in ids if not (isinstance(cid, str) and cid in old)]
                if not ids:
                    continue
            require(isinstance(label, str) and label.strip() and label not in seen_labels and web_url(pool.get('source_url')), f'{path}: invalid or duplicate elective pool')
            require(all('replaced_by' not in courses.get(cid, {}) for cid in ids or []), f'{path}: {label} lists a replaced course code')
            require(isinstance(ids, list) and ids and all(isinstance(cid,str) and cid in courses and cid not in named and not special_course(courses[cid]['title']) for cid in ids) and len(set(ids)) == len(ids), f'{path}: invalid elective course list in {label}')
            seen_labels.add(label)
            pools.append({'label':label,'source_url':pool['source_url'],'courses':[{key:courses[cid][key] for key in ('id','code','title')} for cid in ids]})
        plans[plan_id]['elective_pools'] = pools
        policies = plan.get('elective_policy_sources', [])
        require(isinstance(policies, list) and all(isinstance(item,dict) and isinstance(item.get('label'),str) and item['label'].strip() and web_url(item.get('url')) for item in policies), f'{path}: invalid elective policy sources')
        plans[plan_id]['elective_policy_sources'] = policies
    ordered_plans = []
    for major in majors:
        require(IDENTIFIER.fullmatch(major['id']) and major['department'] in departments and major['plan_ids'], f'Invalid major {major["id"]}')
        for pid in major['plan_ids']:
            require(pid in plans and plans[pid]['major_id'] == major['id'], f'{major["id"]}: invalid plan {pid}')
            ordered_plans.append(plans[pid])
    require(len(ordered_plans) == len(plans) and len({p['id'] for p in ordered_plans}) == len(plans), 'Plans must be referenced once by their majors')
    return site, departments, courses, majors, ordered_plans


def source_link(course):
    return f'<a class="text-link" href="{escape(course["source_url"])}">Official bulletin</a>'


def syllabus_download_name(cid, item):
    return download_name(cid, item['file'], item.get('term'))


def syllabus_label(item):
    label = 'Linked Course Syllabus' if 'linked_course' in item else 'Lab' if item['lab'] else 'Syllabus'
    return f'{label} ({item["term"]})'


def syllabus_buttons(cid, items, base, latest=False, placeholder=False):
    buttons = []
    for lab in (True, False):
        available = [item for item in items if 'linked_course' not in item and item['lab'] == lab]
        for item in available[:1] if latest else available:
            filename = syllabus_download_name(cid, item)
            buttons.append(action(base + course_file_url(cid, item['file']), syllabus_label(item), download=filename))
        if not lab and not available and placeholder:
            buttons.append('<button class="button quiet" disabled>Syllabus (Coming Soon)</button>')
    shown = set()
    for item in items:
        linked = item.get('linked_course')
        if linked and (not latest or linked not in shown):
            filename = syllabus_download_name(linked, item)
            buttons.append(action(base + course_file_url(linked, item['file']), syllabus_label(item),
                                  download=filename, course_code=linked.upper()))
            shown.add(linked)
    return ''.join(buttons)


def local_link(cid, base, record, title, term=None):
    links = []
    if 'file' in record:
        links.append(action(base + course_file_url(cid, record['file']), title, download=download_name(cid, record['file'], record.get('term') or term)))
    if 'url' in record:
        links.append(action(record['url'], 'Open link' if links else title))
    return ''.join(links)


def resource_row(cid, base, key, entry):
    title = escape(entry['title'])
    terms = entry.get('terms', []) or ([entry['term']] if 'term' in entry else [])
    metadata = []
    links = []
    if key == 'books':
        metadata += [', '.join(entry.get('authors', [])), entry.get('edition', ''), entry.get('isbn', '')]
    if entry.get('instructor'):
        metadata.append(entry['instructor'])
    metadata += [', '.join(map(str, terms))] if terms else []
    links.append(local_link(cid, base, entry, 'Download' if 'file' in entry else 'Open'))
    if key in {'projects', 'lab_reports'}:
        for index, file in enumerate(entry.get('requirements', []), 1):
            label = 'Requirements' if index == 1 else Path(file).name
            links.append(action(base + course_file_url(cid, file), label, download=download_name(cid, file, entry.get('term'))))
        for sample in entry.get('samples', []):
            links.append(local_link(cid, base, sample, sample.get('title') or f'Sample by {sample["author"]}', entry.get('term')))
    detail = ' · '.join(escape(item) for item in metadata if item)
    return f'<article class="file-row filter-row" id="{entry["anchor"]}" data-terms="{" ".join(map(str, terms))}"><div><h3>{title}</h3>{f"<p class=meta>{detail}</p>" if detail else ""}</div><div class="file-actions">{"".join(links)}</div></article>'


def exam_url(key, fmt='mcq'):
    return 'exam/?' + urlencode({'exam': key, 'format': fmt})


FORMAT_ACTIONS = {'mcq': 'Practice MCQ', 'written': 'Written questions', 'programming': 'Programming questions'}


def exam_row(course, base, exam):
    cid = course['id']
    key = f'{exam["term"]}-{exam["assessment"]}'
    files = exam['files']
    first = next((fmt for fmt in QUESTION_FORMATS if fmt in files), '')
    buttons = [action(exam_url(key, fmt), FORMAT_ACTIONS[fmt], primary=fmt == first)
               for fmt in QUESTION_FORMATS if fmt in files]
    pdfs = []
    paper_label = 'Exam PDF' if 'source' in files else 'Original PDF'
    for fmt, label in [('paper', paper_label), ('source', 'Original PDF'), ('solution', 'Solution PDF')]:
        if fmt in files:
            pdfs.append(action(base + course_file_url(cid, files[fmt]['file']), label, download=True))
    if pdfs:
        buttons.append(f'<span class="exam-downloads">{"".join(pdfs)}</span>')
    more = []
    if sheet := course.get('formula_sheet'):
        href = escape(base + course_file_url(cid, sheet['file']))
        more.append(f'<a href="{href}" target="_blank" rel="noopener">Formula sheet</a>')
    details = []
    if 'mcq' in files:
        details.append(str(files['mcq']['count'])+' MCQs')
        if 'duration_minutes' in exam:
            more.append(f'<a href="{exam_url(key)}&amp;practice=1">Untimed practice</a>')
    if 'duration_minutes' in exam:
        details.append(f'{exam["duration_minutes"]} min')
    meta = f'<p class="meta">{" · ".join(details)}</p>' if details else ''
    extra = f'<span class="exam-more">{"".join(more)}</span>' if more else ''
    return f'<article class="file-row filter-row exam-row" id="exam-{key}" data-terms="{exam["term"]}" data-assessment="{exam_type(exam)}"><div class="exam-name"><h3>{escape(exam["title"])}</h3>{meta}</div><div class="file-actions exam-actions">{"".join(buttons)}{extra}</div></article>'


def format_summary(exam):
    """What a table cell offers, in a few words."""
    names = [label for fmt, label in [('mcq', 'MCQ'), ('written', 'written'), ('programming', 'code')] if fmt in exam['files']]
    text = ', '.join(names) or 'PDF'
    return text[0].upper() + text[1:]


EXAM_COLUMNS = ('major1', 'major2', 'midterm', 'final')


def exam_table(exams):
    """Terms against exam types, for courses with many old exams. Scripting moves the chosen exam under its row."""
    columns = sorted({exam_type(exam) for exam in exams},
                     key=lambda value: (EXAM_COLUMNS.index(value) if value in EXAM_COLUMNS else len(EXAM_COLUMNS), value))
    terms = sorted({exam['term'] for exam in exams}, key=lambda term: -term if type(term) is int else 0)
    head = ''.join(f'<th scope="col">{assessment_title(value)}</th>' for value in columns)
    rows = []
    for term in terms:
        label = 'Undated' if term == 'undated' else term
        cells = []
        for column in columns:
            found = [exam for exam in exams if exam['term'] == term and exam_type(exam) == column]
            if not found:
                cells.append('<td class="blank"><span class="visually-hidden">Not archived</span></td>')
                continue
            cells.append('<td>' + ''.join(
                f'<button type="button" data-exam="exam-{exam_key(exam)}" aria-expanded="false" aria-label="{escape(exam["title"])}: {format_summary(exam)}">{format_summary(exam)}</button>'
                for exam in found) + '</td>')
        rows.append(f'<tr><th scope="row">{label}</th>{"".join(cells)}</tr>')
    return (f'<div class="exam-table-box" hidden><table class="exam-table"><caption class="visually-hidden">Old exams by term</caption>'
            f'<thead><tr><th scope="col">Term</th>{head}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>')


def cutoffs_panel(course, base):
    entries = sorted(course.get('cutoffs', []), key=lambda entry: -entry['term'])
    fixed = ''
    if standard := course.get('grading_standard'):
        rows = ''.join(f'<tr><th scope="row">{letter}</th><td>{escape(bound)}</td></tr>' for letter, bound in standard.items())
        fixed = ('<section class="course-section" id="grading-standard"><h2>Standard grading</h2><p class="meta">Fixed cutoffs, not curved. Check your section syllabus.</p>'
                 f'<div class="cutoff-scale"><table><caption>Out of 100</caption><thead><tr><th scope="col">Grade</th><th scope="col">Minimum</th></tr></thead><tbody>{rows}</tbody></table></div></section>')
    if not entries:
        return fixed
    out = [fixed + '<section class="course-section" id="grade-cutoffs"><div class="section-title"><h2>Grade cutoffs</h2>']
    if len(entries) > 1:
        options = ''.join(f'<option value="{row["term"]}">{row["term"]}</option>' for row in entries)
        out.append('<label><span>Term</span><select id="cutoff-term">'+options+'</select></label>')
    out.append('</div><p class="meta">Student-reported results</p>')
    order = ['A+','A','A-','B+','B','B-','C+','C','C-','D+','D','D-','E','F']
    for index, entry in enumerate(entries):
        grades = entry.get('grades', {})
        out.append(f'<div class="cutoff-scale" data-cutoff-term="{entry["term"]}">')
        if grades:
            rows = ''.join(f'<tr><th scope="row">{letter}</th><td>{escape(grades[letter])}</td></tr>' for letter in order if letter in grades)
            out.append(f'<table><caption>Term {entry["term"]} · Out of {escape(entry["out_of"])}</caption><thead><tr><th scope="col">Grade</th><th scope="col">Minimum</th></tr></thead><tbody>{rows}</tbody></table>')
        else:
            out.append(f'<p>Term {entry["term"]} · Out of {escape(entry["out_of"])}</p>')
        if entry.get('note'):
            out.append(f'<p class="meta">{escape(entry["note"])}</p>')
        out.append('<div class="card-actions">'+local_link(course['id'],base,entry,'Results'))
        for key,label in [('source_url','Source'),('survey_url','Survey')]:
            if entry.get(key):
                out.append(action(entry[key],label))
        out.append('</div></div>')
    out.append('</section>')
    return ''.join(out)


TABLE_FROM = 6  # old exams (not quizzes) before the table replaces the list
TOPIC_PREFIX = 'Old questions'


def topic_row(course, row):
    """Shorter title under the "Old questions by topic" heading: no repeated prefix or file-name noise."""
    title = re.sub(r'^Old questions by topic · ', '', row['title'])
    title = re.sub(rf'{course["id"].upper()}_OldExams_', '', title, flags=re.I).replace('_', ' ')
    return {**row, 'title': title}


def resource_box(cid, base, field, rows, heading=''):
    title = f'<h3>{heading}</h3>' if heading else ''
    return f'<section class="course-section resource-group">{title}{"".join(resource_row(cid, base, field, row) for row in rows)}</section>'


def term_filter(label, rows):
    """A term picker, only where a tab holds files from more than one term."""
    terms = set()
    for row in rows:
        terms.update(row.get('terms', []))
        if 'term' in row:
            terms.add(row['term'])
    if len(terms) < 2:
        return ''
    options = ''.join(f'<option>{term}</option>' for term in sorted((t for t in terms if type(t) is int), reverse=True))
    if 'undated' in terms:
        options += '<option value="undated">Undated</option>'
    return (f'<div class="section-filters" hidden><label class="term-filter"><span class="visually-hidden">Term</span>'
            f'<select aria-label="{escape(label)} term"><option value="all">All terms</option>{options}</select></label></div>')


def progress_box(cid, total):
    return (f'<div class="progress-box my-progress" data-course="{cid}" data-total="{total}" hidden>'
            '<div><strong>Your exam questions</strong><span class="progress-text"></span></div>'
            '<div class="bar"><i></i></div></div>')


def practice_buttons(course):
    files = [exam['files'] for exam in course['exams']]
    has_mcq = any('mcq' in item for item in files)
    has_chapters = any(item.get(fmt, {}).get('chapters') for item in files for fmt in ('mcq', 'written'))
    if not (has_mcq or has_chapters):
        return ''
    buttons = [action('exam/?mode=chapter', 'Exam by chapter', primary=True) if has_chapters else
               '<button class="button quiet" disabled title="No verified chapter tags yet">Exam by chapter</button>']
    if has_mcq:
        buttons += [action('exam/?mode=mistakes', 'Practice your mistakes'), action('exam/?mode=infinite', 'Endless Practice'),
                    action('exam/?mode=custom', 'Custom exam')]
    note = '' if has_chapters else '<p class="meta chapter-note">Chapter practice becomes available when archived questions are tagged.</p>'
    return f'<div class="card-actions exam-entry">{"".join(buttons)}</div>{note}'


def overview_panel(course, courses, extra, other_files, progress):
    cid = course['id']
    base = '../../'

    def tags(refs):
        return ''.join(f'<a class="tag course-code dpt" data-dept="{courses[ref]["department"]}" href="{base}courses/{ref}/">{courses[ref]["code"]}</a>'
                       for ref in refs)

    main = []
    description = f'<p>{escape(course["description"])}</p>' if course.get('description') else '<p class="meta">No description yet.</p>'
    main.append(f'<section class="course-section" id="about"><h3>Description</h3>{description}</section>')
    facts = []
    if course.get('credits') is not None:
        parts = [str(course['credits'])] + [word for key, word in [('has_lab', 'with a lab'), ('has_recitation', 'with a recitation')] if course.get(key)]
        facts.append(('Credits', escape(', '.join(parts))))
    for field, label in [('prerequisites', 'Pre-requisites'), ('corequisites', 'Co-requisites')]:
        if course.get(field):
            facts.append((label, tags(course[field])))
    if course['linked_courses']:
        facts.append(('Linked lectures' if course.get('linked_lectures') else 'Linked labs', tags(course['linked_courses'])))
    if course.get('equivalents'):
        facts.append(('Equivalent', tags(course['equivalents'])))
    if course.get('replaces'):
        facts.append(('Replaces', tags(course['replaces'])))
    if course.get('replaced_by'):
        facts.append(('Replaced by', tags([course['replaced_by']])))
    if extra.get('opens'):
        facts.append(('Opens', tags(extra['opens'])))
    listing = ''.join(f'<dt>{label}</dt><dd>{value}</dd>' for label, value in facts)
    note = f'<p class="meta">{escape(course["requirements_note"])}</p>' if course.get('requirements_note') else ''
    body = f'<dl class="facts">{listing}</dl>' if listing else ''
    main.append(f'<section class="course-section" id="requirements">{body}{note}<p class="source-links">{source_link(course)}<a class="text-link" href="statistics/">Course statistics</a></p></section>')
    syllabi = course['syllabus_links']
    if syllabi:
        rows = []
        for term in sorted({row['term'] for row in syllabi}, reverse=True):
            selection = [row for row in syllabi if row['term'] == term]
            rows.append(f'<div class="file-row" id="syllabus-{term}" data-bookmark-title="Syllabus ({term})"><h3>{term}</h3><div class="file-actions">{syllabus_buttons(cid, selection, base)}</div></div>')
        main.append(f'<section class="course-section" id="syllabus-history"><h3>Syllabus history</h3>{"".join(rows)}</section>')
    if extra.get('majors'):
        if extra.get('all_majors'):
            listed = '<p>All majors on this website take this.</p>'
        else:
            listed = f'<ul class="major-list">{"".join(f"<li>{escape(title)}</li>" for title in extra["majors"])}</ul>'
        main.append(f'<section class="course-section" id="majors-taking"><h3>Majors taking this course</h3>{listed}</section>')
    cutoffs = cutoffs_panel(course, base)
    if cutoffs:
        main.append(cutoffs)
    if other_files:
        main.append(resource_box(cid, base, 'other_resources', other_files, 'Other files'))
    side = []
    if progress:
        side.append(progress)
    if extra.get('teaching'):
        side.append(f'<section class="course-section" id="teaching"><h3>Teaching in term {extra["term"]}</h3>{extra["teaching"]}</section>')
    layout = 'course-overview-grid' if side else 'course-overview-grid solo'
    aside = f'<aside>{"".join(side)}</aside>' if side else ''
    return f'<div class="{layout}"><div>{"".join(main)}</div>{aside}</div>'


def replacement_notice(course, courses):
    """A code change, stated at the top of both course pages."""
    def link(ref):
        return f'<a href="../{ref}/">{courses[ref]["code"]}</a>'
    if course.get('replaced_by'):
        new = course['replaced_by']
        return (f'<div class="replace-notice old-code" role="note"><strong>{course["code"]} is an old course code. It has been replaced by {link(new)}.</strong>'
                f'<p>It is the same course under a new code. Degree plans now list {courses[new]["code"]}.</p></div>')
    if course.get('replaces'):
        old = ' and '.join(link(ref) for ref in course['replaces'])
        codes = ' and '.join(courses[ref]['code'] for ref in course['replaces'])
        return (f'<div class="replace-notice new-code" role="note"><strong>{course["code"]} is the replacement for {old}.</strong>'
                f'<p>It is the same course under a new code, so material filed under {codes} still applies.</p></div>')
    return ''


def course_page(course, courses, extra=None):
    """One course: a header and one tab for every kind of material the course actually has."""
    extra = extra or {}
    cid = course['id']
    base = '../../'
    resources = course['resources']
    syllabi = course['syllabus_links']
    old_exams = [exam for exam in course['exams'] if exam_type(exam) != 'quiz']
    quizzes = [exam for exam in course['exams'] if exam_type(exam) == 'quiz']
    topics = [row for row in resources.get('other_resources', []) if row['title'].startswith(TOPIC_PREFIX)]
    other_files = [row for row in resources.get('other_resources', []) if row not in topics]
    distinct = len({key for exam in course['exams'] for key in exam['files'].get('mcq', {}).get('question_keys', [])})
    progress = progress_box(cid, distinct) if distinct else ''
    practice = practice_buttons(course)

    facts = []
    if course.get('credits') is not None:
        facts.append(f'{course["credits"]} credit hours')
    facts += [word for key, word in [('has_lab', 'Lab'), ('has_recitation', 'Recitation')] if course.get(key)]
    # The lecture syllabus leads; a lab or linked-course syllabus stays a quieter button beside it.
    latest = re.findall(r'<a [^>]*>[^<]*</a>|<button [^>]*>[^<]*</button>', syllabus_buttons(cid, syllabi, base, latest=True, placeholder=True))
    latest.sort(key=lambda item: '>Syllabus (' not in item)
    if latest and '>Syllabus (' in latest[0]:
        latest[0] = latest[0].replace('class="button quiet"', 'class="button primary"')
    buttons = ''.join(latest)
    buttons += (f'<button type="button" class="button" id="pin-course" data-course="{cid}" aria-pressed="false" hidden>Pin</button>')
    for group in sorted(course.get('telegram_groups', []), key=lambda item: -item.get('term', 0)):
        buttons += action(group['url'], 'Telegram group' + (f' ({group["term"]})' if 'term' in group else ''))
    meta = f'<p class="meta">{" · ".join(facts)}</p>' if facts else ''
    head = (f'<section class="page-intro course-intro dpt" data-dept="{course["department"]}"><div>'
            f'<h1><span class="course-code">{course["code"]}</span> <span class="course-name">{escape(course["title"])}</span></h1>{meta}</div>'
            f'<div class="card-actions">{buttons}</div></section>')

    tabs = [('overview', 'Overview', 0, overview_panel(course, courses, extra, other_files, progress), '')]

    def add(key, title, count, body, filters=''):
        tabs.append((key, title, count, body, filters))

    if old_exams or topics:
        body = []
        if old_exams:
            body.append(progress + practice)
            rows = ''.join(exam_row(course, base, exam) for exam in old_exams)
            if len(old_exams) >= TABLE_FROM:
                body.append(exam_table(old_exams) + f'<div class="exam-list tabled-source">{rows}</div>')
            else:
                body.append(f'<div class="exam-list">{rows}</div>')
            if any(any(fmt in exam['files'] for fmt in QUESTION_FORMATS) for exam in course['exams']):
                body.append('<p class="meta exam-hub-link"><a href="exams/">Read every old exam question with answers</a></p>')
        if topics:
            body.append(resource_box(cid, base, 'other_resources', [topic_row(course, row) for row in topics], 'Old questions by topic'))
        add('exams', 'Old exams', len(old_exams), ''.join(body))

    quiz_files = resources.get('quizzes', [])
    if quizzes or quiz_files:
        body = [] if old_exams else [progress + practice]
        playable = lambda exam: any(fmt in exam['files'] for fmt in QUESTION_FORMATS)
        for title, group in [('Interactive quizzes', [exam for exam in quizzes if playable(exam)]),
                             ('Old quizzes', [exam for exam in quizzes if not playable(exam)])]:
            if group:
                body.append(f'<section class="resource-group"><h3>{title}</h3><div class="exam-list">{"".join(exam_row(course, base, exam) for exam in group)}</div></section>')
        if quiz_files:
            body.append(resource_box(cid, base, 'quizzes', quiz_files, 'Quiz files'))
        add('quizzes', 'Quizzes', len(quizzes) + len(quiz_files), ''.join(body), term_filter('Quizzes', quiz_files))

    for key, title, field in [('homeworks', 'Homeworks', 'homeworks'), ('projects', 'Projects', 'projects')]:
        if resources.get(field):
            add(key, title, len(resources[field]), resource_box(cid, base, field, resources[field]), term_filter(title, resources[field]))

    lab_fields = [field for field in ('lab_reports', 'lab_quizzes') if resources.get(field)]
    lab_files = [row for field in lab_fields for row in resources[field]]
    if lab_files:
        body = ''.join(resource_box(cid, base, field, resources[field], RESOURCE_FIELDS[field]) for field in lab_fields)
        add('labs', 'Labs', len(lab_files), body, term_filter('Labs', lab_files))

    slides = resources.get('slides', []) + resources.get('presentations', [])
    if slides:
        body = ''.join(resource_box(cid, base, field, resources[field], 'Presentations' if field == 'presentations' else '')
                       for field in ('slides', 'presentations') if resources.get(field))
        add('slides', 'Slides', len(slides), body, term_filter('Slides', slides))
    if resources.get('books'):
        add('books', 'Books', len(resources['books']), resource_box(cid, base, 'books', resources['books']), term_filter('Books', resources['books']))

    if extra.get('lectures') or extra.get('labs') or extra.get('history'):
        add('sections', 'Sections', extra.get('lecture_count', 0) + extra.get('lab_count', 0),
            ''.join(extra.get(part) or '' for part in ('lectures', 'labs', 'history')))
    if resources.get('archive_notes'):
        add('archive-notes', 'Archive notes', 0, resource_box(cid, base, 'archive_notes', resources['archive_notes']))

    def dev(key):
        return ' data-dev-only' if key in DEV_ONLY_SECTIONS else ''

    links = ''.join(f'<a{dev(key)} href="#{key}">{title}{f" <small>{count}</small>" if count else ""}</a>'
                    for key, title, count, _, _ in tabs)
    nav = f'<nav class="course-nav dpt" data-dept="{course["department"]}" id="course-resource-nav" data-course="{cid}" aria-label="Course">{links}</nav>' if len(tabs) > 1 else ''
    panels = ''.join(
        f'<section class="resource-section" data-course-panel{dev(key)} id="{key}"><div class="panel-head"><h2>{title}</h2>{filters}</div>{body}'
        + ('<p class="meta term-empty" hidden>No files match this term.</p>' if filters else '') + '</section>'
        for key, title, _, body, filters in tabs)
    return head + replacement_notice(course, courses) + nav + panels


def statistics_page(course, plans, history=''):
    cid = course['id']
    matches = [(plan, item) for plan in plans for item in plan['courses'] if item['id'] == cid]
    major_count = len({plan['major_id'] for plan, _ in matches})
    major_label = 'major' if major_count == 1 else 'majors'
    parts = [
        '<section class="page-intro course-intro">',
        f'<h1>Course statistics</h1><p>{escape(course["title"])}</p></section>',
        '<section class="course-section"><h2>Majors that list this course</h2>',
    ]
    if matches:
        parts.append(f'<p class="meta">{major_count} {major_label} in the published plans covered by this archive.</p>')
        rows = []
        for plan, item in matches:
            details = f'{plan["option"]} · {plan["revision_label"]}'
            rows.append(f'<tr><th scope="row"><a href="{escape(plan["source_url"])}">{escape(plan["title"])}</a><small>{escape(details)}</small></th><td>{escape(item["credits"])}</td></tr>')
        parts.append('<div class="table-scroll"><table class="stats-table"><thead><tr><th scope="col">Major and plan</th><th scope="col">Credits</th></tr></thead><tbody>'+''.join(rows)+'</tbody></table></div>')
    else:
        parts.append('<p class="meta">This course does not appear as a named requirement in the plans covered by this archive.</p>')
    parts.append('</section>')
    elective_sources = [(plan, pool) for plan in plans for pool in plan['elective_pools'] if any(item['id'] == cid for item in pool['courses'])]
    if elective_sources:
        links = ''.join(f'<li><a href="{escape(pool["source_url"])}">{escape(plan["title"])} · {escape(pool["label"])}</a></li>' for plan,pool in elective_sources)
        parts.append(f'<section class="course-section"><h2>Listed as an elective</h2><ul>{links}</ul></section>')
    parts.append(history)
    if course.get('sections'):
        rows = []
        for record in sorted(course['sections'], key=lambda row: (-row['term'], row.get('type','Lecture'), row['section'])):
            source = local_link(cid, '../../../', record, 'Source')
            rows.append(f'<tr><td>{record["term"]}</td><th scope="row">{escape(record["section"])}</th><td>{escape(record.get("type","Lecture"))}</td><td>{escape(record["instructor"])}</td><td>{source}</td></tr>')
        parts.append('<section class="course-section"><h2>Archived sections</h2><div class="table-scroll"><table class="stats-table"><thead><tr><th scope="col">Term</th><th scope="col">Section</th><th scope="col">Type</th><th scope="col">Instructor</th><th scope="col">Source</th></tr></thead><tbody>'+''.join(rows)+'</tbody></table></div></section>')
    return ''.join(parts)


def card_summary(course):
    """One short line under a course title: what you will find inside."""
    exams = sum(1 for exam in course['exams'] if exam_type(exam) != 'quiz')
    found = []
    if exams:
        found.append(seo.plural(exams, 'exam'))
    if course['resources'].get('slides'):
        found.append('slides')
    if course['resources'].get('quizzes') or len(course['exams']) > exams:
        found.append('quizzes')
    if not found and course['syllabus_links']:
        found.append(f'syllabus {max(item["term"] for item in course["syllabus_links"])}')
    return ', '.join(found)


def filter_chip(name, value, label, dept='', title='', checked=False, kind='radio'):
    dot = '<span class="dot"></span>' if dept else ''
    colour = f' dpt" data-dept="{dept}' if dept else ''
    tip = f' title="{escape(title)}"' if title else ''
    return (f'<label class="filter-chip{colour}"{tip}><input type="{kind}" name="{name}" value="{value}"'
            f'{" checked" if checked else ""}><span>{dot}{escape(label)}</span></label>')


def catalog_page(courses, departments, majors, plans):
    memberships = defaultdict(set)
    for plan in plans:
        for course in plan['courses']:
            memberships[course['id']].add(plan['major_id'])
    cards = []
    index = {}
    used = set()
    for course in sorted(courses.values(), key=lambda c:(int(c['number']), c['department'])):
        if special_course(course['title']):
            continue
        cid = course['id']
        used.add(course['department'])
        groups = []
        titles = []
        if course['syllabus_links']:
            groups.append('syllabi')
        if course['exams']:
            groups.append('exams')
        if any('mcq' in exam['files'] for exam in course['exams']):
            groups.append('practice')
        if course['resources'].get('slides') or course['resources'].get('presentations'):
            groups.append('slides')
        for key in GROUPS:
            for field in GROUPS[key]:
                for resource in course['resources'].get(field, []):
                    titles.append({'title':resource['title'],'anchor':resource['anchor'],'category':field})
                    groups.append(key)
        titles += [{'title':exam['title']+' · exam','anchor':f'exam-{exam["term"]}-{exam["assessment"]}','category':'exams'} for exam in course['exams']]
        titles += [
            {'title': syllabus_label(item) +
                      (f' · {item["linked_course"].upper()}' if 'linked_course' in item else ''),
             'anchor': f'syllabus-{item["term"]}', 'category': 'syllabi'}
            for item in course['syllabus_links']
        ]
        titles += [{'title':f'Grade cutoffs ({cutoff["term"]})','anchor':'grade-cutoffs','category':'cutoffs'} for cutoff in course.get('cutoffs', [])]
        index[cid] = {**{key:course[key] for key in ('code','title','department')},'description':course.get('description',''),'groups':sorted(set(groups)),'majors':sorted(memberships[cid]),'resources':titles}
        summary = card_summary(course)
        has = f'<span class="card-has">{escape(summary)}</span>' if summary else ''
        if course.get('replaced_by'):
            has = f'<span class="code-mark old-code">Replaced by {courses[course["replaced_by"]]["code"]}</span>' + has
        elif course.get('replaces'):
            has = f'<span class="code-mark">Replaces {", ".join(courses[ref]["code"] for ref in course["replaces"])}</span>' + has
        cards.append(f'<a class="course-card dpt" data-dept="{course["department"]}" data-course="{cid}" href="courses/{cid}/"><span class="course-code">{course["code"]}</span><span class="card-title">{escape(course["title"])}</span>{has}</a>')

    major_chips = filter_chip('major', 'all', 'All majors', checked=True) + ''.join(
        filter_chip('major', m['id'], m['title']) for m in majors)
    department_chips = filter_chip('department', 'all', 'All', checked=True) + ''.join(
        filter_chip('department', code, code, dept=code, title=title) for code, title in departments.items() if code in used)
    flags = ''.join(filter_chip('has', value, label, kind='checkbox')
                    for value, label in [('exams', 'Old exams'), ('practice', 'Interactive practice'), ('slides', 'Slides'), ('syllabi', 'A syllabus')])
    content = f'''<h1 class="visually-hidden">KFUPM courses</h1>
<form class="catalog-filters" id="catalog-filters" role="search" hidden><div class="find-row"><input id="search" type="search" placeholder="Course code, name or file" aria-label="Find a course or resource" autocomplete="off"><button type="button" class="button" id="filter-toggle" aria-expanded="false" aria-controls="filter-panel">Filters</button></div>
<div class="filter-panel" id="filter-panel" hidden><fieldset><legend>Major</legend><div class="chips">{major_chips}</div></fieldset><fieldset><legend>Department</legend><div class="chips">{department_chips}</div></fieldset><fieldset><legend>Only courses with</legend><div class="chips">{flags}</div></fieldset><div class="panel-foot"><button type="button" class="button" id="reset-filters">Reset filters</button><button type="button" class="button primary" id="filter-done">Show {len(cards)} courses</button></div></div></form>
<div id="active-filters" class="chips"></div><div id="resume-slot"></div><div id="pins" class="pins" hidden></div>
<div class="results-bar"><h2>Courses</h2><p id="result-count" role="status">{len(cards)} courses</p></div><section id="resource-results" class="course-section" hidden></section><div id="course-grid" class="course-grid">{"".join(cards)}</div><p id="empty-state" class="notice" hidden>No course matches. Try a shorter code such as 202, or <button type="button" class="text-button" id="clear-search">clear the search and filters</button>.</p>'''
    return content, index


STATUSES = (
    ('empty', 'Empty', 'No syllabus and no other resources.'),
    ('syllabus', 'Syllabus only', 'A syllabus PDF, nothing else.'),
    ('partial', 'Partial', 'Has resources or a syllabus, but is missing the syllabus, a description or other resources.'),
    ('documented', 'Documented', 'Syllabus, other resources and a description are all present.'),
    ('complete', 'Complete', 'Documented, with interactive MCQ practice and chapter tags.'),
)
STATUS_KEYS = [key for key, _, _ in STATUSES]
STATUS_LABEL = {key: label for key, label, _ in STATUSES}


def course_signals(course):
    has_resources = bool(course['exams'] or course.get('cutoffs') or any(
        items for field, items in course['resources'].items() if field != 'archive_notes'))
    mcq = any('mcq' in exam['files'] for exam in course['exams'])
    return {
        'syllabus': bool(course['syllabi']), 'resources': has_resources, 'description': bool(course.get('description')),
        'interactive': mcq, 'chapters': bool(course.get('chapter_sets')) and mcq,
    }


def course_status(course):
    """Return (status key, list of what is still missing). The rules are printed on the dashboard."""
    sig = course_signals(course)
    if not sig['syllabus'] and not sig['resources']:
        return 'empty', ['syllabus', 'resources', 'description']
    if sig['syllabus'] and not sig['resources']:
        status = 'syllabus'
    elif sig['syllabus'] and sig['resources'] and sig['description']:
        status = 'complete' if sig['interactive'] and sig['chapters'] else 'documented'
    else:
        status = 'partial'
    missing = [name for name in ('syllabus', 'resources', 'description') if not sig[name]]
    if sig['resources'] and not sig['interactive'] and any(exam['files'] for exam in course['exams']):
        missing.append('interactive exam')
    if sig['interactive'] and not sig['chapters']:
        missing.append('chapter tags')
    return status, missing


def plan_demand(plans):
    """Map course id -> (number of degree plans that name it, sorted major ids)."""
    need = defaultdict(lambda: [0, set()])
    for plan in plans:
        for course in plan['courses']:
            need[course['id']][0] += 1
            need[course['id']][1].add(plan['major_id'])
    return {cid: (count, sorted(majors)) for cid, (count, majors) in need.items()}


def donut_svg(counts, total):
    import math
    radius, width, cx, cy = 80, 30, 110, 110
    parts, angle = [], -math.pi / 2
    for key in STATUS_KEYS:
        value = counts[key]
        if not value:
            continue
        sweep = 2 * math.pi * value / total
        if value == total:
            parts.append(f'<circle class="st-{key}" cx="{cx}" cy="{cy}" r="{radius}" fill="none" stroke-width="{width}"><title>{STATUS_LABEL[key]}: {value}</title></circle>')
            break
        x1, y1 = cx + radius * math.cos(angle), cy + radius * math.sin(angle)
        angle += sweep
        x2, y2 = cx + radius * math.cos(angle), cy + radius * math.sin(angle)
        large = 1 if sweep > math.pi else 0
        parts.append(f'<path class="st-{key}" d="M{x1:.2f} {y1:.2f}A{radius} {radius} 0 {large} 1 {x2:.2f} {y2:.2f}" fill="none" stroke-width="{width}"><title>{STATUS_LABEL[key]}: {value}</title></path>')
    done = counts['documented'] + counts['complete']
    return (f'<svg class="chart donut" viewBox="0 0 220 220" role="img" aria-label="Courses by status: {done} of {total} documented or complete">'
            + ''.join(parts)
            + f'<text x="{cx}" y="{cy - 2}" text-anchor="middle" class="chart-big">{done}</text><text x="{cx}" y="{cy + 18}" text-anchor="middle" class="chart-small">of {total} documented</text></svg>')


def legend_html():
    return '<ul class="chart-legend">' + ''.join(f'<li><span class="swatch st-{key}"></span>{label}</li>' for key, label, _ in STATUSES) + '</ul>'


def department_bars(by_department, statuses, departments):
    rows = sorted(by_department, key=lambda code: (-len(by_department[code]), code))
    label_w, bar_w, row_h = 64, 560, 22
    parts = []
    for index, code in enumerate(rows):
        records = by_department[code]
        y = index * row_h
        x = label_w
        parts.append(f'<text x="{label_w - 8}" y="{y + 15}" text-anchor="end" class="chart-small">{escape(code)}</text>')
        for key in STATUS_KEYS:
            count = sum(1 for course in records if statuses[course['id']][0] == key)
            if not count:
                continue
            width = bar_w * count / max(len(by_department[c]) for c in rows)
            parts.append(f'<rect class="st-{key}" x="{x:.1f}" y="{y + 3}" width="{max(width - 2, 1):.1f}" height="14" rx="3"><title>{escape(departments[code])} · {STATUS_LABEL[key]}: {count}</title></rect>')
            x += width
        parts.append(f'<text x="{x + 4:.1f}" y="{y + 15}" class="chart-small">{len(records)}</text>')
    return (f'<svg class="chart bars" viewBox="0 0 {label_w + bar_w + 40} {len(rows) * row_h}" role="img" aria-label="Courses by status for each department">'
            + ''.join(parts) + '</svg>')


def course_heatmap(by_department, statuses, departments):
    cell, gap, label_w = 14, 3, 56
    rows = sorted(by_department, key=lambda code: (-len(by_department[code]), code))
    longest = max(len(by_department[code]) for code in rows)
    parts = []
    for index, code in enumerate(rows):
        y = index * (cell + gap + 3)
        parts.append(f'<text x="{label_w - 8}" y="{y + 11}" text-anchor="end" class="chart-small">{escape(code)}</text>')
        for column, course in enumerate(sorted(by_department[code], key=lambda item: int(item['number']))):
            status, missing = statuses[course['id']]
            note = f' · missing {", ".join(missing)}' if missing else ''
            parts.append(f'<a href="../courses/{course["id"]}/"><rect class="st-{status}" x="{label_w + column * (cell + gap)}" y="{y}" width="{cell}" height="{cell}" rx="3"><title>{course["code"]} · {STATUS_LABEL[status]}{escape(note)}</title></rect></a>')
    width = label_w + longest * (cell + gap)
    return f'<svg class="chart heatmap" viewBox="0 0 {width} {len(rows) * (cell + gap + 3)}" width="{width}" role="img" aria-label="Every course colored by status, one row per department">' + ''.join(parts) + '</svg>'


def roadmap_lists(path):
    """The to-do and reminder lists of ROADMAP.md, shown on the completion page."""
    text = path.read_text(encoding='utf-8') if path.is_file() else ''
    out = []
    for heading in ('Next to do', 'Reminders'):
        match = re.search(rf'^## {heading}\n(.*?)(?=^## |\Z)', text, re.M | re.S)
        items = [line[2:] for line in (match[1].splitlines() if match else []) if line.startswith('- ')]
        if items:
            body = '\n'.join('- ' + item.replace('[ ] ', '').replace('[x] ', 'Done: ') for item in items)
            out.append(f'<h2>{heading}</h2><div class="markdown">{mdlite.render(body, lambda target: target)}</div>')
    return f'<section class="course-section completion-todo">{"".join(out)}</section>' if out else ''


def completion_page(courses, departments, plans=(), majors=(), todo=''):
    by_department = defaultdict(list)
    for course in courses.values():
        by_department[course['department']].append(course)
    statuses = {cid: course_status(course) for cid, course in courses.items()}
    demand = plan_demand(plans)

    def counts(records):
        with_syllabi = sum(bool(course['syllabi']) for course in records)
        with_resources = sum(course_signals(course)['resources'] for course in records)
        return len(records), with_syllabi, with_resources

    labels = ('Total courses', 'With syllabi', 'With other resources')
    total, syllabi, resources = counts(courses.values())
    cards = ''.join(
        f'<div><dt>{label}</dt><dd>{value:,}</dd></div>'
        for label, value in zip(labels, (total, syllabi, resources))
    )
    status_counts = {key: sum(1 for status, _ in statuses.values() if status == key) for key in STATUS_KEYS}
    status_table = ''.join(f'<tr><th scope="row"><span class="swatch st-{key}"></span>{label}</th><td>{status_counts[key]}</td><td>{escape(rule)}</td></tr>' for key, label, rule in STATUSES)
    dept_rows = ''.join(
        f'<tr><th scope="row"><span class="mini-code">{escape(code)}</span></th>' + ''.join(f'<td>{sum(1 for course in by_department[code] if statuses[course["id"]][0] == key)}</td>' for key in STATUS_KEYS) + '</tr>'
        for code in sorted(by_department))
    dept_heads = ''.join(f'<th scope="col">{label}</th>' for _, label, _ in STATUSES)
    major_names = {major['id']: major['title'] for major in majors}
    major_options = ''.join(f'<option value="{escape(mid)}">{escape(title)}</option>' for mid, title in sorted(major_names.items(), key=lambda item: item[1]))
    levels = defaultdict(list)
    for cid, course in courses.items():
        levels[course['number'][0]].append((course['code'], cid, course))
    toggles = ''.join(f'<label><input type="checkbox" value="{level}" checked> Level {level}</label>' for level in sorted(levels))
    blocks = ''
    for level in sorted(levels):
        tiles = ''.join(
            f'<li data-status="{statuses[cid][0]}" data-majors="{" ".join(demand.get(cid, (0, []))[1])}">'
            f'<a href="../courses/{cid}/" title="{escape(course["title"])}. {STATUS_LABEL[statuses[cid][0]]}'
            f'{"; missing " + escape(", ".join(statuses[cid][1])) if statuses[cid][1] else ""}">'
            f'<span class="swatch st-{statuses[cid][0]}"></span>{code}</a></li>'
            for code, cid, course in sorted(levels[level], key=lambda item: item[:2]))
        done = sum(statuses[cid][0] == 'complete' for _, cid, _ in levels[level])
        blocks += (f'<div class="level-block" data-level="{level}"><h3>Level {level}</h3>'
                   f'<p class="meta level-count">{done} of {len(levels[level])} complete</p><ul class="level-courses">{tiles}</ul></div>')
    return f'''<section class="page-intro" data-non-dev><h1>Developers only</h1><p>Archive completion is a maintainer view and is not available in the public site.</p></section>
<div data-dev-only>
<section class="page-intro"><h1>Archive completion</h1></section>
<dl class="completion-summary">{cards}</dl>
<p class="meta">Other resources include exams, quizzes, coursework, reading lists, and grade cutoffs. Syllabus totals count courses with their own PDF.</p>
{todo}
<section class="course-section completion-levels" aria-labelledby="by-level">
<h2 id="by-level">By level</h2>
<div class="setup-fields"><fieldset id="level-toggles"><legend>Levels</legend>{toggles}</fieldset><label><span>Major</span><select id="level-major"><option value="">All majors</option>{major_options}</select></label></div>
<p id="level-total" aria-live="polite"></p>
{legend_html()}
{blocks}
</section>
<section class="course-section completion-status" aria-labelledby="by-status">
<h2 id="by-status">Course status</h2>
<div class="chart-row">{donut_svg(status_counts, total)}<div>{legend_html()}
<div class="table-scroll"><table class="stats-table"><thead><tr><th scope="col">Status</th><th scope="col">Courses</th><th scope="col">Rule</th></tr></thead><tbody>{status_table}</tbody></table></div></div></div>
</section>
<section class="course-section completion-charts" aria-labelledby="charts">
<h2 id="charts">Status by department</h2>
{legend_html()}
<div class="table-scroll chart-scroll" tabindex="0">{department_bars(by_department, statuses, departments)}</div>
<details><summary>Show as a table</summary><div class="table-scroll"><table class="stats-table"><thead><tr><th scope="col">Department</th>{dept_heads}</tr></thead><tbody>{dept_rows}</tbody></table></div></details>
<h2>Every course</h2>
<p class="meta">Each square is a course; select one to open it. Rows are departments, largest first.</p>
<div class="table-scroll chart-scroll" tabindex="0">{course_heatmap(by_department, statuses, departments)}</div>
</section>
</div>'''


def load_terms(root, courses):
    """Validate data/terms/<term>.json files (none are required) and return {term: {course_id: {date, time, note}}}."""
    terms = {}
    folder = root / 'data' / 'terms'
    for path in sorted(folder.glob('*.json')) if folder.is_dir() else []:
        require(TERM.fullmatch(path.stem), f'{path}: file name must be a three-digit term code')
        record = read_json(path)
        require(isinstance(record, dict) and record.get('term') == int(path.stem), f'{path}: "term" must match the file name')
        require(record.get('source_url') is None or web_url(record['source_url']), f'{path}: invalid source_url')
        finals = record.get('finals', [])
        require(isinstance(finals, list), f'{path}: finals must be an array')
        rows = {}
        for item in finals:
            require(isinstance(item, dict) and item.get('course_id') in courses and item['course_id'] not in rows, f'{path}: unknown or duplicate course in finals')
            require(isinstance(item.get('date'), str) and re.fullmatch(r'\d{4}-\d{2}-\d{2}', item['date']), f'{path}: {item["course_id"]} needs an ISO date')
            try:
                datetime.date.fromisoformat(item['date'])
            except ValueError:
                raise CatalogError(f'{path}: {item["course_id"]} has an impossible date') from None
            require(item.get('time') is None or re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d', str(item['time'])), f'{path}: invalid time')
            require(item.get('note') is None or isinstance(item['note'], str), f'{path}: invalid note')
            rows[item['course_id']] = {key: item[key] for key in ('date', 'time', 'note') if item.get(key)}
        terms[int(path.stem)] = {'source_url': record.get('source_url'), 'finals': rows}
    return terms


def current_term(courses, site=None):
    """The term set in site.json, else the newest syllabus term."""
    if site and site.get('current_term'):
        return site['current_term']
    return max((item['term'] for course in courses.values() for item in course['syllabi']), default=None)


def profile_data(courses, majors, plans):
    """What the Profile and My courses pages need: degree plans by semester and compact course info."""
    plan_rows = {}
    for plan in plans:
        semesters = [[] for _ in range(8)]
        for course in plan['courses']:
            match = re.fullmatch(r'Year (\d) · Semester ([12])', course['semester'])
            if match and not course.get('special'):
                index = (int(match[1]) - 1) * 2 + int(match[2]) - 1
                semesters[index].append({key: course[key] for key in ('id', 'code', 'title', 'credits')})
        plan_rows[plan['id']] = {key: plan[key] for key in ('id', 'major_id', 'option', 'revision_label', 'source_url')} | {'semesters': semesters}
    needed = set(courses)  # any archived course can be added to My courses
    info = {}
    for cid in sorted(needed):
        course = courses[cid]
        lecture = sorted((item for item in course['syllabi'] if not item['lab']), key=lambda item: -item['term'])
        mcq_keys = {key for exam in course['exams'] for key in exam['files'].get('mcq', {}).get('question_keys', [])}
        info[cid] = {
            'code': course['code'], 'title': course['title'], 'credits': course.get('credits'), 'source_url': course['source_url'],
            'syllabus': course_file_url(cid, lecture[0]['file']) if lecture else None,
            'syllabus_term': lecture[0]['term'] if lecture else None,
            'telegram': [group['url'] for group in sorted(course.get('telegram_groups', []), key=lambda item: -item.get('term', 0))],
            'exams': len([exam for exam in course['exams'] if any(fmt in exam['files'] for fmt in QUESTION_FORMATS)]),
            'distinct': len(mcq_keys),
            'links': [{'title': book['title'], 'url': book['url']} for book in course['resources'].get('books', []) if book.get('url') and not book.get('file')],
        }
    return {
        'majors': [{'id': major['id'], 'title': major['title'], 'plans': list(major['plan_ids'])} for major in majors],
        'plans': plan_rows, 'info': info,
    }


STUDY_PAGES = {'mistakes', 'my-courses', 'profile', 'completion'}


def study_courses(courses):
    """Courses with archived exams, in the shape the study pages need (mistakes, saved questions, My courses)."""
    result = {}
    for cid, course in courses.items():
        exams = [
            {'key': f'{exam["term"]}-{exam["assessment"]}', 'title': exam['title'], 'chapter_set': exam.get('chapter_set', ''),
             'mcq': 'mcq' in exam['files'], 'files': sorted(fmt for fmt in exam['files'] if fmt in ('mcq', 'written', 'programming'))}
            for exam in course['exams'] if any(fmt in exam['files'] for fmt in ('mcq', 'written', 'programming'))
        ]
        if exams:
            chapter_sets = {key: {'title': value['title'], 'chapters': value.get('chapters', {})} for key, value in course.get('chapter_sets', {}).items()}
            result[cid] = {'code': course['code'], 'title': course['title'], 'exams': exams, 'chapter_sets': chapter_sets}
    return result


INDEXED_KINDS = ('course', 'statistics', 'department', 'major', 'exam-hub', 'exam-static')


def listed_courses(courses):
    return [course for course in courses.values() if not special_course(course['title'])]


def interactive_count(course):
    return sum(exam['files']['mcq']['count'] for exam in course['exams'] if 'mcq' in exam['files'])


def course_facts(course):
    syllabi = len({item['term'] for item in course['syllabus_links']})
    exams = len(course['exams'])
    parts = []
    if syllabi:
        parts.append(seo.plural(syllabi, 'syllabus', 'syllabi'))
    if exams:
        practice = interactive_count(course)
        parts.append(seo.plural(exams, 'old exam') + (f' with {practice} interactive MCQs' if practice else ''))
    other = sum(len(items) for field, items in course['resources'].items() if field not in ('archive_notes', 'exams'))
    if other:
        parts.append(seo.plural(other, 'other resource'))
    if course.get('cutoffs'):
        parts.append('grade cutoffs')
    return parts


def course_description(course):
    facts = course_facts(course)
    lead = f'{course["code"]} {course["title"]} at KFUPM'
    if facts:
        return seo.trim(f'{lead}: ' + ', '.join(facts) + '. From Muaath KFUPM Archive (MKA).', 158)
    return seo.trim(f'{lead}: course page with the official bulletin link. Syllabi and exams are added as they are archived.', 158)


def home_description(courses):
    listed = listed_courses(courses)
    syllabi = sum(len({item['term'] for item in course['syllabus_links']}) for course in listed)
    exams = sum(len(course['exams']) for course in listed)
    practice = sum(interactive_count(course) for course in listed)
    return seo.trim(f'Browse {len(listed)} KFUPM courses with {syllabi} syllabi and {exams} old exams, practice {practice} interactive questions, and compare degree plans.', 158)


def exam_key(exam):
    return f'{exam["term"]}-{exam["assessment"]}'


def course_crumbs(course, departments, *tail, department_pages=None):
    code = course['department']
    trail = [('Courses', '')]
    if department_pages is None or code in department_pages:
        trail.append((departments[code], f'departments/{code.lower()}/'))
    return [*trail, (course['code'], f'courses/{course["id"]}/'), *tail]


def course_node(course, site, url):
    node = {
        '@type': 'Course', '@id': url + '#course', 'name': course['title'], 'courseCode': course['code'],
        'description': course_description(course), 'url': url, 'inLanguage': 'en',
        'provider': {'@type': 'CollegeOrUniversity', 'name': site['university_name']},
    }
    if course.get('credits') is not None:
        node['numberOfCredits'] = course['credits']
    return node


def item_list(entries, site_url):
    return {'@type': 'ItemList', 'numberOfItems': len(entries), 'itemListElement': [
        {'@type': 'ListItem', 'position': index, 'name': name, 'url': site_url + path} for index, (name, path) in enumerate(entries[:100], 1)
    ]}


def course_list_html(courses, base):
    rows = []
    for course in sorted(courses, key=lambda item: (item['department'], int(item['number']))):
        facts = ' · '.join(([f'{course["credits"]} cr.'] if course.get('credits') is not None else []) + course_facts(course))
        rows.append(f'<li><a href="{base}courses/{course["id"]}/"><span class="mini-code">{course["code"]}</span><span>{escape(course["title"])}</span></a>{f"<small>{escape(facts)}</small>" if facts else ""}</li>')
    return '<ul class="compare-list course-index">' + ''.join(rows) + '</ul>'


def departments_hub(groups, departments):
    rows = ''.join(
        f'<li><a href="{code.lower()}/"><span class="mini-code">{code}</span><span>{escape(departments[code])}</span></a><small>{seo.plural(len(items), "course")}</small></li>'
        for code, items in sorted(groups.items()))
    description = f'Browse KFUPM courses by department: {len(groups)} departments, {sum(len(items) for items in groups.values())} courses with syllabi and old exams.'
    content = f'<section class="page-intro"><h1>KFUPM departments</h1><p>{escape(description)}</p></section><section class="course-section"><ul class="compare-list course-index">{rows}</ul></section>'
    return content, seo.trim(description, 158)


def department_page(code, name, items, majors, base):
    facts = []
    syllabi = sum(len({item['term'] for item in course['syllabus_links']}) for course in items)
    exams = sum(len(course['exams']) for course in items)
    if syllabi:
        facts.append(seo.plural(syllabi, 'syllabus', 'syllabi'))
    if exams:
        facts.append(seo.plural(exams, 'old exam'))
    description = seo.trim(f'{name} ({code}) at KFUPM: {seo.plural(len(items), "course")}' + (' with ' + ' and '.join(facts) if facts else '') + ', plus the degree plans that use them.', 158)
    related = [major for major in majors if major['department'] == code]
    links = ''.join(f'<li><a href="{base}majors/{major["id"]}/"><span class="mini-code">{major["id"].upper()}</span><span>{escape(major["title"])} degree plan</span></a></li>' for major in related)
    plans = f'<section class="course-section"><h2>Degree plans</h2><ul class="compare-list">{links}</ul></section>' if links else ''
    content = f'<section class="page-intro"><h1>{escape(name)} courses</h1><p>{escape(description)}</p></section>{plans}<section class="course-section"><h2>Courses</h2>{course_list_html(items, base)}</section>'
    return content, description


def majors_hub(majors, plans):
    rows = []
    for major in majors:
        count = len({course['id'] for plan in plans if plan['major_id'] == major['id'] for course in plan['courses']})
        rows.append(f'<li><a href="{major["id"]}/"><span class="mini-code">{major["id"].upper()}</span><span>{escape(major["title"])}</span></a><small>{seo.plural(count, "course")}</small></li>')
    description = f'Degree plans for {len(majors)} KFUPM majors, with every named course linked to its syllabi and old exams.'
    content = f'<section class="page-intro"><h1>KFUPM majors and degree plans</h1><p>{escape(description)}</p><a class="button quiet" href="../compare/">Compare two majors</a></section><section class="course-section"><ul class="compare-list course-index">{"".join(rows)}</ul></section>'
    return content, seo.trim(description, 158)


def major_page(major, plans, courses, base):
    mine = [plan for plan in plans if plan['major_id'] == major['id']]
    named = {course['id'] for plan in mine for course in plan['courses']}
    first = mine[0]
    description = seo.trim(f'{major["title"]} ({major["id"].upper()}) degree plan at KFUPM: {len(named)} named courses and {first["credits"]} credit hours ({first["revision_label"]}), each linked to syllabi and old exams.', 158)
    sections = []
    for plan in mine:
        semesters = {}
        for course in plan['courses']:
            semesters.setdefault(course['semester'], []).append(course)
        blocks = ''.join(
            f'<section class="semester-block"><h3>{escape(label)}</h3><ul class="compare-list">' + ''.join(
                f'<li><a href="{base}courses/{course["id"]}/"><span class="mini-code">{course["code"]}</span><span>{escape(course["title"])}</span></a><small>{course["credits"]} cr.</small></li>'
                for course in rows) + '</ul></section>'
            for label, rows in sorted(semesters.items()))
        slots = [f'{slot["code"]} {slot["label"]}' for slot in plan['elective_slots']]
        electives = f'<p class="meta">Elective slots: {escape("; ".join(slots))}.</p>' if slots else ''
        sections.append(f'<section class="course-section"><h2>{escape(plan["option"])} · {escape(plan["revision_label"])}</h2><p class="meta">{plan["credits"]} credit hours · <a href="{escape(plan["source_url"])}">Official plan</a></p>{blocks}{electives}</section>')
    content = f'<section class="page-intro"><h1>{escape(major["title"])} degree plan</h1><p>{escape(description)}</p><a class="button quiet" href="{base}compare/?left={mine[0]["id"]}">Compare with another major</a></section>{"".join(sections)}'
    return content, description


def read_question_file(root, cid, relative):
    return read_json(archive_course_dir(root, cid) / relative)


def exam_hub_page(course, base):
    rows = []
    for exam in course['exams']:
        formats = [fmt for fmt in QUESTION_FORMATS if fmt in exam['files']]
        if not formats:
            continue
        counts = ', '.join(f'{exam["files"][fmt]["count"]} {fmt if fmt != "mcq" else "MCQs"}' for fmt in formats)
        rows.append(f'<li><a href="{exam_key(exam)}/"><span class="mini-code">{exam_key(exam)}</span><span>{escape(exam["title"])}</span></a><small>{escape(counts)}</small></li>')
    description = seo.trim(f'{course["code"]} {course["title"]} old exam questions with answers: {seo.plural(len(rows), "exam")}, {interactive_count(course)} interactive multiple-choice questions.', 158)
    content = (f'<section class="page-intro"><h1>{course["code"]} old exam questions</h1><p>{escape(description)}</p>'
               f'<div class="card-actions"><a class="button primary" href="../exam/?mode=infinite">Practice interactively</a><a class="button quiet" href="../">Course page</a></div></section>'
               f'<section class="course-section"><ul class="compare-list course-index">{"".join(rows)}</ul></section>')
    return content, description


def exam_static_page(root, course, exam, base):
    """A crawlable copy of one old exam: every question, its options, the answer and any worked solution."""
    cid = course['id']
    key = exam_key(exam)
    page_dir = f'courses/{cid}/exams/{key}'
    sections = []
    total = 0
    for fmt in QUESTION_FORMATS:
        entry = exam['files'].get(fmt)
        if not entry:
            continue
        questions = read_question_file(root, cid, entry['file'])
        ids = entry['question_ids']
        resolve = mdlite.image_resolver(archive_course_dir(root, cid)/'old_exams', page_dir, f'courses/{cid}/old_exams')
        render = lambda text: mdlite.render(text, resolve)
        rows = []
        for index, question in enumerate(questions):
            body = f'<div class="markdown">{render(question["question_text"])}</div>'
            if fmt == 'mcq':
                options = ''.join(f'<li>{render(option)}</li>' for option in question['options'])
                letter = chr(65 + question['correct_index']) if question['correct_index'] < 26 else str(question['correct_index'] + 1)
                notes = ''.join(f'<div class="markdown">{render(text)}</div>' for text in question.get('explanation', []))
                body += f'<ol type="A" class="static-options">{options}</ol><details class="solution"><summary>Show answer</summary><p><strong>Answer: {letter}.</strong></p><div class="markdown">{render(question["options"][question["correct_index"]])}</div>{notes}</details>'
            else:
                body += f'<details class="solution"><summary>Show solution</summary><div class="markdown">{render(question["solution"])}</div></details>'
            section_note = f'<p class="meta">Section {escape(question["section"])}</p>' if question.get('section') else ''
            rows.append(f'<li class="static-question" id="q-{ids[index]}">{section_note}{body}</li>')
        total += len(questions)
        heading = {'mcq': 'Multiple-choice questions', 'written': 'Written questions', 'programming': 'Programming questions'}[fmt]
        sections.append(f'<section class="course-section"><h2>{heading}</h2><ol class="static-questions">{"".join(rows)}</ol></section>')
    first = next(fmt for fmt in QUESTION_FORMATS if fmt in exam['files'])
    pdfs = []
    for fmt, label in [('paper', 'Exam PDF'), ('source', 'Original PDF'), ('solution', 'Solution PDF')]:
        if fmt in exam['files']:
            pdfs.append(f'<a class="button quiet" href="{base}{course_file_url(cid, exam["files"][fmt]["file"])}" download="{download_name(cid, exam["files"][fmt]["file"])}">{label}</a>')
    description = seo.trim(f'{course["code"]} {exam["title"]}: {seo.plural(total, "question")} with answers from the KFUPM old exam archive. Read them here or practice interactively.', 158)
    content = (f'<section class="page-intro"><h1>{course["code"]} {escape(exam["title"])} questions and answers</h1><p>{escape(description)}</p>'
               f'<div class="card-actions"><a class="button primary" href="../../exam/?{escape(urlencode({"exam": key, "format": first}))}">Practice this old exam</a>{"".join(pdfs)}<a class="button quiet" href="../">All {course["code"]} exams</a></div></section>{"".join(sections)}')
    return content, description, total


def feedback_link(site):
    """Menu link to the feedback form; shown only once data/site.json has a feedback_url."""
    link = site.get('feedback_url')
    return f'<a href="{escape(link)}" target="_blank" rel="noopener">Send feedback</a>' if link else ''


def service_worker(root, assets, stamp):
    core = ['./', *assets.values(), 'assets/fonts/ibm-plex-sans-latin-400-normal.woff2',
            'assets/fonts/ibm-plex-sans-latin-600-normal.woff2', 'search-index.json', 'majors.json']
    template = (root/'assets'/'sw.template.js').read_text(encoding='utf-8')
    return template.replace('__VERSION__', stamp).replace('__CORE__', json.dumps(core))


CATALOG_PAGES = ('catalog', 'exam', 'course', 'statistics', 'department', 'major', 'exam-hub', 'exam-static')


def navigation(page, site, base):
    """(top navigation, hidden menu, phone tab bar). Saved and the account live in the menu, not the bar."""
    current = 'catalog' if page in CATALOG_PAGES else page

    def link(name, href, label, extra=''):
        here = ' aria-current="page"' if current == name else ''
        return f'<a href="{href}"{here}{extra}>{label}</a>'

    instructors_link = link('instructors', base + 'instructors/', 'Instructors') if site.get('has_instructors') else ''
    courses = link('catalog', base or './', 'Courses')
    planner_link = link('planner', base + 'planner/', 'Schedule planner')
    top = courses + instructors_link + planner_link + link('compare', base + 'compare/', 'Compare majors')
    menu = ''.join((
        link('planner', base + 'planner/', 'Schedule planner', ' class="menu-phone"'),
        link('compare', base + 'compare/', 'Compare majors', ' class="menu-phone"'),
        link('saved', base + 'saved/', 'Saved'),
        link('mistakes', base + 'mistakes/', 'Mistakes', ' hidden data-needs-mistakes'),
        link('my-courses', base + 'my-courses/', 'My courses', ' data-dev-only'),
        link('completion', base + 'completion/', 'Completion', ' data-dev-only'),
        link('department', base + 'departments/', 'Departments'),
        link('major', base + 'majors/', 'Majors'),
        f'<a href="{escape(site["telegram_url"])}" target="_blank" rel="noopener">Contact me on Telegram</a>',
        feedback_link(site),
    ))
    tabs = (courses + '<button type="button" data-search>Search</button>' + instructors_link
            + '<button type="button" data-menu aria-expanded="false" aria-controls="site-menu">More</button>')
    return top, menu, tabs


def analytics_tag(site):
    if not (ga := site.get('google_analytics_id')):
        return ''
    return f'<script async src="https://www.googletagmanager.com/gtag/js?id={ga}"></script><script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments)}}gtag("js",new Date());gtag("config","{ga}");</script>'


def shell(root, assets, page, title, content, site, base='', data=None, canonical='', desc=None, noindex=False, crumbs=None, nodes=()):
    canonical = site['url'].rstrip('/') + '/' + canonical
    desc = desc or site['description']
    metadata = seo.graph(site, page=page, title=title, description=desc, url=canonical, crumbs=crumbs, nodes=nodes)
    if crumbs and len(crumbs) > 1:
        content = seo.crumbs_html(crumbs, base) + content
    analytics = analytics_tag(site)
    verification = f'<meta name="google-site-verification" content="{escape(site["google_site_verification"])}">' if site.get('google_site_verification') else ''
    scripts = ''
    if page == 'exam-static':
        scripts = f'<script src="{base}{assets["MATH_CONFIG"]}"></script><script id="mathjax-script" defer src="{base}assets/vendor/mathjax-tex-svg.js"></script>'
    if page=='exam':
        scripts = f'<script defer src="{base}assets/vendor/marked.umd.js"></script><script src="{base}{assets["MATH_CONFIG"]}"></script><script id="mathjax-script" defer src="{base}assets/vendor/mathjax-tex-svg.js"></script><script defer src="{base}{assets["REPORT"]}"></script><script defer src="{base}{assets["EXAM"]}"></script>'
    if page in STUDY_PAGES:
        scripts += f'<script defer src="{base}{assets["STUDY"]}"></script>'
    nav, menu, tabs = navigation(page, site, base)
    tokens = {'TITLE':escape(title),'SITE_NAME':escape(site['title']),'DESCRIPTION':escape(desc),'ROOT':base,'DATA_ROOT':base or './','CANONICAL':escape(canonical),'PAGE':page,'OGIMAGE':escape(site['url'].rstrip('/')+'/assets/social-card.png'),'JSONLD':json_script(metadata),'ANALYTICS':analytics,'VERIFICATION':verification,'NAV':nav,'MENU':menu,'TABS':tabs,'CONTENT':content,'BOOT':json_script(data or {}),'SCRIPTS':scripts,'ROBOTS':'<meta name="robots" content="noindex,follow">' if noindex else ''}
    tokens.update(assets)
    template = (root/'layouts/base.html').read_text(encoding='utf-8')
    return re.sub(r'\{\{([A-Z_]+)\}\}', lambda match:tokens[match[1]], template)


def redirect(output, old, new, label='the course archive'):
    path = output / old
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="robots" content="noindex,follow"><meta http-equiv="refresh" content="0;url={escape(new)}"><title>Redirecting</title><a href="{escape(new)}">Continue to {escape(label)}</a></html>',encoding='utf-8')


def fingerprint_assets(output):
    """Publish names tied to the CSS and JS bytes used by this release."""
    names = {'STYLE':'style.css','STORE':'store.js','REPORT':'report.js','STUDY':'study.js','PALETTE':'palette.js','LOGIN':'login.js','APP':'app.js','EXAM':'exam.js','MATH_CONFIG':'math-config.js'}
    paths = {}
    for token, name in names.items():
        source = output/'assets'/name
        contents = source.read_bytes()
        digest = hashlib.sha256(contents).hexdigest()[:16]
        filename = f'{source.stem}.{digest}{source.suffix}'
        (source.parent/filename).write_bytes(contents)
        paths[token] = 'assets/'+filename
    return paths


def course_extra(cid, plans, opens, current, checked, offerings, current_sections, history, directory):
    """Everything on a course page that does not come from the course itself."""
    base = '../../'
    listing = [plan for plan in plans if any(item['id'] == cid for item in plan['courses'])]
    extra = {'term': current, 'opens': opens.get(cid, []), 'majors': sorted({plan['title'] for plan in listing}),
             'all_majors': {plan['major_id'] for plan in listing} == {plan['major_id'] for plan in plans}}
    if current in offerings:
        now = current_sections.get(cid, [])
        labs = [row for row in now if 'Lab' in (row.get('type') or '')]
        lectures = [row for row in now if row not in labs]
        if lectures:
            extra['lectures'] = instructors.course_sections(lectures, current, checked, directory, base)
            extra['lecture_count'] = len(lectures)
        if labs:
            extra['labs'] = instructors.course_sections(labs, current, checked, directory, base, anchor='lab-sections', heading='Lab sections')
            extra['lab_count'] = len(labs)
        teaching = {}
        for row in now:
            for raw in row.get('instructors') or []:
                if name := instructors.display_name(raw or ''):
                    teaching.setdefault(name, []).append(row.get('section') or '')
        lines = []
        for name, numbers in sorted(teaching.items()):
            slug = directory.slug(name)
            who = f'<a href="{base}instructors/{slug}/">{escape(name)}</a>' if slug else escape(name)
            lines.append(f'<li>{who}<span class="meta">{escape(", ".join(sorted(numbers)))}</span></li>')
        if lines:
            extra['teaching'] = f'<ul class="major-list">{"".join(lines)}</ul>'
    earlier = {term: rows for term, rows in history.get(cid, {}).items() if term != current}
    if earlier:
        extra['history'] = instructors.course_history(earlier, directory, base, anchor='earlier-terms', heading='Earlier terms')
    return extra


def build(root=ROOT):
    site, departments, courses, majors, plans = load(root)
    current = current_term(courses, site)
    checked, offerings = instructors.load_terms(root)
    hidden = {path['department'].lower() + path['number'] for path in read_json(root/'data'/'courses.json') if path.get('old')}
    directory = instructors.Directory(offerings, hidden)
    bios = instructors.load_bios(root, directory, require)
    site = {**site, 'has_instructors': bool(directory.people)}
    current_sections = defaultdict(list)
    for section in offerings.get(current, []):
        current_sections[section['code'].lower()].append(section)
    history = defaultdict(lambda: defaultdict(list))
    for term, rows in offerings.items():
        for section in rows:
            history[section['code'].lower()][term].append(section)
    opens = defaultdict(list)
    for cid, course in sorted(courses.items(), key=lambda item: (item[1]['department'], int(item[1]['number']))):
        if not special_course(course['title']) and cid not in hidden:
            for needed in course.get('prerequisites', []):
                opens[needed].append(cid)
    destination = root/'dist'
    output = root/'dist.new'
    if output.exists():
        shutil.rmtree(output)
    output.mkdir()
    shutil.copytree(root/'assets', output/'assets')
    (output/'assets'/'sw.template.js').unlink()
    assets = fingerprint_assets(output)
    for item in (root/'archive'/'courses').rglob('*'):
        require(not item.is_symlink(), f'{item}: symlinks are forbidden')
    shutil.copyfile(root/'CNAME', output/'CNAME')
    shutil.copyfile(root/'SKILL.md', output/'SKILL.md')
    catalog, index = catalog_page(courses,departments,majors,plans)
    site_url = site['url'].rstrip('/') + '/'
    dates = seo.git_lastmods(root)
    data_date = max((date for name, date in (dates or {}).items() if name.startswith('data/')), default=None)
    sitemap = []  # (path, lastmod) of every indexable page
    groups = defaultdict(list)
    for course in listed_courses(courses):
        groups[course['department']].append(course)
    crumbs_for = lambda course, *tail: course_crumbs(course, departments, *tail, department_pages=groups)
    (output/'index.html').write_text(shell(root,assets,'catalog','KFUPM Syllabi, Old Exams and Practice',catalog,site,data=index,desc=home_description(courses)),encoding='utf-8')
    sitemap.append(('', data_date))
    (output/'compare').mkdir()
    compare = '<section class="page-intro"><h1>Compare Majors</h1><p>Compare named courses and credit hours in the published degree plans.</p></section><div id="comparison"></div>'
    (output/'compare/index.html').write_text(shell(root,assets,'compare','Compare Majors',compare,site,'../',{'plans':plans},'compare/',
        desc=f'Compare {len(majors)} KFUPM majors across {len(plans)} published degree plans: common courses, unique courses, credit hours and electives.',
        crumbs=[('Courses',''),('Compare Majors','compare/')]),encoding='utf-8')
    sitemap.append(('compare/', data_date))
    (output/'saved').mkdir()
    study = study_courses(courses)
    saved = ('<section class="page-intro"><h1>Saved</h1></section>'
             '<div class="tabs" role="tablist" aria-label="Saved items">'
             '<button type="button" role="tab" id="tab-resources" aria-controls="saved-resources" aria-selected="true">Resources</button>'
             '<button type="button" role="tab" id="tab-questions" aria-controls="saved-questions" aria-selected="false" tabindex="-1">Questions <span id="saved-question-count" class="count"></span></button></div>'
             '<div id="saved-resources" role="tabpanel" aria-labelledby="tab-resources"></div>'
             '<div id="saved-questions" role="tabpanel" aria-labelledby="tab-questions" hidden></div>')
    (output/'saved/index.html').write_text(shell(root,assets,'saved','Saved',saved,site,'../',{'courses':study},canonical='saved/',noindex=True),encoding='utf-8')
    terms = load_terms(root, courses)
    profile = profile_data(courses, majors, plans)
    profile.update({'courses': study, 'current_term': current_term(courses, site), 'terms': terms})
    (output/'profile').mkdir()
    profile_page = ('<section class="page-intro compact-intro"><h1>Profile</h1><p>Saved in this browser only.</p></section>'
                    '<div id="profile-view"><p class="notice">Loading your profile…</p></div>')
    (output/'profile/index.html').write_text(shell(root,assets,'profile','Profile',profile_page,site,'../',profile,'profile/',desc='Choose your major and semester to get course suggestions from the degree plan.',noindex=True),encoding='utf-8')
    (output/'my-courses').mkdir()
    my_page = ('<section class="page-intro"><h1>My courses</h1><p>Practice, old exams and syllabi for the courses you are taking this term.</p></section>'
               '<div id="my-courses-view"><p class="notice">Loading your courses…</p></div>')
    (output/'my-courses/index.html').write_text(shell(root,assets,'my-courses','My courses',my_page,site,'../',profile,'my-courses/',desc='Your courses with practice, old exams, exam countdowns and daily goals.',noindex=True),encoding='utf-8')
    (output/'mistakes').mkdir()
    mistakes = ('<section class="page-intro"><h1>Mistakes</h1><p>Questions you answered wrong in old exams and Endless Practice. They stay here until you answer them correctly twice in a row.</p></section>'
                '<div id="mistakes-view"><p class="notice">Loading your mistakes…</p></div>')
    (output/'mistakes/index.html').write_text(shell(root,assets,'mistakes','Mistakes',mistakes,site,'../',{'courses':study},'mistakes/',desc='Review and retake the exam questions you missed.',noindex=True),encoding='utf-8')
    (output/'completion').mkdir()
    completion = completion_page(courses, departments, plans, majors, roadmap_lists(root/'ROADMAP.md'))
    (output/'completion/index.html').write_text(
        shell(root,assets,'completion','Archive completion',completion,site,'../',canonical='completion/',
              desc='Course, syllabus, and study resource coverage by KFUPM department.',noindex=True),
        encoding='utf-8',
    )
    for cid, course in courses.items():
        path = output/'courses'/cid
        source = archive_course_dir(root, cid)
        if source.is_dir():
            shutil.copytree(source, path, ignore=shutil.ignore_patterns('.*','__pycache__'))
        else:
            path.mkdir(parents=True)
        extra = course_extra(cid, plans, opens, current, checked, offerings, current_sections, history, directory)
        content = course_page(course, courses, extra)
        title = course['code']+' · '+course['title']
        course_date = (seo.newest(dates, f'archive/courses/{cid[:-3]}/{cid[-3:]}/') if dates else None) or data_date
        course_url = f'{site_url}courses/{cid}/'
        crumbs = crumbs_for(course)
        (path/'index.html').write_text(shell(root,assets,'course',title,content,site,'../../',canonical=f'courses/{cid}/',desc=course_description(course),
            crumbs=crumbs,nodes=[course_node(course,site,course_url)]),encoding='utf-8')
        sitemap.append((f'courses/{cid}/', course_date))
        (path/'statistics').mkdir()
        stats = statistics_page(course, plans, instructors.course_history(history.get(cid, {}), directory, '../../../') if offerings else '')
        listed_in = len({plan['major_id'] for plan in plans for item in plan['courses'] if item['id'] == cid})
        stats_desc = seo.trim(f'{course["code"]} {course["title"]}: listed in {seo.plural(listed_in, "KFUPM major")}' + (f' and {seo.plural(len(course["sections"]), "archived section")}' if course.get('sections') else '') + ', with the scheduled term and credits from each degree plan.', 158)
        (path/'statistics/index.html').write_text(shell(root,assets,'statistics',course['code']+' · Course statistics',stats,site,'../../../',canonical=f'courses/{cid}/statistics/',desc=stats_desc,
            crumbs=crumbs_for(course, ('Statistics', f'courses/{cid}/statistics/'))),encoding='utf-8')
        sitemap.append((f'courses/{cid}/statistics/', course_date))
        if any(any(fmt in exam['files'] for fmt in QUESTION_FORMATS) for exam in course['exams']):
            hub, hub_desc = exam_hub_page(course, '../../../')
            (path/'exams').mkdir()
            hub_crumbs = crumbs_for(course, ('Old exams', f'courses/{cid}/exams/'))
            hub_url = f'{site_url}courses/{cid}/exams/'
            (path/'exams/index.html').write_text(shell(root,assets,'exam-hub',f'{course["code"]} Old Exam Questions',hub,site,'../../../',canonical=f'courses/{cid}/exams/',desc=hub_desc,crumbs=hub_crumbs,
                nodes=[course_node(course,site,course_url)]),encoding='utf-8')
            sitemap.append((f'courses/{cid}/exams/', course_date))
            for exam in course['exams']:
                if not any(fmt in exam['files'] for fmt in QUESTION_FORMATS):
                    continue
                key = exam_key(exam)
                body, body_desc, count = exam_static_page(root, course, exam, '../../../../')
                (path/'exams'/key).mkdir()
                page_url = f'{hub_url}{key}/'
                resource = {'@type': 'LearningResource', '@id': page_url + '#resource', 'name': f'{course["code"]} {exam["title"]}', 'description': body_desc, 'url': page_url,
                            'learningResourceType': 'Practice exam', 'educationalLevel': 'University', 'inLanguage': 'en',
                            'isPartOf': {'@type': 'Course', 'name': course['title'], 'url': course_url}}
                (path/'exams'/key/'index.html').write_text(shell(root,assets,'exam-static',f'{course["code"]} {exam["title"]} Questions and Answers',body,site,'../../../../',canonical=f'courses/{cid}/exams/{key}/',desc=body_desc,
                    crumbs=crumbs_for(course, ('Old exams', f'courses/{cid}/exams/'), (exam['title'], f'courses/{cid}/exams/{key}/')),nodes=[resource]),encoding='utf-8')
                sitemap.append((f'courses/{cid}/exams/{key}/', course_date))
        if any(any(fmt in exam['files'] for fmt in ('mcq','written','programming')) for exam in course['exams']):
            (path/'exam').mkdir()
            exercise = '<div id="exam-view"><p class="notice">Loading exam…</p></div><div id="print-area"></div>'
            exam_data = {key:course[key] for key in ('id','code','title','exams')}
            exam_data['syllabi'] = [
                {**item, 'download_name':syllabus_download_name(cid, item)}
                for item in course['syllabi']
            ]
            exam_data['books'] = course['resources'].get('books', [])
            exam_data['chapter_sets'] = course.get('chapter_sets', {})
            exam_data['archive_path'] = f'archive/courses/{cid[:-3]}/{cid[-3:]}'
            exam_data['version'] = assets['EXAM'].split('.')[1][:8]
            exam_data['contact'] = site['telegram_url']
            exam_data['site_url'] = site['url'].rstrip('/') + '/'
            if 'formula_sheet' in course:
                exam_data['formula_sheet'] = course['formula_sheet']
            (path/'exam/index.html').write_text(shell(root,assets,'exam',course['code']+' Exam',exercise,site,'../../../',exam_data,f'courses/{cid}/exams/',noindex=True),encoding='utf-8')
        code = course['department'].lower()+'_'+course['number']
        redirect(output,f'courses/{code}/index.html',f'../{cid}/')
    redirect(output,'compare.html','compare/')
    redirect(output,'archive.html','./')
    redirect(output,'plans.html','compare/')
    redirect(output,'cses/index.html','https://cses.fi/',label='CSES')
    (output/'404.html').write_text(shell(root,assets,'404','Page not found','<section class="page-intro"><h1>Page not found</h1>'+action(site['url'],'Browse courses')+'</section>',site,site['url'].rstrip('/')+'/',noindex=True),encoding='utf-8')
    (output/'departments').mkdir()
    hub, hub_desc = departments_hub(groups, departments)
    (output/'departments/index.html').write_text(shell(root,assets,'department','KFUPM Departments and Courses',hub,site,'../',canonical='departments/',desc=hub_desc,
        crumbs=[('Courses',''),('Departments','departments/')]),encoding='utf-8')
    sitemap.append(('departments/', data_date))
    for code, items in groups.items():
        folder = output/'departments'/code.lower()
        folder.mkdir()
        body, body_desc = department_page(code, departments[code], items, majors, '../../')
        entries = [(course['code'] + ' ' + course['title'], f'courses/{course["id"]}/') for course in sorted(items, key=lambda item: int(item['number']))]
        (folder/'index.html').write_text(shell(root,assets,'department',f'{departments[code]} ({code}) Courses',body,site,'../../',canonical=f'departments/{code.lower()}/',desc=body_desc,
            crumbs=[('Courses',''),('Departments','departments/'),(departments[code],f'departments/{code.lower()}/')],
            nodes=[{'@type':'CollectionPage','@id':f'{site_url}departments/{code.lower()}/#page','name':f'{departments[code]} courses','url':f'{site_url}departments/{code.lower()}/','description':body_desc,
                    'mainEntity':item_list(entries, site_url)}]),encoding='utf-8')
        sitemap.append((f'departments/{code.lower()}/', data_date))
    if directory.people:
        (output/'instructors').mkdir()
        (output/'instructors/index.html').write_text(shell(root,assets,'instructors','KFUPM Instructors',instructors.directory_page(directory,current,departments),site,'../',canonical='instructors/',
            desc='KFUPM instructors and the sections they teach, by semester.',noindex=True),encoding='utf-8')
        for slug, person in directory.people.items():
            (output/'instructors'/slug).mkdir()
            body = instructors.profile_page(person, bios.get(slug, {}), current, courses, departments, '../../')
            (output/'instructors'/slug/'index.html').write_text(shell(root,assets,'instructors',person['name'],body,site,'../../',canonical=f'instructors/{slug}/',
                desc=f'Courses and sections {person["name"]} teaches at KFUPM, by semester.',noindex=True),encoding='utf-8')
    (output/'majors').mkdir()
    hub, hub_desc = majors_hub(majors, plans)
    (output/'majors/index.html').write_text(shell(root,assets,'major','KFUPM Majors and Degree Plans',hub,site,'../',canonical='majors/',desc=hub_desc,
        crumbs=[('Courses',''),('Majors','majors/')]),encoding='utf-8')
    sitemap.append(('majors/', data_date))
    for major in majors:
        folder = output/'majors'/major['id']
        folder.mkdir()
        body, body_desc = major_page(major, plans, courses, '../../')
        named = []
        for plan in (plan for plan in plans if plan['major_id'] == major['id']):
            named += [(course['code'] + ' ' + course['title'], f'courses/{course["id"]}/') for course in plan['courses']]
        named = list(dict.fromkeys(named))
        (folder/'index.html').write_text(shell(root,assets,'major',f'{major["title"]} ({major["id"].upper()}) Degree Plan',body,site,'../../',canonical=f'majors/{major["id"]}/',desc=body_desc,
            crumbs=[('Courses',''),('Majors','majors/'),(major['title'],f'majors/{major["id"]}/')],
            nodes=[{'@type':'CollectionPage','@id':f'{site_url}majors/{major["id"]}/#page','name':f'{major["title"]} degree plan','url':f'{site_url}majors/{major["id"]}/','description':body_desc,
                    'mainEntity':item_list(named, site_url)}]),encoding='utf-8')
        sitemap.append((f'majors/{major["id"]}/', data_date))
    (output/'planner').mkdir()
    (output/'planner/index.html').write_text(planner.page(root, site, departments, analytics_tag(site), json_script(seo.graph(
        site, page='planner', title='Schedule Planner', description='Build KFUPM schedules from registrar sections.',
        url=site['url'].rstrip('/') + '/planner/', crumbs=None, nodes=()))), encoding='utf-8')
    sitemap.append(('planner/', data_date))
    entries = ''.join(f'<url><loc>{escape(site_url + path)}</loc>{f"<lastmod>{date}</lastmod>" if date else ""}</url>' for path, date in sitemap)
    (output/'search-index.json').write_text(json.dumps([[course['code'], course['title'], f'courses/{cid}/'] for cid, course in sorted(courses.items())]
        + [['', person['name'], f'instructors/{slug}/'] for slug, person in directory.people.items()], ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    (output/'majors.json').write_text(json.dumps({'current_term': current_term(courses, site), 'majors': [{'id': major['id'], 'title': major['title']} for major in majors]}, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    stamp_pdfs(output/'courses', site_url)
    shutil.copyfile(output/'assets'/'favicon.ico', output/'favicon.ico')
    stamp = hashlib.sha256(''.join(sorted(assets.values())).encode()).hexdigest()[:12]
    (output/'sw.js').write_text(service_worker(root, assets, stamp), encoding='utf-8')
    (output/'sitemap.xml').write_text(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{entries}</urlset>',encoding='utf-8')
    headers = ['/*', '  X-Content-Type-Options: nosniff', '/sw.js', '  Cache-Control: no-cache', '/search-index.json', '  Cache-Control: public, max-age=600', '/assets/fonts/*', '  Cache-Control: public, max-age=2592000', '/assets/vendor/*', '  Cache-Control: public, max-age=2592000']
    for name in assets.values():
        headers += [f'/{name}', '  Cache-Control: public, max-age=31536000, immutable']
    (output/'_headers').write_text('\n'.join(headers) + '\n', encoding='utf-8')
    (output/'robots.txt').write_text(f'User-agent: *\nAllow: /\nSitemap: {site["url"].rstrip("/")}/sitemap.xml\n',encoding='utf-8')
    if destination.exists():
        shutil.rmtree(destination)
    output.rename(destination)
    print(f'Built {len(courses)} course pages, {len(directory.people)} instructor profiles and {len(plans)} comparison plans in {destination}')
    return destination


if __name__ == '__main__':
    try:
        build()
    except (CatalogError, ValueError, TypeError, KeyError, OSError) as error:
        print(f'Build failed: {error}',file=sys.stderr)
        sys.exit(1)
