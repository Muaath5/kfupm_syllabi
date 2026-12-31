# Course archive guide

## Apply the redesign

The release patch targets `Muaath5/kfupm_syllabi` at commit `5d39f0e2e9b6a6a5ea64c9302b89e69d4f78e87d`. On `main` with a clean working tree, run `git apply --check` with the downloaded patch, then `git apply --index` with the same patch. Review the staged changes, run the checks below, and commit. The patch handles deleted and moved files as well as additions. It fails safely if a change overlaps the current checkout.

The source ZIP contains the complete resulting repository. The patch extends the catalog and comparison, adds official plan metadata, and prepares tracked upload folders. Existing course files stay in place.

Choose **GitHub Actions** as the Pages source. Keep the existing custom domain and DNS. The included workflow builds and runs checks on PRs. A push to `main` publishes `dist/`. GitHub reads workflows from the repository-root `.github/workflows/`.

```sh
python3 builder/build.py
python3 -m unittest discover -s tests -v
npm ci --ignore-scripts --no-audit --no-fund
npm test
```

To preview locally, run `python3 -m http.server 8000 --directory dist` and open `http://localhost:8000/`. HTTP is required for the browser to fetch question files. The generated output stays untracked. Generated HTML uses content-based filenames for the app JavaScript and CSS so a new build loads assets from the same release.

## What lives where

| Source | Purpose |
| --- | --- |
| `data/site.json` | Site name, canonical domain, university name, contact, Analytics, and Search Console verification |
| `data/departments.json` | Course prefixes and their display names |
| `data/courses.json` | Course records and optional resource metadata |
| `data/majors.json` | Major IDs and available plan IDs |
| `data/plans/*.json` | Versioned degree plans with source links and semester credit totals |
| `data/offerings/` | Archived registrar sections per term, written by `tools/archive_offerings.py`. Course pages show the current term's sections and instructor profiles are built from them |
| `data/instructors.json` | Optional sourced `title` and `bio` per instructor profile, keyed by the profile's URL slug, each with an https `source_url`. Use official university pages only |
| `current_term` in `data/site.json` | The semester shown on course pages and profiles; change it when a new semester starts |
| `archive/courses/ics/108/syllabi/252.pdf` | A syllabus published at `/courses/ics108/syllabi/252.pdf` |
| `archive/courses/ics/108/old_exams/252_final_mcq.json` | A question set published at `/courses/ics108/old_exams/252_final_mcq.json` |
| `layouts/base.html` | The common page layout |
| `builder/build.py` | Course discovery, validation, and static page generation |
| `assets/` | CSS, browser code, brand assets, Markdown and LaTeX renderers |

The archive publishes course files under `/courses/<course>/`. The migration redirects older `/courses/ics_108/` pages to `/courses/ics108/`. Update bookmarks or links that point directly to legacy PDF and JSON download paths. All original PDFs and diagram assets retain their bytes. The term 252 ICS108 final JSON adds chapter tags while preserving questions and answer keys.

## Courses

Course identifiers are derived from `department` and `number`. The editor enters `"department": "ICS"` and `"number": "108"`. The archive folder is `ics/108`, and the builder uses `ics108` for public URLs and catalog references. Set `credits` to a number, including fractions where applicable. Use course ID arrays for `prerequisites`, `corequisites` and `equivalents` (different courses that count as each other, such as ISE291 and DATA211; list it on both records). A course whose code changed is a replacement, not an equivalent: put `replaces` on the new record only, such as `"replaces": ["stat319"]` on STAT201. Both pages then show a notice, and degree plans must list the new code. Put requirements with alternatives or cohort-specific wording in `requirements_note`. `has_lab`, `has_recitation`, and `core` are optional booleans that default to false. `core` affects major comparisons. Set `old` to true for a course that is no longer taught: its record and archived files stay in the repository, but the site leaves it out of every page, search, elective list and prerequisite list. A plan cannot require an old course. Check `data/offerings/courses.json` before marking one.

Set `source_url` to the official course source. Use `description` for a short plain-text description when one is available. Add a department entry when introducing a new prefix. Plan credit values come from their respective degree plans, and the comparison uses those values. Elective slots contribute to plan credits. Shared and unique course lists use exact course IDs and separate core and other courses. Summer training, internships, and senior project courses are recognized by title. Their pages remain available from Special Courses, with each plan’s codes and credits side by side. The main catalog hides these entries.

