"""A small Markdown renderer for the crawlable exam pages.

It covers what the question files use: paragraphs, lists, fenced and inline code, bold/italic,
images, links and simple tables. Math (`$...$`, `$$...$$`, `\\(...\\)`, `\\[...\\]`) is left for MathJax.
"""
import html
import posixpath
import re
from pathlib import Path
from urllib.parse import quote

import seo

MATH = re.compile(r'\$\$[\s\S]+?\$\$|\\\[[\s\S]+?\\\]|\\\([\s\S]+?\\\)|\$[^\n$]+\$')
CODE_SPAN = re.compile(r'(`+)([^`\n]+?)\1')
IMAGE = re.compile(r'!\[([^\]]*)\]\(([^)\s]+)(?:\s+"[^"]*")?\)')
LINKED_IMAGE = re.compile(r'\[(!\[[^\]]*\]\([^)\s]+\))\]\(([^)\s]+)\)')
LINK = re.compile(r'\[([^\]]+)\]\((https?://[^)\s]+)\)')
FENCE = re.compile(r'^```([\w+-]*)\n([\s\S]*?)\n```[ \t]*$', re.M)
BOLD = re.compile(r'\*\*(?=\S)([\s\S]+?)(?<=\S)\*\*')
ITALIC = re.compile(r'(?<![\w*])\*(?=\S)([^*\n]+?)(?<=\S)\*(?![\w*])')
LIST_ITEM = re.compile(r'^(\s*)([-*+]|\d+[.)])\s+(.*)$')


def render(text, resolve_image, folder=None):
    """Return safe HTML for `text`. `resolve_image(url)` turns an image path into (src, width, height)."""
    stash = []

    def keep(value):
        stash.append(value)
        return f'\x00{len(stash) - 1}\x00'

    blocks = []

    def fence(match):
        blocks.append(f'<pre><code{f" class=\"language-{match[1]}\"" if match[1] else ""}>{html.escape(match[2])}</code></pre>')
        return f'\n\n\x01{len(blocks) - 1}\x01\n\n'

    text = FENCE.sub(fence, str(text).replace('\r\n', '\n'))

    def inline(source):
        source = CODE_SPAN.sub(lambda m: keep(f'<code>{html.escape(m[2])}</code>'), source)
        source = MATH.sub(lambda m: keep(html.escape(m[0], quote=False)), source)

        def image(match):
            src, width, height = resolve_image(match[2])
            size = f' width="{width}" height="{height}"' if width and height else ''
            return keep(f'<img class="exam-image" loading="lazy" src="{html.escape(src)}" alt="{html.escape(match[1] or "Exam diagram")}"{size}>')

        source = LINKED_IMAGE.sub(lambda m: keep(f'<a href="{html.escape(resolve_image(m[2])[0])}">{IMAGE.sub(image, m[1])}</a>'), source)
        source = IMAGE.sub(image, source)
        source = LINK.sub(lambda m: keep(f'<a href="{html.escape(m[2])}" rel="noopener">{html.escape(m[1])}</a>'), source)
        source = html.escape(source, quote=False)
        source = BOLD.sub(lambda m: f'<strong>{m[1]}</strong>', source)
        source = ITALIC.sub(lambda m: f'<em>{m[1]}</em>', source)
        while re.search(r'\x00\d+\x00', source):
            source = re.sub(r'\x00(\d+)\x00', lambda m: stash[int(m[1])], source)
        return source

    def table(lines):
        rows = [[cell.strip() for cell in line.strip().strip('|').split('|')] for line in lines]
        head, body = rows[0], rows[2:]
        cells = lambda row, tag: ''.join(f'<{tag}>{inline(cell)}</{tag}>' for cell in row)
        body_rows = ''.join('<tr>' + cells(row, 'td') + '</tr>' for row in body)
        return f'<table><thead><tr>{cells(head, "th")}</tr></thead><tbody>{body_rows}</tbody></table>'

    def listing(lines):
        ordered = bool(re.match(r'\s*\d', lines[0]))
        items = [LIST_ITEM.match(line)[3] for line in lines if LIST_ITEM.match(line)]
        tag = 'ol' if ordered else 'ul'
        return f'<{tag}>{"".join(f"<li>{inline(item)}</li>" for item in items)}</{tag}>'

    out = []
    for chunk in re.split(r'\n{2,}', text.strip('\n')):
        chunk = chunk.strip('\n')
        if not chunk.strip():
            continue
        if re.fullmatch(r'\x01\d+\x01', chunk.strip()):
            out.append(blocks[int(chunk.strip()[1:-1])])
            continue
        lines = chunk.split('\n')
        if len(lines) >= 2 and '|' in lines[0] and re.fullmatch(r'\s*\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)*\|?\s*', lines[1]):
            out.append(table(lines))
        elif all(LIST_ITEM.match(line) for line in lines):
            out.append(listing(lines))
        else:
            out.append('<p>' + '<br>'.join(inline(line) for line in lines) + '</p>')
    result = '\n'.join(out)
    return re.sub(r'\x01(\d+)\x01', lambda m: blocks[int(m[1])], result)


def image_resolver(source_folder, page_dir, source_dir):
    """Build a resolver for images stored next to the question files.

    `source_folder` is the folder on disk holding the question file, `source_dir` its site-relative folder
    and `page_dir` the site-relative folder of the page being written.
    """
    def resolve(url):
        if re.match(r'https?://', url):
            return url, None, None
        site_path = posixpath.normpath(posixpath.join(source_dir, url))
        size = seo.image_size(Path(source_folder) / url) or (None, None)
        relative = posixpath.relpath(site_path, page_dir)
        return '/'.join(quote(part) for part in relative.split('/')), size[0], size[1]
    return resolve
