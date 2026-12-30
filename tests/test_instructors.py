import importlib.util
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('instructors', ROOT / 'builder' / 'instructors.py')
instructors = importlib.util.module_from_spec(spec)
spec.loader.exec_module(instructors)


def section(code, number, names, kind='Lecture'):
    return {'code': code, 'section': number, 'type': kind, 'title': 'Title <b>', 'campus': 'KFUPM Main', 'instructors': names,
            'meetings': [{'days': 'TU', 'start': '0800', 'end': '0850', 'room': '24-146'}]}


TERMS = {262: [section('ICS104', '01', ['AL-TEST,  SAMI']), section('ICS610', '01', ['AL-TEST, SAMI'], 'Thesis')],
         261: [section('MATH101', '02', ['AL-TEST, SAMI']), section('EE202', '01', ['AL-TEST, SAMI'])]}


class InstructorsTest(unittest.TestCase):
    def test_directory_merges_terms_and_skips_supervision_and_old_courses(self):
        directory = instructors.Directory(TERMS, hidden={'ee202'})
        self.assertEqual(list(directory.people), ['sami-al-test'])
        person = directory.people['sami-al-test']
        self.assertEqual(person['name'], 'Sami Al-Test')
        self.assertEqual({term: [s['code'] for s in rows] for term, rows in person['terms'].items()},
                         {262: ['ICS104'], 261: ['MATH101']})

    def test_names_are_cleaned_and_placeholders_dropped(self):
        self.assertEqual(instructors.display_name('AL-TEST,  SAMI'), 'Sami Al-Test')
        self.assertEqual(instructors.display_name('KUMAR, -'), 'Kumar')
        for raw in ('TBA, -', '', None or ','):
            self.assertEqual(instructors.display_name(raw), '')

    def test_course_history_counts_sections_per_term(self):
        directory = instructors.Directory(TERMS)
        by_term = {262: [section('ICS104', '01', ['AL-TEST, SAMI']), section('ICS104', '02', ['AL-TEST, SAMI']),
                         section('ICS104', '51', ['TBA, -'], 'Laboratory')], 261: [section('ICS104', '01', [])]}
        page = instructors.course_history(by_term, directory, '../../../', shown=1)
        self.assertIn('<td>262</td><td>3<br><small>2 Lecture, 1 Laboratory</small></td>', page)
        self.assertIn('Sami Al-Test</a> <small>(2)</small>', page)
        self.assertIn('1 older terms', page)
        self.assertNotIn('Tba', page)
        self.assertIn('no sections', instructors.course_history({}, directory, ''))

    def test_pages_link_and_escape(self):
        directory = instructors.Directory(TERMS)
        block = instructors.course_sections(TERMS[262][:1], 262, '2026-12-28', directory, '../../')
        self.assertIn('href="../../instructors/sami-al-test/"', block)
        self.assertIn('UT 08:00–08:50', block)
        page = instructors.profile_page(directory.people['sami-al-test'], {}, 262, {'ics104': {}}, {}, '../../')
        self.assertIn('href="../../courses/ics104/"', page)
        self.assertNotIn('courses/math101/', page)
        self.assertNotIn('<b>', page)
        self.assertIn('Other semesters', page)
        self.assertIn('no sections', instructors.course_sections([], 262, None, directory, ''))


if __name__ == '__main__':
    unittest.main()
