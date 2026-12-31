import importlib.util
import json
import re
import shutil
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('build', ROOT/'builder/build.py')
build = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(build)


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.ids = set()

    def handle_starttag(self, tag, attrs):
        self.links.extend(value for key,value in attrs if key in {'href','src'} and value)
        self.ids.update(value for key,value in attrs if key == 'id')


class BuildTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        result = build.load(ROOT)
        cls.site, cls.departments, cls.courses, cls.majors, cls.plans = result

    def test_linked_exam_images_render_as_links_around_images(self):
        import mdlite
        html = mdlite.render('[![Stem](assets/a.2x.webp)](assets/a.2x.webp)', lambda url: (url, 40, 20))
        self.assertIn('<a href="assets/a.2x.webp"><img class="exam-image"', html)
        self.assertNotIn('](', html)

    def test_course_metadata_and_plans(self):
        self.assertTrue({'ics108','ics202','swe363','phys102'} <= set(self.courses))
        expected = 'math101 math102 phys101 phys102 chem101 engl101 engl102 engl214 ics104 ise291 coe292 ias111 ias121 ias212 pe101 bus200 cgs392'.split()
        self.assertTrue(all(self.courses[code]['core'] for code in expected))
        self.assertEqual(self.courses['ics108']['prerequisites'], ['ics104'])
        self.assertEqual(self.courses['phys102']['corequisites'], ['math102'])
        self.assertEqual(self.courses['ics381']['prerequisites'], ['ics253'])
        self.assertFalse(self.courses['ics381'].get('corequisites'))
        self.assertIn('STAT201', self.courses['ics381']['requirements_note'])
        self.assertNotIn('STAT319', self.courses['ics381']['requirements_note'])
        self.assertEqual({p['id']:p['credits'] for p in self.plans if p['id'] in {'cs_summer_2026','swe_summer_2026','coe_summer_2026'}}, {'cs_summer_2026':129,'swe_summer_2026':129,'coe_summer_2026':128})

    def test_replaced_course_codes(self):
        for new, old in [('stat201', 'stat319'), ('bus300', 'cgs392')]:
            self.assertEqual(self.courses[new]['replaces'], [old])
            self.assertEqual(self.courses[old]['replaced_by'], new)
            self.assertNotIn(old, self.courses[new].get('equivalents', []))
            listed = {item['id'] for plan in self.plans for item in plan['courses']}
            listed |= {item['id'] for plan in self.plans for pool in plan['elective_pools'] for item in pool['courses']}
            self.assertNotIn(old, listed)
            self.assertIn('has been replaced by', build.course_page(self.courses[old], self.courses))
            self.assertIn('is the replacement for', build.course_page(self.courses[new], self.courses))

    def test_old_courses_are_not_published(self):
        records = json.loads((ROOT/'data'/'courses.json').read_text(encoding='utf-8'))
        old = {(row['department']+row['number']).lower() for row in records if row.get('old')}
        self.assertTrue({'ee202', 'cp206', 'math202'} <= old)
        self.assertFalse(old & set(self.courses))
        for course in self.courses.values():
            for field in ('prerequisites', 'corequisites', 'linked_courses'):
                self.assertFalse(old & set(course.get(field, [])))
        for plan in self.plans:
            self.assertFalse(old & {item['id'] for pool in plan['elective_pools'] for item in pool['courses']})

    def test_term_data_slot_and_profile_data(self):
        shipped = build.load_terms(ROOT, self.courses)
        self.assertEqual(set(shipped), {261})
        finals = shipped[261]['finals']
        self.assertGreater(len(finals), 150)
        self.assertEqual(finals['ics202'], {'date': '2026-12-21', 'time': '19:00'})
        self.assertEqual(finals['math102'], {'date': '2026-12-24', 'time': '19:00'})
        self.assertTrue(all('2026-12-13' <= row['date'] <= '2026-12-24' for row in finals.values()))
        self.assertEqual(shipped[261]['source_url'], 'https://registrar.kfupm.edu.sa/exams-grades/final-exam-schedule/')
        self.assertEqual(build.current_term(self.courses, self.site), 262)
        self.assertEqual(build.current_term(self.courses), 261)
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root/'data'/'terms').mkdir(parents=True)
            def write(name, record):
                (root/'data'/'terms'/name).write_text(json.dumps(record))
            write('261.json', {'term': 261, 'source_url': 'https://example.edu/finals', 'finals': [{'course_id': 'ics108', 'date': '2026-12-20', 'time': '08:00'}, {'course_id': 'math101', 'date': '2026-12-22'}]})
            terms = build.load_terms(root, self.courses)
            self.assertEqual(terms[261]['finals']['ics108'], {'date': '2026-12-20', 'time': '08:00'})
            self.assertEqual(terms[261]['finals']['math101'], {'date': '2026-12-22'})
            bad = [
                ('261.json', {'term': 262, 'finals': []}),
                ('261.json', {'term': 261, 'finals': [{'course_id': 'nope999', 'date': '2026-12-20'}]}),
                ('261.json', {'term': 261, 'finals': [{'course_id': 'ics108', 'date': '2026-02-30'}]}),
                ('261.json', {'term': 261, 'finals': [{'course_id': 'ics108', 'date': '2026-12-20'}, {'course_id': 'ics108', 'date': '2026-12-21'}]}),
                ('261.json', {'term': 261, 'finals': [{'course_id': 'ics108', 'date': '2026-12-20', 'time': '25:00'}]}),
                ('abc.json', {'term': 1}),
            ]
            for name, record in bad:
                for old in (root/'data'/'terms').glob('*.json'):
                    old.unlink()
                write(name, record)
                with self.assertRaises(build.CatalogError, msg=f'{name} {record}'):
                    build.load_terms(root, self.courses)
        data = build.profile_data(self.courses, self.majors, self.plans)
        ise = data['plans']['ise_summer_2026'] if 'ise_summer_2026' in data['plans'] else next(p for p in data['plans'].values() if p['major_id'] == 'ise')
        self.assertEqual(len(ise['semesters']), 8)
        self.assertTrue(all(len(part) <= 8 for part in ise['semesters']))
        self.assertTrue(any(ise['semesters'][0]))
        self.assertIn('ics108', data['info'])
        info = data['info']['ics108']
        self.assertTrue({'code', 'title', 'credits', 'source_url', 'distinct', 'links', 'exams'} <= set(info))
        for item in data['info'].values():
            self.assertTrue(all(link['url'].startswith('http') for link in item['links']))

    def test_profile_and_my_courses_pages(self):
        for page, marker in (('profile', 'profile-view'), ('my-courses', 'my-courses-view')):
            text = (ROOT/'dist'/page/'index.html').read_text()
            self.assertIn(marker, text)
            self.assertIn('noindex', text)
            self.assertNotIn(f'/{page}/', (ROOT/'dist'/'sitemap.xml').read_text())

    def test_search_index_offline_worker_and_feedback_slot(self):
        index = json.loads((ROOT/'dist'/'search-index.json').read_text())
        self.assertEqual(sum(path.startswith('courses/') for _, _, path in index), len(self.courses))
        self.assertTrue(all(path.startswith(('courses/', 'instructors/')) for _, _, path in index))
        self.assertIn(['ICS108', self.courses['ics108']['title'], 'courses/ics108/'], index)
        worker = (ROOT/'dist'/'sw.js').read_text()
        self.assertNotIn('__VERSION__', worker)
        self.assertNotIn('__CORE__', worker)
        self.assertFalse((ROOT/'dist'/'assets'/'sw.template.js').exists())
        self.assertEqual(build.feedback_link({}), '')
        self.assertEqual(build.feedback_link({'feedback_url': ''}), '')
        link = build.feedback_link({'feedback_url': 'https://forms.example.com/a?b=1&c=2'})
        self.assertIn('href="https://forms.example.com/a?b=1&amp;c=2"', link)
        self.assertIn('rel="noopener"', link)
        self.assertEqual(json.loads((ROOT/'data'/'site.json').read_text())['feedback_url'], '')

    def test_new_programs_and_upload_paths(self):
        credits={p['major_id']:p['credits'] for p in self.plans if p['major_id']!='ae'}
        aerospace={p['option']:p['credits'] for p in self.plans if p['major_id']=='ae'}
        self.assertEqual(aerospace,{'Summer training':129,'Internship':128})
        self.assertEqual(credits,{'cs':129,'swe':129,'coe':128,'aics':127,'sde':129,'dse':129,'ee':129,'me':129,'bioe':129,'che':129,'ise':129,'math':126,'phys':125,'chem':123,'ce':129,'eeph':129})
        for item in self.courses:
            folder=ROOT/'archive'/'courses'/item[:-3]/item[-3:]/'syllabi'
            self.assertTrue(folder.is_dir() and any(folder.iterdir()),str(folder))
        self.assertEqual(build.special_course(self.courses['aisc412']['title']),'Senior Project II')
        self.assertIsNone(build.special_course(self.courses['coe413']['title']))

    def test_quizzes_notes_and_major_types_are_separate(self):
        course = self.courses['ics108'].copy()
        course['exams'] = course['exams'] + [
            {'term':261, 'assessment':kind, 'title':build.exam_title(261,kind), 'files':{}}
            for kind in ('major1','major2')
        ]
        course['resources'] = {**course['resources'],'quizzes':[{'term':261,'title':'Sample quiz','file':'quizzes/sample.pdf','anchor':'sample-quiz'}]}
        result = build.course_page(course,self.courses)
        self.assertIn('<th scope="col">Major 1</th>',result)
        self.assertIn('<th scope="col">Major 2</th>',result)
        self.assertLess(result.index('id="quizzes"'),result.index('id="sample-quiz"'))
        self.assertLess(result.index('id="sample-quiz"'),result.index('id="archive-notes"'))
        self.assertNotIn('MCQ JSON',result)
        self.assertNotIn('Syllabus reference',result)
        self.assertEqual(build.special_course(self.courses['ae398']['title']),'Internship')
        self.assertEqual(self.courses['ics480']['prerequisites'],['coe233','ics344'])

    def test_numbered_quizzes_are_a_separate_interactive_exam_type(self):
        self.assertEqual(build.assessment_title('quiz3'), 'Quiz 3')
        self.assertEqual(build.exam_title(221, 'quiz2'), 'Quiz 2 (221)')
        self.assertTrue(build.valid_exam(221, 'quiz6'))
        self.assertFalse(build.valid_exam(221, 'quiz'))
        self.assertEqual(build.exam_type({'term': 221, 'assessment': 'quiz4'}), 'quiz')
        self.assertEqual(build.exam_type({'term': 181, 'assessment': 'final'}), 'final')
        quizzes = [exam for exam in self.courses['ics353']['exams'] if exam['assessment'].startswith('quiz')]
        self.assertEqual(sorted((exam['term'], exam['assessment']) for exam in quizzes),
                         [(201, f'quiz{n}') for n in range(1, 6)] + [(221, f'quiz{n}') for n in range(1, 7)])
        self.assertTrue(all({'mcq', 'written'} <= set(exam['files']) for exam in quizzes))
        self.assertEqual([item['file'] for item in self.courses['ics202']['resources']['quizzes']],
                         [f'quizzes/261_Quiz{n}.pdf' for n in range(1, 6)])

    def test_ics202_slides_zip_is_built_from_archived_pdfs(self):
        import zipfile
        slides = self.courses['ics202']['resources']['slides']
        self.assertEqual(slides[0]['zip_of'], 'slides/261')
        self.assertEqual(len(slides), 15)
        folder = ROOT / 'archive' / 'courses' / 'ics' / '202' / 'slides' / '261'
        self.assertFalse((ROOT / 'archive' / 'courses' / 'ics' / '202' / slides[0]['file']).exists())
        target = Path(tempfile.mkdtemp()) / 'out.zip'
        build.write_zip(folder, target)
        first = target.read_bytes()
        build.write_zip(folder, target)
        self.assertEqual(first, target.read_bytes(), 'the ZIP is deterministic')
        with zipfile.ZipFile(target) as archive:
            self.assertEqual(sorted(archive.namelist()), sorted(path.name for path in folder.iterdir()))
            self.assertEqual(archive.testzip(), None)

    def test_letter_referencing_options_are_marked_no_shuffle(self):
        import json, re
        letters = re.compile(r'^\W*(?:both\s+)?\(?[a-e]\)?\s*(?:and|or|,)\s*\(?[a-e]\)?', re.I)
        for name, numbers in (('232_final', [6, 12, 23]), ('232_midterm', [10, 11]), ('231_final', [3, 4])):
            questions = json.loads((ROOT / 'archive/courses/ics/202/old_exams' / f'{name}_mcq.json').read_text(encoding='utf-8'))
            for number in numbers:
                self.assertIs(questions[number - 1].get('no_shuffle'), True, f'{name} question {number}')
                self.assertTrue(any(letters.match(option) for option in questions[number - 1]['options']))

    def test_documented_durations_only(self):
        def exam(course,term,assessment):
            return next(e for e in self.courses[course]['exams'] if (e['term'],e['assessment'])==(term,assessment))
        self.assertEqual(exam('ics108',241,'midterm')['duration_minutes'],120)
        self.assertEqual(exam('ics108',252,'final')['duration_minutes'],60)
        self.assertEqual(exam('ics202',241,'final')['duration_minutes'],150)
        self.assertNotIn('duration_minutes',exam('ics202',242,'midterm'))

    def test_ias121_uses_shared_chapters_for_dated_and_undated_papers(self):
        ias121 = self.courses['ias121']
        chapter_set, = ias121['chapter_sets']
        chapters = ias121['chapter_sets'][chapter_set]['chapters']
        self.assertEqual(
            list(chapters.values()),
            ['الكتاب', 'العدد والمعدود', 'الأسماء الخمسة', 'الإملاء',
             'الأخطاء الشائعة', 'الممنوع من الصرف', 'الإعراب'],
        )
        exams = {(exam['term'], exam['assessment']): exam for exam in ias121['exams']}
        self.assertEqual(len(exams), 32)
        self.assertEqual(len([term for term, _ in exams if term == 'undated']), 5)
        self.assertTrue(all(exam['chapter_set'] == chapter_set for exam in exams.values()))
        self.assertEqual(exams[232, 'midterm']['duration_source']['page'], 1)
        self.assertEqual(exams[252, 'midterm']['files']['written']['chapters'], ['3', '7'])
        used_chapters = {number for exam in exams.values() for number in exam['files']['mcq']['chapters']}
        self.assertEqual(used_chapters, set(chapters))

    def test_undated_finals_are_labelled_and_grouped_as_finals(self):
        exams = {(exam['term'], exam['assessment']): exam for exam in self.courses['ise291']['exams']}
        for number in (1, 2):
            exam = exams['undated', f'final{number}']
            self.assertEqual(exam['title'], f'Undated final · Model {number}')
            self.assertEqual(sorted(exam['files']), ['mcq', 'source', 'written'])
        self.assertEqual({term for term, _ in exams if term != 'undated'}, {213, 222, 231, 232})

    def test_exam_archive_preserved(self):
        files = [file for course in self.courses.values() for exam in course['exams'] for file in exam['files'].values()]
        self.assertGreaterEqual(sum(item.get('count',0) for item in files),432)
        self.assertGreaterEqual(sum(item['file'].endswith('.pdf') for item in files),18)
        self.assertTrue((ROOT/'archive/courses/ics/108/old_exams/241_midterm_programming.json').is_file())

    def test_linked_lab_syllabus_preserves_both_file_urls(self):
        output = ROOT/'dist/courses'
        original = output/'coe202/syllabi/261_lab.pdf'
        copy = output/'coe203/syllabi/261.pdf'
        self.assertEqual(original.read_bytes(), copy.read_bytes())
        self.assertEqual(self.courses['coe203']['linked_lectures'], ['coe202'])
        self.assertIn('bioe202', self.courses['bioe201']['linked_courses'])
        self.assertFalse(self.courses['bioe202']['syllabi'])
        self.assertTrue(self.courses['bioe202']['syllabus_links'])

    def test_recent_syllabi_and_completed_descriptions(self):
        recent = 'chem101 coe292 ise291 math101 math102 math201 math208 phys101 phys102'.split()
        for code, course in self.courses.items():
            self.assertTrue(course['description'].strip(), code)
        for cid in recent:
            with self.subTest(course=cid):
                self.assertTrue((ROOT/f'dist/courses/{cid}/syllabi/261.pdf').is_file())
                self.assertIn({'term':261,'lab':False,'file':'syllabi/261.pdf'}, self.courses[cid]['syllabi'])
                self.assertTrue(self.courses[cid]['books'])

    def test_ics353_resources_and_requirements(self):
        course = self.courses['ics353']
        self.assertEqual(course['prerequisites'], ['ics202'])
        self.assertIn('ICS253 or MATH210', course['requirements_note'])
        quizzes = course['resources']['quizzes']
        self.assertEqual([item['term'] for item in quizzes].count(201), 10)
        self.assertEqual([item['term'] for item in quizzes].count(221), 6)
        homeworks = course['resources']['homeworks']
        self.assertEqual([item['term'] for item in homeworks], [261, 261])
        result = build.course_page(course, self.courses)
        self.assertIn('id="quizzes"', result)
        self.assertIn('id="homeworks"', result)
        self.assertNotIn('id="slides"', result)  # a tab exists only when the course has that material
        self.assertIn('201_Quiz%201%20Solution%20.pdf', result)

    def test_course_stats_supports_sections(self):
        course = {**self.courses['ics108'],'sections':[{'term':261,'section':'01','instructor':'Example lecturer','type':'Lecture'}]}
        build.course_resources(ROOT,'ics108',course)
        html = build.statistics_page(course,self.plans)
        expected = {plan['major_id'] for plan in self.plans if any(c['id']=='ics108' for c in plan['courses'])}
        self.assertIn(f'{len(expected)} majors',html)
        self.assertIn('Example lecturer',html)
        course['sections'] *= 2
        with self.assertRaisesRegex(build.CatalogError,'duplicate section'):
            build.course_resources(ROOT,'ics108',course)

    def test_invalid_key_and_missing_diagram(self):
        questions = [{'question_text':'Choose one','options':['A','B'],'correct_index':True}]
        with self.assertRaisesRegex(build.CatalogError,'zero-based'):
            build.validate_questions(questions,'mcq','example',ROOT)
        questions[0].update(correct_index=0, question_text='![diagram](missing.png)')
        with self.assertRaisesRegex(build.CatalogError,'missing file'):
            build.validate_questions(questions,'mcq','example',ROOT)
        with self.assertRaisesRegex(build.CatalogError,'unsafe file path'):
            build.file_path(ROOT,'../courses.json')

    def test_question_key_matches_reordered_choices_and_copied_figures(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            (folder/'graph.png').write_bytes(b'graph')
            (folder/'copy.png').write_bytes(b'graph')
            (folder/'other.png').write_bytes(b'other graph')
            hashes = {}
            original = {'question_text':'Read the graph. ![Graph](graph.png)', 'options':['4', '3']}
            copy = {'question_text':'Read the graph.  [![Figure](copy.png)](copy.png)', 'options':['3', '4']}
            self.assertEqual(build.question_key(original, folder, hashes), build.question_key(copy, folder, hashes))
            copy['question_text'] = 'Read the graph. ![Graph](other.png)'
            self.assertNotEqual(build.question_key(original, folder, hashes), build.question_key(copy, folder, hashes))

    def test_question_ids_survive_reordering_and_differ_between_exams(self):
        questions = [
            {'question_text':'First','options':['a','b'],'correct_index':0},
            {'question_text':'Second','options':['a','b'],'correct_index':1},
            {'question_text':'First','options':['b','a'],'correct_index':0},
        ]
        ids = build.question_ids(questions, 'ics108', '241-midterm', 'mcq', ROOT, {})
        self.assertEqual(len(set(ids)), 3)
        self.assertTrue(all(re.fullmatch(r'[0-9a-f]{12}(?:-\d+)?', value) for value in ids))
        self.assertTrue(ids[2].endswith('-2'))
        reordered = build.question_ids(list(reversed(questions[:2])), 'ics108', '241-midterm', 'mcq', ROOT, {})
        self.assertEqual(reordered, [ids[1], ids[0]])
        other = build.question_ids(questions[:1], 'ics108', '241-final', 'mcq', ROOT, {})
        self.assertNotEqual(other[0], ids[0])

    def test_built_exam_catalog_carries_question_ids(self):
        page = (ROOT/'dist/courses/ics108/exam/index.html').read_text(encoding='utf-8')
        data = json.loads(re.search(r'<script id="catalog-data" type="application/json">(.*?)</script>', page, re.S)[1])
        for exam in data['exams']:
            for fmt, entry in exam['files'].items():
                if 'count' in entry:
                    self.assertEqual(len(entry['question_ids']), entry['count'])

    def test_completion_status_rules_and_ranking(self):
        base = {'syllabi': [], 'exams': [], 'resources': {}, 'cutoffs': []}
        status = lambda **extra: build.course_status({**base, **extra})
        self.assertEqual(status()[0], 'empty')
        self.assertEqual(status(syllabi=[1])[0], 'syllabus')
        self.assertEqual(status(resources={'books': [1]})[0], 'partial')
        self.assertEqual(status(syllabi=[1], resources={'books': [1]})[0], 'partial')
        self.assertEqual(status(syllabi=[1], resources={'books': [1]}, description='x')[0], 'documented')
        mcq = [{'files': {'mcq': {'count': 1}}}]
        full = status(syllabi=[1], exams=mcq, description='x', chapter_sets={'a': {}})
        self.assertEqual(full, ('complete', []))
        self.assertEqual(status(syllabi=[1], exams=mcq, description='x')[1], ['chapter tags'])
        self.assertEqual(build.course_status({**base, 'syllabi': [1], 'resources': {'books': [1]}})[1], ['description'])
        plans = [{'major_id': 'cs', 'courses': [{'id': 'a'}, {'id': 'b'}]}, {'major_id': 'swe', 'courses': [{'id': 'a'}]}]
        self.assertEqual(build.plan_demand(plans), {'a': (2, ['cs', 'swe']), 'b': (1, ['cs'])})

    def test_completion_page_is_developer_only_with_graphs_and_ranking(self):
        page = (ROOT/'dist/completion/index.html').read_text(encoding='utf-8')
        self.assertIn('data-non-dev', page)
        for marker in ('class="chart donut"', 'class="chart bars"', 'class="chart heatmap"', 'id="work-table"', '<summary>Show as a table</summary>'):
            self.assertIn(marker, page)
        self.assertEqual(page.count('role="img"'), 3)
        scores = [int(value) for value in re.findall(r'<td>(\d+)</td><td class="majors-cell">', page)]
        self.assertEqual(scores, sorted(scores, reverse=True))
        self.assertTrue(scores and scores[0] > 0)

    def test_cutoff_display_and_validation(self):
        course = {'id':'ics108','cutoffs':[{'term':261,'out_of':120,'grades':{'A+':110,'A':100.5}},{'term':252,'out_of':85,'grades':{'A':78}}]}
        build.course_resources(ROOT,'ics108',course)
        html = build.cutoffs_panel(course,'../../')
        self.assertIn('Out of 120',html)
        self.assertIn('Out of 85',html)
        self.assertIn('<td>110</td>',html)
        self.assertIn('<td>100.5</td>',html)
        self.assertNotIn('/ 120',html)
        course['cutoffs'][0]['grades']['A+']=121
        with self.assertRaisesRegex(build.CatalogError,'bound'):
            build.course_resources(ROOT,'ics108',course)

    def test_rejects_invalid_syllabus_term(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            (path/'archive/courses/ics/108/syllabi').mkdir(parents=True)
            (path/'archive/courses/ics/108/syllabi/264.pdf').write_bytes(b'%PDF-1')
            with self.assertRaisesRegex(build.CatalogError,'invalid syllabus filename'):
                build.discover_course(path,'ics108',{})

    def test_link_targets_and_clean_output(self):
        output = ROOT/'dist'
        self.assertTrue((output/'index.html').is_file(), 'Run the builder first')
        self.assertFalse((output/'archive.json').exists())
        self.assertFalse((output/'data').exists())
        for page in output.rglob('*.html'):
            parser = Links()
            parser.feed(page.read_text())
            for link in parser.links:
                parts = urlsplit(link)
                if parts.scheme or parts.netloc:
                    continue
                if not parts.path:
                    if parts.fragment:
                        self.assertIn(parts.fragment,parser.ids,f'{page}: {link}')
                    continue
                path = page.parent/unquote(parts.path)
                if path.is_dir():
                    path /= 'index.html'
                self.assertTrue(path.is_file(),f'{page}: broken link {link}')

    def test_published_asset_versions_match_content(self):
        import hashlib
        import re
        output = ROOT/'dist'
        page = (output/'courses/ics108/index.html').read_text()
        for name, ext in [('app','js'),('style','css')]:
            match = re.search(rf'assets/{name}\.([a-f0-9]{{16}})\.{ext}',page)
            self.assertIsNotNone(match, f'Missing fingerprinted {name} asset')
            contents = (output/match.group()).read_bytes()
            self.assertEqual(match.group(1),hashlib.sha256(contents).hexdigest()[:16])

    def test_escaping(self):
        self.assertNotIn('</script>',build.json_script({'x':'</script><script>'}))


if __name__ == '__main__':
    unittest.main()
