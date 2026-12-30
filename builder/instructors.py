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


def course_sections(sections, term, checked, directory, base, anchor='sections', heading='Sections'):
    """The current-term sections block of one course page."""
    start = f'<section class="course-section" id="{anchor}"><h3>{heading} · Term {term}</h3>'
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


def prefix(code):
    return re.match(r'[A-Z]*', code)[0]


DAY_NAMES = {'U': 'Sun', 'M': 'Mon', 'T': 'Tue', 'W': 'Wed', 'R': 'Thu', 'F': 'Fri', 'S': 'Sat'}


def minutes(value):
    return int(value[:2]) * 60 + int(value[2:]) if value and len(value) == 4 and value.isdigit() else None


def week(sections):
    """A Sunday-to-Thursday timetable. Sections of one course meeting together share a block."""
    blocks = {}
    for row in sections:
        for meeting in row.get('meetings') or []:
            start, end = minutes(meeting.get('start')), minutes(meeting.get('end'))
            if start is None or end is None or end <= start:
                continue
            for day in meeting.get('days') or '':
                if day not in DAY_NAMES:
                    continue
                entry = blocks.setdefault((day, start, end, row['code']), {'sections': [], 'room': meeting.get('room') or ''})
                if row.get('section') and row['section'] not in entry['sections']:
                    entry['sections'].append(row['section'])
    if not blocks:
        return ''
    days = [day for day in DAY_NAMES if day in 'UMTWR' or any(key[0] == day for key in blocks)]
    first = min(key[1] for key in blocks) // 60 * 60
    last = -(-max(key[2] for key in blocks) // 60) * 60
    scale = .95  # pixels per minute
    height = round((last - first) * scale)
    hours = range(first, last + 1, 60)
    columns = []
    for day in days:
        entries = sorted((start, end, code, info) for (when, start, end, code), info in blocks.items() if when == day)
        lanes = []
        placed = []
        for start, end, code, info in entries:
            lane = next((index for index, busy in enumerate(lanes) if busy <= start), len(lanes))
            if lane == len(lanes):
                lanes.append(end)
            else:
                lanes[lane] = end
            placed.append((start, end, code, info, lane))
        cells = [f'<i style="top:{round((hour - first) * scale)}px"></i>' for hour in list(hours)[1:-1]]
        for start, end, code, info, lane in placed:
            numbers = ', '.join(sorted(info['sections']))
            label = f'{code} section {numbers}, {DAY_NAMES[day]} {start // 60:02}:{start % 60:02} to {end // 60:02}:{end % 60:02}' + (f', room {info["room"]}' if info['room'] else '')
            cells.append(f'<span class="class dpt" data-dept="{prefix(code)}" title="{escape(label)}" style="top:{round((start - first) * scale)}px;'
                         f'height:{max(round((end - start) * scale), 30)}px;left:{100 * lane / len(lanes):.4g}%;width:{100 / len(lanes):.4g}%">'
                         f'<strong>{escape(prefix(code))}<wbr>{escape(code[len(prefix(code)):])}</strong><br>{escape(numbers)}</span>')
        columns.append(f'<div class="day" style="height:{height}px">{"".join(cells)}</div>')
    names = ''.join(f'<div class="day-name">{DAY_NAMES[day]}</div>' for day in days)
    ticks = ''.join(f'<span style="top:{max(round((hour - first) * scale) - 6, 1)}px">{hour // 60:02}:00</span>' for hour in list(hours)[:-1])
    return (f'<div class="week" style="--days:{len(days)}" role="img" aria-label="Weekly timetable; the table below lists the same classes">'
            f'<div class="day-name"></div>{names}<div class="hours" style="height:{height}px">{ticks}</div>{"".join(columns)}</div>')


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
    now = sorted(person['terms'].get(current, []), key=lambda s: (s['code'], s.get('section') or ''))
    codes = subjects(person)
    main = codes[0] if codes else ''
    parts = [f'<section class="page-intro"><h1>{escape(person["name"])}</h1>']
    if bio.get('title'):
        parts.append(f'<p>{escape(bio["title"])}</p>')
    parts.append(f'<p class="meta"><span class="dot dpt" data-dept="{main}"></span> {escape(", ".join(names))}</p></section>')
    parts.append(f'<section class="course-section" id="this-semester"><h2>This semester · Term {current}</h2>')
    if now:
        parts.append(week(now))
        rows = []
        for section in now:
            times, rooms = meeting_lines(section)
            rows.append([f'{link(section["code"])} <small>{escape(section.get("title") or "")}</small>',
                         escape(section.get('section') or ''), escape(section.get('type') or ''), times, rooms])
        parts.append(table(['Course', 'Section', 'Type', 'Time', 'Room'], rows))
    else:
        parts.append(f'<p class="meta">No classes listed for term {current}.</p>')
    parts.append('</section>')
    background = len(parts)
    parts.append('<section class="course-section" id="background"><h2>Background</h2>')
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

    about = parts[background:]
    del parts[background:]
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
    return ''.join(parts + about)


def directory_page(directory, current, departments):
    rows = []
    used = Counter()
    for person in sorted(directory.people.values(), key=lambda p: p['name'].casefold()):
        codes = subjects(person)
        main = codes[0] if codes else ''
        used.update(codes[:3])
        now = sorted({section['code'] for section in person['terms'].get(current, [])})
        taught = now or sorted({section['code'] for rows_ in person['terms'].values() for section in rows_})[:6]
        chips = ''.join(f'<span class="course-code dpt" data-dept="{prefix(code)}">{escape(code)}</span>' for code in taught[:8])
        if not now:
            chips = f'<span class="meta">Not in term {current}. Taught</span>{chips}'
        search = ' '.join([person['name'], *codes[:3], *(departments.get(code, '') for code in codes[:3]), *now]).casefold()
        rows.append(f'<li data-search="{escape(search)}" data-current="{int(bool(now))}" data-dept="{" ".join(codes[:3])}"><a href="{person["slug"]}/">'
                    f'<span class="who">{escape(person["name"])}<small><span class="dot dpt" data-dept="{main}"></span>{escape(departments.get(main, main))}</small></span>'
                    f'<span class="teach">{chips}</span></a></li>')
    options = ''.join(f'<option value="{code}">{escape(departments.get(code, code))} ({code})</option>'
                      for code in sorted(used, key=lambda code: departments.get(code, code)))
    return ('<section class="page-intro"><h1>Instructors</h1><p>Who teaches what, from the KFUPM registrar.</p></section>'
            '<form id="instructor-filter" class="instructor-filter" role="search" hidden>'
            '<input type="search" id="instructor-search" aria-label="Instructor name or course" placeholder="Name or course, such as ICS202" autocomplete="off">'
            f'<select id="instructor-department" aria-label="Department"><option value="">All departments</option>{options}</select>'
            f'<label class="inline-field"><input type="checkbox" id="instructor-current" checked> Teaching in term {current}</label></form>'
            f'<p class="meta" id="instructor-count" role="status"></p><ul class="instructor-list">{"".join(rows)}</ul>')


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


def course_history(by_term, directory, base, shown=9, anchor='history', heading='Sections by term'):
    """Sections and instructors of one course in every archived term, newest first."""
    start = f'<section class="course-section" id="{anchor}"><h2>{heading}</h2>'
    if not by_term:
        return start + '<p class="meta">The archived registrar data lists no sections of this course.</p></section>'
    headings = ['Term', 'Sections', 'Instructors']
    rows = [term_row(term, by_term[term], directory, base) for term in sorted(by_term, reverse=True)]
    older = (f'<details class="section-list"><summary>{len(rows) - shown} older terms</summary>{table(headings, rows[shown:])}</details>'
             if len(rows) > shown else '')
    note = '<p class="meta">From the registrar. A number after a name is how many sections they taught that term.</p>'
    return start + table(headings, rows[:shown]) + older + note + '</section>'
