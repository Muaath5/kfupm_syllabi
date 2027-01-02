"""The schedule planner page, built from the registrar offerings."""
import json
from html import escape

KEEP_OUT = ('Thesis', 'Dissertation', 'Research')


def _sections(path):
    rows = json.loads(path.read_text(encoding='utf-8'))['sections']
    rows = sorted((row for row in rows if row['type'] not in KEEP_OUT), key=lambda row: (row['code'], row['section']))

    def instructors(row):
        names = (item if isinstance(item, str) else item.get('name', '') for item in row['instructors'])
        return ', '.join(name for name in names if name and not name.startswith('TBA'))

    return {'titles': {row['code']: row['title'] for row in rows},
            'sections': [[row['code'], row['section'], row['crn'], row['type'], row['credits'],
                          'F' if row['campus'] == 'Female' else 'M', row['enrolled'], row['capacity'], instructors(row),
                          [[m['days'] or '', m['start'], m['end'], m['room'], m['kind']] for m in row['meetings']]]
                         for row in rows]}


def _json(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')


def page(root, site, departments, analytics, jsonld):
    current = site['current_term']
    offerings = root / 'data' / 'offerings'
    terms = [term for term in (current - 1, current, current + 1) if (offerings / f'{term}.json').is_file()]
    tokens = {'__SITE_NAME__': escape(site['title']), '__CANONICAL__': escape(site['url'].rstrip('/') + '/planner/'),
              '__ANALYTICS__': analytics, '__JSONLD__': jsonld, '__CURRENT__': _json(str(current)), '__DEPTS__': _json(departments),
              '__DATA__': _json({str(term): _sections(offerings / f'{term}.json') for term in terms})}
    html = (root / 'builder' / 'templates' / 'planner.html').read_text(encoding='utf-8')
    for token, value in tokens.items():
        html = html.replace(token, value)
    return html
