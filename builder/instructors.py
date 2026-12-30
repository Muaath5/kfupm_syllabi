"""Current sections on course pages and instructor profiles, from the archived offerings.

Reads data/offerings/<term>.json (written by tools/archive_offerings.py) and the optional
data/instructors.json with a sourced title and biography per profile.
"""
import hashlib
import html
import json
import re
import unicodedata
from collections import Counter
from urllib.parse import urlsplit

# Individual supervision rather than classes: never listed on instructor profiles.
SUPERVISION = {'Thesis', 'Dissertation', 'Research'}
DAY_ORDER = 'UMTWRFS'


def escape(value):
    return html.escape(str(value), quote=True)


def load_terms(root):
    """{term: (checked date, [sections])} for every archived term, newest first."""
    folder = root / 'data' / 'offerings'
    index = folder / 'index.json'
    checked = json.loads(index.read_text(encoding='utf-8')).get('checked') if index.is_file() else None
    terms = {}
    for path in sorted(folder.glob('[0-9][0-9][0-9].json'), reverse=True):
        data = json.loads(path.read_text(encoding='utf-8'))
        terms[data['term']] = data['sections']
    return checked, terms


def display_name(raw):
    """'AL-GHAMDI,  SAMI' -> 'Sami Al-Ghamdi'."""
    last, _, first = raw.partition(',')
    name = ' '.join(re.sub('[\u064b-\u0652]', '', f'{first} {last}').split())
    name = re.sub(r'^[^\w]+|[^\w.)]+$', '', name)
    if all(word.casefold() in {'tba', 'tbd', 'staff'} for word in name.split()):
        return ''  # placeholders, not people (also covers an empty name)
    return name.title() if name.isupper() else name


def slugify(name):
    plain = unicodedata.normalize('NFKD', name).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '-', plain).strip('-') or 'i-' + hashlib.sha256(name.encode()).hexdigest()[:10]


class Directory:
    """Instructors named in any archived class section, keyed by URL slug."""

    def __init__(self, terms, hidden=frozenset()):
        self.people = {}
        self.slugs = {}
        names = {}
        for term, sections in terms.items():
            for section in sections:
                if section.get('type') in SUPERVISION or section['code'].lower() in hidden:
                    continue
                for raw in section.get('instructors') or []:
                    name = display_name(raw or '')
                    if not name:
                        continue
                    key = name.casefold()
                    person = names.setdefault(key, {'name': name, 'terms': {}})
                    person['terms'].setdefault(term, []).append(section)
        for key in sorted(names):
            person = names[key]
            slug = base = slugify(person['name'])
            number = 2
            while slug in self.people:
                slug, number = f'{base}-{number}', number + 1
            person['slug'] = slug
            self.people[slug] = person
            self.slugs[key] = slug

    def slug(self, raw):
        return self.slugs.get(display_name(raw or '').casefold())


def load_bios(root, directory, require):
    path = root / 'data' / 'instructors.json'
    if not path.is_file():
        return {}
    bios = json.loads(path.read_text(encoding='utf-8'))
    require(isinstance(bios, dict), f'{path}: expected an object keyed by profile slug')
    for slug, record in bios.items():
        require(isinstance(record, dict) and urlsplit(str(record.get('source_url'))).scheme == 'https',
                f'{path}: {slug} needs an https source_url')
        require(any(record.get(field) for field in ('title', 'bio')), f'{path}: {slug} has no title or bio')
        require(not directory.people or slug in directory.people, f'{path}: no instructor has the slug {slug}')
    return bios


def clock(value):
    return f'{value[:2]}:{value[2:]}' if value and len(value) == 4 else ''


def meeting_lines(section):
    times, rooms = [], []
    for meeting in section.get('meetings') or []:
        days = ''.join(sorted(meeting.get('days') or '', key=lambda day: DAY_ORDER.find(day)))
        span = '–'.join(filter(None, (clock(meeting.get('start')), clock(meeting.get('end')))))
        line = ' '.join(filter(None, (days, span)))
        if line:
            times.append(line)
            rooms.append(meeting.get('room') or '—')
    return ('<br>'.join(map(escape, times)) or '—'), ('<br>'.join(map(escape, rooms)) or '—')


