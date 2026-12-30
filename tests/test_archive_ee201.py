import contextlib
import importlib.util
import io
import json
import pathlib
import shutil
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('archive_ee201', ROOT / 'tools' / 'archive_ee201.py')
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)


def fake(url):
    ident = url.split('id=')[1].split('&')[0]
    if 'embeddedfolderview' not in url:
        return b'%PDF-1.4 ' + ident.encode()
    rows = {tool.MAJORS: [('drive/folders/solved', 'Solved'), ('file/d/a/view', '241 Major 1.pdf')],
            'solved': [('file/d/b/view', '241 Major 1.pdf')],
            tool.HOMEWORKS: [('file/d/c/view', 'HW 5.pdf')]}[ident]
    return ('<div class="flip-list">' + ''.join(
        f'<a href="https://drive.google.com/{link}"><div class="flip-entry-title">{name}</div></a>' for link, name in rows)).encode()


class MajorsTest(unittest.TestCase):
    def test_blank_and_solved_copies_and_homeworks(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / 'data').mkdir()
            shutil.copy(ROOT / 'data' / 'courses.json', root / 'data')
            with contextlib.redirect_stdout(io.StringIO()):
                saved, failed = tool.archive(root, fake)
                again, _ = tool.archive(root, fake)
            self.assertEqual((saved, again, failed), (3, 0, []))
            folder = root / 'archive' / 'courses' / 'ee' / '201'
            self.assertTrue((folder / 'old_exams' / '241_major1_paper.pdf').is_file())
            self.assertTrue((folder / 'old_exams' / '241_major1_solution.pdf').is_file())
            course = next(c for c in json.loads((root / 'data' / 'courses.json').read_text())
                          if c['department'] == 'EE' and c['number'] == '201')
            self.assertEqual([row['file'] for row in course['homeworks'] if row['id'] == 'ee201-261-hw5'], ['homeworks/261/hw-5.pdf'])


if __name__ == '__main__':
    unittest.main()
