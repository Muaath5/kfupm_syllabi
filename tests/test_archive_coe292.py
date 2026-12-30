import contextlib
import importlib.util
import io
import json
import pathlib
import shutil
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('archive_coe292', ROOT / 'tools' / 'archive_coe292.py')
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)


def entry(kind, ident, name):
    link = f'https://drive.google.com/drive/folders/{ident}' if kind == 'folder' else f'https://drive.google.com/file/d/{ident}/view?usp=drive_web'
    return f'<div class="flip-entry"><a href="{link}"><div><div class="flip-entry-title">{name}</div></a></div>'


TREE = {tool.DRIVE: [('folder', 'term', '251-COE292')],
        'term': [('folder', 'slides', '01 My Slides'), ('folder', 'exams', '03 Old Exams')],
        'slides': [('file', 'a', 'Ch 1.pptx'), ('file', 'b', 'Ch 2.pptx')],
        'exams': [('file', 'c', 'Search.pdf'), ('file', 'd', 'Copy of Search.pdf'), ('file', 'e', 'run.html')]}


def fake(url):
    ident = url.split('id=')[1].split('&')[0]
    if 'embeddedfolderview' in url:
        return ('<div class="flip-list">' + ''.join(entry(*row) for row in TREE[ident])).encode()
    return b'same exam' if ident in 'cd' else f'file {ident}'.encode()


def fresh_catalog(root, department, number):
    """A copy of courses.json without the records the download tool adds."""
    courses = json.loads((ROOT / 'data' / 'courses.json').read_text())
    course = next(c for c in courses if c['department'] == department and c['number'] == number)
    for key in ('quizzes', 'slides', 'other_resources', 'archive_notes'):
        course.pop(key, None)
    (root / 'data' / 'courses.json').write_text(json.dumps(courses, indent=2) + '\n')


class DriveTest(unittest.TestCase):
    def test_folders_become_records_and_copies_are_stored_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / 'data').mkdir()
            fresh_catalog(root, 'COE', '292')
            with contextlib.redirect_stdout(io.StringIO()):
                saved, failed = tool.archive(root, fake)
                again, _ = tool.archive(root, fake)
            course = next(c for c in json.loads((root / 'data' / 'courses.json').read_text())
                          if c['department'] == 'COE' and c['number'] == '292')
            self.assertEqual((saved, again, len(failed)), (3, 0, 1))
            self.assertEqual([row['zip_of'] for row in course['slides']], ['drive/251/01-my-slides'])
            rows = [row for row in course['other_resources'] if row['id'].startswith('coe292-drive-')]
            self.assertEqual([row['file'] for row in rows], ['drive/251/03-old-exams/search.pdf'])


if __name__ == '__main__':
    unittest.main()
