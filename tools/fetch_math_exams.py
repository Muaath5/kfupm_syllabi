#!/usr/bin/env python3
"""Download MATH201, MATH208 and STAT201 old exams (terms 232-261) and zip them.

STAT319 files are fetched too, because STAT201 replaces STAT319.
Run it on your own computer:  python3 fetch_math_exams.py
"""
import html
import re
import sys
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

PAGE = 'https://math.kfupm.edu.sa/miscellaneous/exam'
TERMS = ('232', '233', '241', '242', '243', '251', '252', '253', '261')
NAME = re.compile(r'(math[ _-]?201|math[ _-]?208|stat[ _-]?201|stat[ _-]?319)([ab]?)[ _-]+(\d{3})[ _-]+(e1|e2|ex1|ex2|fx)', re.I)


def pick(page_html, page_url=PAGE):
    """Return {filename: url} for the wanted exams linked on the page."""
    found = {}
    for href in re.findall(r'href\s*=\s*["\']([^"\']+)["\']', page_html, re.I):
        url = urllib.parse.urljoin(page_url, html.unescape(href.strip()))
        path = urllib.parse.unquote(urllib.parse.urlsplit(url).path)
        match = NAME.search(path.rsplit('/', 1)[-1])
        if not match or match[3] not in TERMS or '.pdf' not in path.lower():
            continue
        course = re.sub(r'[ _-]', '', match[1].lower())
        exam = {'e1': 'e1', 'ex1': 'e1', 'e2': 'e2', 'ex2': 'e2', 'fx': 'fx'}[match[4].lower()]
        name = f'{course}{match[2].lower()}-{match[3]}-{exam}.pdf'
        found.setdefault(name, urllib.parse.quote(url, safe=":/?&=%#"))
    return found


def get(url):
    request = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read()


def main():
    try:
        links = pick(get(PAGE).decode('utf-8', 'replace'))
    except OSError as error:
        sys.exit(f'Could not open {PAGE}: {error}')
    if not links:
        sys.exit('No matching links found. The page layout may have changed.')
    folder = Path('math_exams')
    folder.mkdir(exist_ok=True)
    saved, failed = [], []
    for name, url in sorted(links.items()):
        try:
            data = get(url)
            if not data.startswith(b'%PDF'):
                raise OSError('not a PDF')
        except OSError as error:
            failed.append(f'{name}: {error}')
            continue
        (folder / name).write_bytes(data)
        saved.append(name)
        print('saved', name)
    with zipfile.ZipFile('math_exams.zip', 'w', zipfile.ZIP_DEFLATED) as archive:
        for name in saved:
            archive.write(folder / name, name)
    print(f'\n{len(saved)} of {len(links)} files are in math_exams.zip')
    for line in failed:
        print('FAILED', line)
    listed = {(n.split('-')[0].rstrip('ab'), n.split('-')[1]) for n in links}
    for course in ('math201', 'math208'):
        missing = [term for term in TERMS if (course, term) not in listed]
        if missing:
            print(f'No {course.upper()} links on the page for: {", ".join(missing)}')


if __name__ == '__main__':
    main()
