#!/usr/bin/env python3
"""Archive KFUPM's course offerings (Banner class search) into data/offerings/ and commit.

Run from the repo root on main:  python3 tools/archive_offerings.py
It never pushes. Needs git and curl.

Written files (internal data, the builder does not publish them):
  data/offerings/<term>.json  every section of one term
  data/offerings/courses.json course id -> {term: section count}
  data/offerings/index.json   source, fetch date and totals per term
Instructor names are stored unless --no-instructors is given; emails and IDs are never stored.
A finished term archived earlier without names is fetched again.
"""
import argparse, datetime, html, json, pathlib, subprocess, sys, tempfile, time

BASE = 'https://banner9-registration.kfupm.edu.sa/StudentRegistrationSsb/ssb/'
PAGE = 500
DAYS = (('sunday', 'U'), ('monday', 'M'), ('tuesday', 'T'), ('wednesday', 'W'),
        ('thursday', 'R'), ('friday', 'F'), ('saturday', 'S'))


def get(base, path, jar):
    """GET a JSON endpoint with curl, keeping the Banner session in `jar`."""
    for attempt in (1, 2, 3):
        got = subprocess.run(['curl', '-fsS', '--max-time', '180', '-b', jar, '-c', jar, base + path],
                             capture_output=True)
        if not got.returncode:
            try:
                return json.loads(got.stdout.decode('utf-8'))
            except ValueError:
                problem = 'the answer was not JSON'
        else:
            problem = got.stderr.decode('utf-8', 'replace').strip()
        if attempt < 3:
            time.sleep(3 * attempt)
    raise RuntimeError(f'{path.split("?")[0]}: {problem}')


def short_term(code):
    """Banner 202610 -> KFUPM 261."""
    return int(code[2:4] + code[4])


def text(value):
    return html.unescape(value).strip() if isinstance(value, str) else value


def section(row, instructors=False):
    """Keep only what the site can use from one Banner section."""
    meetings = []
    for item in row.get('meetingsFaculty') or []:
        time_ = item.get('meetingTime') or {}
        meetings.append({
            'kind': time_.get('meetingScheduleType'),
            'days': ''.join(letter for name, letter in DAYS if time_.get(name)),
            'start': time_.get('beginTime'),
            'end': time_.get('endTime'),
            'room': '-'.join(filter(None, (time_.get('building'), time_.get('room')))) or None,
        })
    meetings.sort(key=lambda m: (m['kind'] or '', m['start'] or '', m['days']))
    credits = row.get('creditHours')
    record = {
        'code': row['subjectCourse'],
        'section': row.get('sequenceNumber'),
        'crn': row.get('courseReferenceNumber'),
        'title': text(row.get('courseTitle')),
        'type': text(row.get('scheduleTypeDescription')),
        'credits': row.get('creditHourLow') if credits is None else credits,
        'campus': text(row.get('campusDescription')),
        'enrolled': row.get('enrollment'),
        'capacity': row.get('maximumEnrollment'),
        'method': text(row.get('instructionalMethodDescription')),
        'meetings': meetings,
    }
    if instructors:
        record['instructors'] = [text(f.get('displayName')) for f in row.get('faculty') or []]
    return record


def fetch_term(base, code, instructors, delay):
    with tempfile.TemporaryDirectory() as tmp:
        jar = str(pathlib.Path(tmp) / 'cookies')
        get(base, 'classSearch/resetDataForm', jar)
        get(base, f'term/search?mode=search&term={code}', jar)
        rows = []
        while True:
            page = get(base, f'searchResults/searchResults?txt_term={code}&pageOffset={len(rows)}&pageMaxSize={PAGE}', jar)
            if not page.get('success') or page.get('data') is None and page.get('totalCount'):
                raise RuntimeError('the search was refused')
            batch = page.get('data') or []
            if any(row.get('term') != code for row in batch):
                raise RuntimeError('got sections of another term')
            rows += batch
            if len(rows) >= page['totalCount']:
                break
            if not batch:
                raise RuntimeError(f'stopped at {len(rows)} of {page["totalCount"]} sections')
            time.sleep(delay)
    if len({row['courseReferenceNumber'] for row in rows}) != len(rows):
        raise RuntimeError('duplicate sections, the pages overlapped')
    return sorted((section(row, instructors) for row in rows), key=lambda s: (s['code'], s['section'] or '', s['crn'] or ''))


def archived(path, instructors):
    """True when a stored term already holds what this run would fetch."""
    if not path.is_file():
        return False
    sections = json.loads(path.read_text(encoding='utf-8'))['sections']
    return not instructors or all('instructors' in item for item in sections[:1])


def write_term(folder, term, code, sections):
    head = json.dumps({'term': term, 'banner_term': code})[1:-1]
    body = ',\n'.join(json.dumps(s, ensure_ascii=False, separators=(',', ':')) for s in sections)
    (folder / f'{term}.json').write_text(f'{{{head},\n"sections":[\n{body}\n]}}\n', encoding='utf-8', newline='\n')


