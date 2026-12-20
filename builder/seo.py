"""Search-engine helpers for the static builder: metadata, structured data, image sizes and sitemap dates."""
import json
import re
import struct
import subprocess
from html import escape as html_escape
from pathlib import Path


def trim(text, limit):
    """Shorten text at a word boundary so titles and descriptions fit search result snippets."""
    text = ' '.join(str(text).split())
    if len(text) <= limit:
        return text
    cut = text[:limit - 1].rsplit(' ', 1)[0].rstrip(' ,;:-·')
    return cut + '…'


def plural(count, word, many=None):
    return f'{count} {word if count == 1 else (many or word + "s")}'


def image_size(path):
    """Return (width, height) for PNG, JPEG, GIF and WebP files using only the standard library."""
    try:
        data = Path(path).read_bytes()
    except OSError:
        return None
    if data[:8] == b'\x89PNG\r\n\x1a\n' and len(data) >= 24:
        return struct.unpack('>II', data[16:24])
    if data[:6] in (b'GIF87a', b'GIF89a') and len(data) >= 10:
        return struct.unpack('<HH', data[6:10])
    if data[:4] == b'RIFF' and data[8:12] == b'WEBP' and len(data) >= 30:
        kind = data[12:16]
        if kind == b'VP8X':
            return (int.from_bytes(data[24:27], 'little') + 1, int.from_bytes(data[27:30], 'little') + 1)
        if kind == b'VP8 ':
            return struct.unpack('<HH', data[26:30])[0] & 0x3fff, struct.unpack('<HH', data[26:30])[1] & 0x3fff
        if kind == b'VP8L':
            bits = int.from_bytes(data[21:25], 'little')
            return (bits & 0x3fff) + 1, ((bits >> 14) & 0x3fff) + 1
    if data[:2] == b'\xff\xd8':
        index = 2
        while index + 9 < len(data):
            if data[index] != 0xff:
                index += 1
                continue
            marker = data[index + 1]
            if marker in (0xd8, 0x01) or 0xd0 <= marker <= 0xd7:
                index += 2
                continue
            length = struct.unpack('>H', data[index + 2:index + 4])[0]
            if 0xc0 <= marker <= 0xcf and marker not in (0xc4, 0xc8, 0xcc):
                height, width = struct.unpack('>HH', data[index + 5:index + 9])
                return width, height
            index += 2 + length
    return None


def git_lastmods(root, paths=('archive', 'data')):
    """Map each tracked file to the date of the last commit that touched it, or None without usable history.

    A shallow clone gives every file the same date, so it is treated as "no history" rather than reported.
    """
    root = Path(root)
    try:
        shallow = subprocess.run(['git', 'rev-parse', '--is-shallow-repository'], cwd=root, capture_output=True, text=True, check=True).stdout.strip()
        if shallow != 'false':
            return None
        log = subprocess.run(['git', 'log', '--name-only', '--format=%x00%cs', '--', *paths], cwd=root, capture_output=True, text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return None
    dates = {}
    for block in log.split('\x00')[1:]:
        date, *files = block.split('\n')
        for name in files:
            if name.strip() and name not in dates:
                dates[name] = date.strip()
    return dates or None


def newest(dates, prefix):
    values = [date for name, date in dates.items() if name.startswith(prefix)]
    return max(values) if values else None


def crumbs_html(crumbs, base=''):
    """Visible breadcrumb trail from (label, site-root path) pairs; the last item is the current page."""
    items = []
    for index, (label, path) in enumerate(crumbs):
        if index == len(crumbs) - 1:
            items.append(f'<li aria-current="page">{html_escape(label)}</li>')
        else:
            items.append(f'<li><a href="{html_escape(base + path if path else (base or "./"))}">{html_escape(label)}</a></li>')
    return f'<nav class="breadcrumbs" aria-label="Breadcrumb"><ol>{"".join(items)}</ol></nav>'


def graph(site, *, page, title, description, url, crumbs=None, nodes=()):
    """JSON-LD graph: the site, the organization, breadcrumbs and any page-specific nodes."""
    site_url = site['url'].rstrip('/') + '/'
    organization = {
        '@type': 'Organization', '@id': site_url + '#organization', 'name': site['title'], 'url': site_url,
        'sameAs': [site['telegram_url']],
    }
    website = {
        '@type': 'WebSite', '@id': site_url + '#website', 'url': site_url, 'name': site['title'],
        'description': site['description'], 'inLanguage': 'en', 'publisher': {'@id': organization['@id']},
        'potentialAction': {
            '@type': 'SearchAction',
            'target': {'@type': 'EntryPoint', 'urlTemplate': site_url + '?q={search_term_string}'},
            'query-input': 'required name=search_term_string',
        },
    }
    items = [organization, website]
    if crumbs and len(crumbs) > 1:
        items.append({
            '@type': 'BreadcrumbList', '@id': url + '#breadcrumb',
            'itemListElement': [
                {'@type': 'ListItem', 'position': position, 'name': label, 'item': site_url + path}
                for position, (label, path) in enumerate(crumbs, 1)
            ],
        })
    items.extend(nodes)
    if not nodes and page not in ('catalog',):
        items.append({'@type': 'WebPage', '@id': url + '#webpage', 'url': url, 'name': title, 'description': description, 'isPartOf': {'@id': website['@id']}})
    return {'@context': 'https://schema.org', '@graph': items}
