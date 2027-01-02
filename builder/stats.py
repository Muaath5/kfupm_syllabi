"""Add the unlisted section statistics page to a built site.

The address comes from the STATS_PATH environment variable so that it is never written in the repository.
Nothing links to the page and it is left out of the sitemap. Without the variable this does nothing.
"""
import collections
import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def term_counts(path):
    """Per level and kind: male, female, male in merged, female in merged, merged classes."""
    rows = []
    for section in json.loads(path.read_text(encoding='utf-8'))['sections']:
        match = re.fullmatch(r'[A-Z]+([1-7])\d\d', section['code'])
        if match and not re.search(r'summer.*(train|camp)', section['title'], re.I):
            rows.append((match[1], section))
    parent = list(range(len(rows)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    seen = {}
    for i, (_, section) in enumerate(rows):
        for m in section['meetings']:
            if m['days'] and m['start'] and m['end'] and m['room']:
                key = (section['code'], m['days'], m['start'], m['end'], m['room'])
                if key in seen:
                    parent[find(i)] = find(seen[key])
                else:
                    seen[key] = i
    groups = collections.defaultdict(list)
    for i, row in enumerate(rows):
        groups[find(i)].append(row)
    counts = {str(level): [[0] * 5, [0] * 5] for level in range(1, 8)}
    research = lambda section: section['type'] in ('Thesis', 'Dissertation', 'Research')
    for group in groups.values():
        mixed = len({section['campus'] == 'Female' for _, section in group}) == 2
        for level, section in group:
            cell = counts[level][research(section)]
            female = section['campus'] == 'Female'
            cell[female] += 1
            if mixed:
                cell[2 + female] += 1
        if mixed:
            level, section = group[0]
            counts[level][research(section)][4] += 1
    return counts


def main(output=ROOT / 'dist'):
    name = os.environ.get('STATS_PATH', '').strip().strip('/')
    if not name:
        print('STATS_PATH is not set; the statistics page was not added.')
        return
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]{2,60}', name) or (output / name).exists():
        raise SystemExit('STATS_PATH must be an unused name made of lowercase letters, digits and hyphens.')
    terms = sorted(int(path.stem) for path in (ROOT / 'data' / 'offerings').glob('[0-9]*.json'))
    data = {str(term): term_counts(ROOT / 'data' / 'offerings' / f'{term}.json')
            for term in terms if term >= 101 and term % 10 != 3}
    template = (ROOT / 'builder' / 'templates' / 'stats.html').read_text(encoding='utf-8')
    (output / name).mkdir()
    (output / name / 'index.html').write_text(template.replace('__DATA__', json.dumps(data, separators=(',', ':'))), encoding='utf-8')
    print('Statistics page added.')


if __name__ == '__main__':
    main()
