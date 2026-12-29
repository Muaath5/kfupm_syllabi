import importlib.util
import json
import pathlib
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('archive_offerings', ROOT / 'tools' / 'archive_offerings.py')
offerings = importlib.util.module_from_spec(spec)
spec.loader.exec_module(offerings)

ROW = {
    'subjectCourse': 'ICS474', 'sequenceNumber': '01', 'courseReferenceNumber': '12066',
    'courseTitle': 'Data &amp; Things', 'creditHours': None, 'creditHourLow': 3,
    'faculty': [{'displayName': 'NAME, SOME', 'emailAddress': 'x@example.com', 'bannerId': '1'}],
    'meetingsFaculty': [{'meetingTime': {'monday': True, 'wednesday': True, 'beginTime': '0800',
                                         'endTime': '0915', 'building': '24', 'room': '125'}}],
}


class OfferingsTest(unittest.TestCase):
    def test_section_keeps_no_personal_data_by_default(self):
        record = offerings.section(ROW)
        self.assertEqual(record['title'], 'Data & Things')
        self.assertEqual(record['credits'], 3)
        self.assertEqual(record['meetings'][0]['days'], 'MW')
        self.assertEqual(record['meetings'][0]['room'], '24-125')
        self.assertNotIn('NAME', json.dumps(record))
        self.assertNotIn('example.com', json.dumps(offerings.section(ROW, instructors=True)))

    def test_terms_without_names_are_fetched_again(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = pathlib.Path(tmp)
            self.assertFalse(offerings.archived(folder / '261.json', False))
            offerings.write_term(folder, 261, '202610', [offerings.section(ROW)])
            self.assertTrue(offerings.archived(folder / '261.json', False))
            self.assertFalse(offerings.archived(folder / '261.json', True))
            offerings.write_term(folder, 261, '202610', [offerings.section(ROW, instructors=True)])
            self.assertTrue(offerings.archived(folder / '261.json', True))

    def test_summary_and_not_offered(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = pathlib.Path(tmp)
            offerings.write_term(folder, 261, '202610', [offerings.section(ROW)])
            courses, terms = offerings.summarize(folder, offerings.BASE)
            self.assertEqual(courses, {'ics474': {'261': 1}})
            catalog = [{'department': 'ICS', 'number': '474', 'title': 'A'},
                       {'department': 'CP', 'number': '206', 'title': 'B'}]
            self.assertEqual(offerings.not_offered(catalog, courses, terms)[1], [('cp206', None, 'B')])


if __name__ == '__main__':
    unittest.main()