def table(headings, rows):
    head = ''.join(f'<th scope="col">{label}</th>' for label in headings)
    body = ''.join('<tr>' + ''.join(f'<td>{cell}</td>' for cell in row) + '</tr>' for row in rows)
    return f'<div class="table-scroll"><table class="stats-table"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def course_sections(sections, term, checked, directory, base):
    """The current-term sections block of one course page."""
    start = f'<section class="course-section" id="sections"><h2>Sections · Term {term}</h2>'
    if not sections:
        return start + f'<p class="meta">The registrar listed no sections for term {term}.</p></section>'
    named = any(section.get('instructors') for section in sections)
    campus = any(section.get('campus') not in (None, 'KFUPM Main') for section in sections)
    headings = ['Section', 'Type', 'Time', 'Room'] + (['Campus'] if campus else []) + (['Instructor'] if named else [])
    rows = []
    for section in sections:
        times, rooms = meeting_lines(section)
        row = [escape(section.get('section') or ''), escape(section.get('type') or ''), times, rooms]
        if campus:
            row.append(escape((section.get('campus') or '').replace('KFUPM ', '')))
        if named:
            links = []
            for raw in filter(display_name, section.get('instructors') or []):
                slug = directory.slug(raw)
                links.append(f'<a href="{base}instructors/{slug}/">{escape(display_name(raw))}</a>' if slug
                             else escape(display_name(raw)))
            row.append('<br>'.join(links) or '—')
        rows.append(row)
    count = f'{len(rows)} {"section" if len(rows) == 1 else "sections"}'
    note = f'<p class="meta">From the registrar{f" on {escape(checked)}" if checked else ""}. Check the student portal before registering.</p>'
    opened = ' open' if len(rows) <= 12 else ''
    return f'{start}<details class="section-list"{opened}><summary>{count}</summary>{table(headings, rows)}</details>{note}</section>'


def subjects(person):
    """Course prefixes this person teaches, most frequent first."""
    count = Counter(re.match(r'[A-Z]+', section['code'])[0]
                    for sections in person['terms'].values() for section in sections)
    return [code for code, _ in sorted(count.items(), key=lambda item: (-item[1], item[0]))]


def profile_page(person, bio, current, courses, departments, base):
    taught = {}  # code -> [title, set of terms]
    for term, sections in person['terms'].items():
        for section in sections:
            entry = taught.setdefault(section['code'], [section.get('title') or '', set()])
            entry[1].add(term)

    def link(code, title=None):
        cid = code.lower()
        if cid in courses:
            return f'<a href="{base}courses/{cid}/">{escape(code)}</a>'
        return f'<span class="mini-code">{escape(code)}</span>'

    names = [departments.get(code, code) for code in subjects(person)[:3]]
    first, latest, count = min(person['terms']), max(person['terms']), len(person['terms'])
    parts = [f'<section class="page-intro"><h1>{escape(person["name"])}</h1>']
    if bio.get('title'):
        parts.append(f'<p>{escape(bio["title"])}</p>')
    parts.append(f'<p class="meta">{escape(" · ".join(names))}</p></section>')
    parts.append('<section class="course-section"><h2>Background</h2>')
    if bio.get('bio'):
        parts.append(f'<p>{escape(bio["bio"])}</p>')
    span = f'term {first}' if first == latest else f'terms {first} to {latest}'
    parts.append(f'<p>Listed by the registrar for {len(taught)} {"course" if len(taught) == 1 else "courses"} '
                 f'in {count} archived {"term" if count == 1 else "terms"} ({span}).</p>')
    often = sorted(taught.items(), key=lambda item: (-len(item[1][1]), item[0]))[:5]
    parts.append('<p><strong>Taught most</strong> ' + ', '.join(
        f'{link(code)} ({len(terms)} {"term" if len(terms) == 1 else "terms"})' for code, (_, terms) in often) + '</p>')
    if bio.get('source_url'):
        parts.append(f'<a class="text-link" href="{escape(bio["source_url"])}">Source</a>')
    parts.append('</section>')

    parts.append(f'<section class="course-section"><h2>This semester · Term {current}</h2>')
    now = sorted(person['terms'].get(current, []), key=lambda s: (s['code'], s.get('section') or ''))
    if now:
        rows = []
        for section in now:
            times, rooms = meeting_lines(section)
            rows.append([f'{link(section["code"])} <small>{escape(section.get("title") or "")}</small>',
                         escape(section.get('section') or ''), escape(section.get('type') or ''), times, rooms])
        parts.append(table(['Course', 'Section', 'Type', 'Time', 'Room'], rows))
    else:
        parts.append(f'<p class="meta">No classes listed for term {current}.</p>')
    parts.append('</section>')

    past = sorted((term for term in person['terms'] if term != current), reverse=True)
    if past:
        rows = []
        for term in past:
            grouped = {}
            for section in person['terms'][term]:
                grouped.setdefault(section['code'], []).append(section.get('section') or '')
            cells = '<br>'.join(f'{link(code)} <small>{escape(", ".join(sorted(set(numbers))))}</small>'
                                for code, numbers in sorted(grouped.items()))
            rows.append([str(term), cells])
        parts.append('<section class="course-section"><h2>Other semesters</h2>' + table(['Term', 'Courses and sections'], rows) + '</section>')
    return ''.join(parts)