Syllabi are discovered from `syllabi/261.pdf` and `syllabi/261_lab.pdf`. The latest available course and lab syllabus are selected independently. A course can have an academic lab before its lab syllabus is archived. Upload to `archive/courses/<department>/<number>/syllabi/`. Empty upload directories contain a `.gitkeep` so they appear on GitHub.

For a lab with its own course code, set `linked_lectures` on the lab record using the verified lecture IDs, such as `["coe202"]` on COE203. Both course pages show the relationship. Store the lab's own PDF in its folder as `syllabi/<term>.pdf`. The linked download uses the course code of the PDF's owner.

## Elective comparisons

Elective requirements are stored as `kind: "elective"` entries in a plan’s `semesters`. Each slot has its published `code` such as `IAS xxx` or `ICS/SWE xxx`, plus `group`, `label`, and `credits`. The comparison groups slots by code and category. Two different uses of `XXX xxx` stay separate. Use a plan’s optional `elective_pools` array for explicitly named choices, with `label`, `source_url`, and `course_ids`. Include each option’s catalog entry with its upload folder. Exclude courses required by that same plan from its elective pools.

The **Electives** view in Compare Majors shows Common Electives and the two Distinct Electives lists by exact course ID. Both comparison views show the code, slot count, and credits for common and distinct elective requirements. Published eligibility rules appear under **Elective requirements and sources**. Link range-based policies through `elective_policy_sources` entries with `label` and `url`.

## Course statistics

Open **Course statistics** from a course page. The page lists the majors whose published plans explicitly name the course, the scheduled semester, and the credit hours assigned in each plan.

The page also shows **Sections by term**, built from `data/offerings/`: the number of sections, their types and instructors for every archived term. Nothing needs to be added by hand.

To add section records from another source, add an optional `sections` array to the course record. Use `term`, `section`, and `instructor`, with an optional `type` of `Lecture`, `Lab`, or `Recitation`. Link the reference using a course-relative `file` or HTTPS `url`, when available.

```json
"sections": [
  {"term": 261, "section": "01", "instructor": "Instructor name", "type": "Lecture"}
]
```

The archived sections table appears after section records are added.

## Course pages and bookmarks

A course page has one tab for each kind of material, and a tab appears only when the course has something for it:

| Tab | What fills it |
| --- | --- |
| Overview | Description, requirements, linked and equivalent courses, what it opens, majors, syllabus history, grade cutoffs, `other_resources`, this term's instructors |
| Old exams | Every exam except quizzes, plus `other_resources` whose title starts with `Old questions`. A table from six exams up |
| Quizzes | Numbered quiz exams, then `quizzes` and `lab_quizzes` files |
| Homeworks, Projects | `homeworks`, `projects` |
| Labs | This term's lab sections and `lab_reports` |
| Slides, Books | `slides` and `presentations`, `books` |
| Sections | This term's lecture sections and earlier terms, from `data/offerings/` |
| Archive notes | `archive_notes`, developer mode only |

The open tab is in the address (`…/courses/ics108/#exams`) and is remembered for each course. Links to a single exam, syllabus or file open the right tab.

Visitors can bookmark resources using the outline icon beside each item and pin a course to the home page. **Saved** in the menu opens the bookmarks on that device.

## Resources

All local paths in a course record are relative to that course’s folder. Terms are integers such as `261`. File names within a course can be organized by topic or term. Use short, stable names so existing links continue to resolve.

Ordinary resource arrays include `quizzes`, `lab_quizzes`, `homeworks`, `slides`, `presentations`, and `other_resources`. Each entry uses a `file` or HTTPS `url`, a `term`, and optionally a `title`, `instructor`, and stable `id` for a shareable link.

```json
"quizzes": [
  {"term": 261, "title": "Quiz 2 — Recursion", "file": "quizzes/261/quiz-2.pdf"}
]
```

For projects and lab reports, `requirements` is an array of relative filepaths. `samples` is an array of records with `author` and either `file` or `url`. A `file` or `url` can also be attached directly to the project or lab report record.

```json
"projects": [
  {
    "id": "project-261-library-system",
    "term": 261,
    "title": "Library system",
    "requirements": ["projects/261/library-system/requirements.pdf"],
    "samples": [{"author": "Muaath_5", "url": "https://example.com/library-system"}]
  }
]
```

`books` records take `title`, optional `authors`, `edition`, `isbn`, `terms`, `source_file`, and a book `url` or `file`. Record terms only when supported by the syllabus or other source. An exam links to the syllabus and book entries for its exact term. Set `telegram_groups` to records with `url`, optional `title`, and optional `term` for a term-specific group.

