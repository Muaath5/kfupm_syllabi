import contextlib
import importlib.util
import io
import json
import pathlib
import shutil
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


tool = load('archive_coe233', ROOT / 'tools' / 'archive_coe233.py')
convert_tool = load('coe233_to_pdf', ROOT / 'tools' / 'coe233_to_pdf.py')
FORM = '<script>var FB_PUBLIC_LOAD_DATA_ = [null,["About",[[1,"Pick one",null,2,[[5,[["A"],["B"]],1]]]],null,null,null,null,null,null,"Quiz 0"],"/forms","Quiz 0"];</script>'


def fake(url):
    if 'forms.gle' in url:
        return FORM.encode()
    if '1JIy9VVvgX1H9j40fNC4IVLWMS4YOdoNe' in url:
        return b'<html>Sign in</html>'
    return b'PK\x03\x04word/' if '1rs2Kq' in url else b'%PDF-1.4 test'


def fresh_catalog(root, department, number):
    """A copy of courses.json without the records the download tool adds."""
    courses = json.loads((ROOT / 'data' / 'courses.json').read_text())
    course = next(c for c in courses if c['department'] == department and c['number'] == number)
    for key in ('quizzes', 'slides', 'other_resources', 'archive_notes'):
        course.pop(key, None)
    (root / 'data' / 'courses.json').write_text(json.dumps(courses, indent=2) + '\n')


class CollectionTest(unittest.TestCase):
    def test_downloads_are_registered_and_web_pages_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / 'data').mkdir()
            fresh_catalog(root, 'COE', '233')
            original = tool.to_pdf
            tool.to_pdf = lambda data, extension: (data, extension)
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    saved, failed = tool.archive(root, fake)
                    again, _ = tool.archive(root, fake)
            finally:
                tool.to_pdf = original
            copy = root / 'converted'
            shutil.copytree(root / 'data', copy / 'data')
            shutil.copytree(root / 'archive', copy / 'archive')
            with contextlib.redirect_stdout(io.StringIO()):
                done, errors = convert_tool.run(copy, lambda source: b'%PDF-1.4 made')
            rows = next(c for c in json.loads((copy / 'data' / 'courses.json').read_text())
                        if c['department'] == 'COE' and c['number'] == '233')['quizzes']
            self.assertEqual((done > 0, errors), (True, []))
            self.assertTrue(all(row['file'].endswith('.pdf') and (copy / 'archive/courses/coe/233' / row['file']).is_file() for row in rows))
            folder = root / 'archive' / 'courses' / 'coe' / '233'
            self.assertEqual(len(failed), 1)
            self.assertIn('252 Exam 1', failed[0])
            self.assertEqual(again, 0)
            self.assertFalse((folder / 'old_exams' / '252_major1_source.pdf').exists())
            self.assertTrue((folder / 'old_exams' / '252_major2_source.pdf').is_file())
            self.assertIn('- A', (folder / 'quizzes' / '231' / 'quiz-0.md').read_text())
            course = next(c for c in json.loads((root / 'data' / 'courses.json').read_text())
                          if c['department'] == 'COE' and c['number'] == '233')
            self.assertEqual(len(course['quizzes']), len(tool.FOLDER_FILES) + len(tool.FORMS))
            self.assertEqual(len({row['id'] for row in course['quizzes']}), len(course['quizzes']))
            self.assertIn('quizzes/242/part-1/quiz-1.docx', [row['file'] for row in course['quizzes']])


if __name__ == '__main__':
    unittest.main()