def summarize(folder, base):
    """Rebuild courses.json and index.json from the term files."""
    courses, terms = {}, {}
    for path in sorted(folder.glob('[0-9][0-9][0-9].json')):
        data = json.loads(path.read_text(encoding='utf-8'))
        term = str(data['term'])
        for item in data['sections']:
            per = courses.setdefault(item['code'].lower(), {})
            per[term] = per.get(term, 0) + 1
        terms[term] = {'sections': len(data['sections']),
                       'courses': len({s['code'] for s in data['sections']})}
    (folder / 'courses.json').write_text(
        '{\n' + ',\n'.join(f'{json.dumps(k)}:{json.dumps(courses[k], separators=(",", ":"))}' for k in sorted(courses)) + '\n}\n',
        encoding='utf-8', newline='\n')
    (folder / 'index.json').write_text(json.dumps(
        {'source_url': base, 'checked': datetime.date.today().isoformat(), 'terms': terms}, indent=2) + '\n',
        encoding='utf-8', newline='\n')
    return courses, terms


def not_offered(catalog, courses, terms, last=8):
    """Catalog courses with no section in the newest `last` archived terms."""
    recent = sorted(terms, key=int)[-last:]
    missing = []
    for course in catalog:
        cid = (course['department'] + course['number']).lower()
        seen = courses.get(cid, {})
        if not any(term in seen for term in recent):
            missing.append((cid, max(seen, key=int) if seen else None, course['title']))
    return recent, sorted(missing)


def git(*args, check=True):
    return subprocess.run(['git', *args], capture_output=True, text=True, check=check).stdout


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--since', type=int, default=0, help='oldest term to fetch, e.g. 221 (default: all)')
    ap.add_argument('--no-instructors', dest='instructors', action='store_false', help='leave instructor names out')
    ap.add_argument('--refresh', action='store_true', help='fetch terms again even if already stored')
    ap.add_argument('--no-commit', action='store_true')
    ap.add_argument('--delay', type=float, default=1.0, help='pause between requests, seconds')
    ap.add_argument('--base-url', default=BASE, help=argparse.SUPPRESS)
    args = ap.parse_args()
    root = pathlib.Path.cwd()
    catalog_path = root / 'data' / 'courses.json'
    if not catalog_path.is_file() or not (root / 'builder' / 'build.py').is_file():
        sys.exit('Run this from the root of the kfupm_syllabi repo.')
    if not args.no_commit and git('diff', '--cached', '--name-only').strip():
        sys.exit('You have staged changes. Commit or unstage them first.')
    folder = root / 'data' / 'offerings'

    with tempfile.TemporaryDirectory() as tmp:
        listed = get(args.base_url, 'classSearch/getTerms?searchTerm=&offset=1&max=100', str(pathlib.Path(tmp) / 'c'))
    folder.mkdir(exist_ok=True)
    failed = []
    for entry in sorted(listed, key=lambda e: e['code']):
        code, term = entry['code'], short_term(entry['code'])
        if term < args.since:
            continue
        # A finished term never changes; open terms are fetched every run.
        finished = '(View Only)' in entry['description']
        if finished and not args.refresh and archived(folder / f'{term}.json', args.instructors):
            print(f'skip    {term}: already archived')
            continue
        try:
            sections = fetch_term(args.base_url, code, args.instructors, args.delay)
        except RuntimeError as error:
            failed.append(f'{term}: {error}')
            print(f'FAILED  {term}: {error}')
            continue
        if not sections:
            print(f'empty   {term}: nothing published')
            continue
        write_term(folder, term, code, sections)
        print(f'ok      {term}: {len(sections)} sections')
        time.sleep(args.delay)

    courses, terms = summarize(folder, args.base_url)
    if not terms:
        sys.exit('\nNothing was archived.')
    catalog = json.loads(catalog_path.read_text(encoding='utf-8'))
    recent, missing = not_offered(catalog, courses, terms)
    report = [f'{cid:10} last offered: {last or "never in the archive":20} {title}' for cid, last, title in missing]
    print(f'\n{len(missing)} catalog courses have no section in terms {", ".join(recent)}:')
    print('\n'.join(report))

    if not args.no_commit:
        git('add', 'data/offerings')
        if git('diff', '--cached', '--name-only').strip():
            git('-c', 'user.name=Claude', '-c', 'user.email=noreply@anthropic.com',
                'commit', '-m', 'Archive KFUPM course offerings from Banner')
            print('\nCommitted data/offerings. Nothing was pushed.')
        else:
            print('\nNo changes to commit.')
    if failed:
        print('\nNot fetched (run again to retry):\n  ' + '\n  '.join(failed))
        sys.exit(1)


if __name__ == '__main__':
    main()