## Exams and chapters

Store exams in a course’s `old_exams/` folder. Use `<term>_<midterm|final|major1|major2|quiz1|quiz2>_<mcq|written|programming>.json`. Numbered quizzes (`quiz1`, `quiz2`, ...) appear as **Quiz N** in the **Quizzes** tab and share one "Quiz" type in Endless Practice. Original PDFs use the same term and assessment, optionally ending in `_paper`, `_solution` or `_source` before `.pdf`. The exam listing groups files by term and assessment. The viewer still loads the MCQ JSON internally.

MCQs use `question_text`, `options`, and zero-based `correct_index`, with optional `section`, `hints`, `explanation`, and `no_shuffle`. Set `"no_shuffle": true` on any question whose options point at each other by letter ("(a) and (e)", "Both (b) and (d) are correct"). Such questions keep the printed order, and the site also detects them on its own. Options such as "None of the given answers is correct" are shuffled with the rest but always stay last. Written and programming arrays use `question_text`, `solution`, and optional `section`. Text supports Markdown and LaTeX. Keep referenced diagrams in `old_exams/assets/` and use Markdown paths relative to the JSON file. Name an image `*.2x.webp` when it was cut at twice its display size; the site then shows it at half size.

The course `exams` array records optional duration and chapter information. Use the printed duration as `duration_minutes` and cite the paper with `duration_source`. A source exam with no documented duration opens untimed. Give an entry a `title` when its file is a question bank rather than one sitting, for example "Midterm question bank (253)". The custom and chapter exam builders accept an optional duration set by the student. Written and programming questions offer solution review and printing.

```json
"exams": [
  {
    "term": 252,
    "assessment": "final",
    "duration_minutes": 60,
    "duration_source": {"file": "old_exams/252_final.pdf", "page": 1},
    "chapter_set": "java-252"
  }
],
"chapter_sets": {
  "java-252": {
    "title": "Term 252 syllabus",
    "chapters": {"9": "Chapter 9 · Exceptions and files"},
    "source_file": "syllabi/252.pdf",
    "source_page": 2
  }
}
```

The leading numeric component of a `section` such as `7.8` identifies chapter `7`. Exams can share a chapter set when their chapter numbering comes from the same curriculum. Otherwise chapter practice separates them by exam. Exam by Chapter offers a graded MCQ exam and a separate written practice session when those formats have questions in the selected chapter. Full and custom exams also include untagged questions. ICS108 ships with chapter practice sourced to the term 252 syllabus.

The timed viewer saves an absolute deadline, answer choices, and option order in the same browser. It grades on submission or expiry. Model-solution printing puts the correct answer first. Position-dependent options retain their source labels in print and their source order during the exam. This keeps answers such as “Both A and C” tied to the original labels.

## Slides and ZIP downloads

Store slides in the course folder, for example `slides/261/`, and list each file as a `slides` entry with `term`, `title` and `file`. To offer the whole folder as one download, add an entry with `"zip_of": "slides/261"` and a `"file"` that ends in `.zip` (for example `slides/261_ICS202_slides.zip`). The builder creates that ZIP in the published site from the files in the folder. Do not commit the ZIP itself. Prefix titles with the lecture number (`01 — Review`) so they sort in order.

## Student-collected grade cutoffs

Store one record per course and term. Use `out_of` for the denominator and `grades` for documented minimums or the lowest reported scores. If the values are estimates, add a short `note`. Keep the results, source message, or survey linked when available. A screenshot or spreadsheet can be linked while transcribed bounds are pending.

```json
"cutoffs": [
  {
    "term": 261,
    "out_of": 120,
    "grades": {"A+": 112, "A": 105.5},
    "note": "Lowest scores reported in the student survey.",
    "file": "cutoffs/261-results.pdf",
    "survey_url": "https://example.com/student-survey"
  }
]
```

These are example values for the format. The UI prints the denominator once above the table. The table itself contains a grade and its minimum, and only the supplied grades appear.

## Site settings and term data

`data/site.json` has an optional `feedback_url`. Leave it empty to hide the feedback link; set it to your form's address (http or https) and the link appears in the menu on every page after the next build.

Final exam dates live in `data/terms/<term>.json`, for example `data/terms/261.json`. See `data/terms/README.md` for the format. The build validates every date and course id. My courses shows the official date when the current term has one and otherwise lets students enter their own date.