def directory_page(directory, current, departments):
    rows = []
    for person in sorted(directory.people.values(), key=lambda p: p['name'].casefold()):
        codes = subjects(person)[:3]
        now = ' · teaching now' if current in person['terms'] else ''
        search = ' '.join([person['name'], *codes, *(departments.get(code, '') for code in codes)]).casefold()
        rows.append(f'<li data-search="{escape(search)}" data-current="{int(bool(now))}"><a href="{person["slug"]}/">{escape(person["name"])}</a> '
                    f'<small>{escape(", ".join(codes))}{now}</small></li>')
    return ('<section class="page-intro"><h1>Instructors</h1><p>Who teaches what, from the KFUPM registrar.</p></section>'
            '<form id="instructor-filter" class="instructor-filter" role="search" hidden>'
            '<label><span>Name or subject</span><input type="search" id="instructor-search" autocomplete="off"></label>'
            f'<label class="inline-field"><input type="checkbox" id="instructor-current" checked> Teaching in term {current}</label></form>'
            f'<p class="meta" id="instructor-count" role="status"></p><ul class="compare-list instructor-list">{"".join(rows)}</ul>')


def term_row(term, sections, directory, base):
    types = Counter(section.get('type') or 'Other' for section in sections)
    kinds = ', '.join(f'{count} {kind}' for kind, count in sorted(types.items(), key=lambda item: (-item[1], item[0])))
    taught = Counter()
    for section in sections:
        if section.get('type') not in SUPERVISION:
            taught.update({name for name in map(display_name, section.get('instructors') or []) if name})
    names = []
    for name, count in sorted(taught.items(), key=lambda item: (-item[1], item[0].casefold())):
        slug = directory.slugs.get(name.casefold())
        link = f'<a href="{base}instructors/{slug}/">{escape(name)}</a>' if slug else escape(name)
        names.append(f'{link} <small>({count})</small>' if count > 1 else link)
    count = str(len(sections)) + (f'<br><small>{escape(kinds)}</small>' if len(types) > 1 else '')
    return [str(term), count, ', '.join(names) or '—']


def course_history(by_term, directory, base, shown=9):
    """Sections and instructors of one course in every archived term, newest first."""
    start = '<section class="course-section" id="history"><h2>Sections by term</h2>'
    if not by_term:
        return start + '<p class="meta">The archived registrar data lists no sections of this course.</p></section>'
    headings = ['Term', 'Sections', 'Instructors']
    rows = [term_row(term, by_term[term], directory, base) for term in sorted(by_term, reverse=True)]
    older = (f'<details class="section-list"><summary>{len(rows) - shown} older terms</summary>{table(headings, rows[shown:])}</details>'
             if len(rows) > shown else '')
    note = '<p class="meta">From the registrar. A number after a name is how many sections they taught that term.</p>'
    return start + table(headings, rows[:shown]) + older + note + '</section>'
