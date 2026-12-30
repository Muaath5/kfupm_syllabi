---
name: maintain-kfupm-syllabi
description: Develop and maintain Muaath5/kfupm_syllabi, Muaath KFUPM Archive (MKA). Use for syllabus and course updates, degree-plan comparisons, study-resource uploads, converting exam PDFs into interactive practice, changing the static UI, checking GitHub Pages builds, and delivering single-commit patches for main.
---

# Maintain Muaath KFUPM Archive (MKA)

Use the checked-out builder, tests, and `CONTENT_GUIDE.md` as the source of truth for implemented fields. Treat older prototypes and delivered patches as historical until their changes are present on the target branch. Honor the maintainer's latest request if it changes a convention below. [Repository](https://github.com/Muaath5/kfupm_syllabi) · [Public site](https://syllabi.muaath.dev) · [Content guide](https://github.com/Muaath5/kfupm_syllabi/blob/main/CONTENT_GUIDE.md) · planned features in `ROADMAP.md` (record ideas there; build them only when asked)

## Find the source

| Repository path | Responsibility |
| --- | --- |
| `builder/build.py`, `layouts/base.html` | Validation, route generation, shared HTML, and public file paths |
| `assets/app.js`, `assets/exam.js`, `assets/style.css` | Catalog and comparison, interactive exams, and responsive layout |
| `data/site.json` | Site and university identity, canonical URL, contact, `google_analytics_id`, and `google_site_verification` |
| `data/departments.json`, `data/courses.json` | Display names, course records, and optional resource metadata |
| `data/majors.json`, `data/plans/*.json` | Stable major IDs and sourced degree plans |
| `archive/courses/<department>/<number>/` | PDFs, exam JSON, figures, books, and other student resources |
| `CNAME`, `.github/workflows/pages-deploy.yml`, `tests/` | Custom domain, Pages workflow, and checks |

Keep configuration, application code, tests, and this file at the repository root in their existing locations. Keep course files in `archive/` and register optional resource metadata on the course itself. Treat `dist/` and `dist.new/` as generated build output.

## Update courses and resources

- Enter `"department": "ICS"` and `"number": "108"` in the catalog. The internal course ID and URL slug are `ics108`. The physical directory is `archive/courses/ics/108/`, and its public counterpart is `/courses/ics108/`. Use the existing lowercase ID in references and preserve published file paths and bookmark anchors.
- Verify titles, descriptions, credits, prerequisites, and corequisites against the official KFUPM bulletin or the relevant academic department. Paraphrase descriptions. Store credits as numbers, prerequisite and corequisite IDs in `prerequisites` and `corequisites`, and alternatives or qualifications in `requirements_note`. The optional `has_lab`, `has_recitation`, and `core` flags default to false.
- Use integer terms. In `251`, `252`, and `253`, the last digit means first, second, and summer respectively. Store lecture syllabi as `syllabi/261.pdf` and same-code lab syllabi as `syllabi/261_lab.pdf`. Track empty upload folders with `.gitkeep`. For a separately coded lab, put its PDF in its own `syllabi/` and set `linked_lectures` on the lab catalog entry, as with COE203 linking to COE202.
- Keep the latest syllabus and lab terms independent. Put the lab button first. Use labels such as **Syllabus (261)** and **Linked Course Syllabus (261)**. The downloaded filename uses the PDF owner's code, such as `COE203_261.pdf`. Use **Syllabus (Coming Soon)** for a missing lecture syllabus.
- Register quizzes, lab quizzes, homework, slides, presentations, and other material with a term, title, and a course-relative `file` or HTTPS `url`. Include the instructor when known. For projects and lab reports, list requirements as file paths and samples as records with `author` and a file or URL. Record recommended books in `books`, source or correction notes in `archive_notes`, and course Telegram groups in `telegram_groups` using `https://t.me/` links.
- Store grade cutoffs per course and term. Record the denominator in `out_of` and each grade's minimum in `grades`. Credit the student-collected source and label estimates. Display **Out of X** once above the minimums. Record instructor and section history separately in `sections` when sourced.

## Archive exams

1. Inventory the source papers, answer keys, and figures before changing the catalog. Verify course, term, exam type, question count, and printed duration. Preserve source PDFs and solution PDFs. Document ambiguous answers, extraction limitations, and changes to supplied keys in an archive note. Ask the maintainer about unresolved answers when clarification is needed to grade them reliably.
2. Use the course's `old_exams/` directory. A dated exam can have `252_final_mcq.json`, `252_final_written.json`, `252_final_programming.json`, `252_final_source.pdf`, and `252_final_solution.pdf`. Recognized dated types are `midterm`, `final`, and numbered majors such as `major1` and `major2`. Keep undated source papers and mock tests labeled honestly. Use `practice_model1_mcq.json` and the matching PDF names on revisions that support **Practice models**. Check the filename patterns in the builder before using a newer format.
3. Write a UTF-8 array of MCQ objects with `question_text` (string), `options` (array of strings), and zero-based `correct_index` (integer). The optional `section` is a string such as `"7.8"`, and `hints` and `explanation` are arrays of strings. The filename and array order identify the questions. Use separate arrays of `question_text` and `solution` strings for written and programming. Encode true/false statements as MCQs. Use Markdown and LaTeX for text, fenced code for programs, and relative Markdown links to diagrams under `old_exams/assets/`.
4. Check questions against the paper in order, including negatives, code indentation, formulas, and answer choices. Write explanations that give the reason for the keyed answer, in the exam's language. Carry over verified textbook page references and preserve readable right-to-left Arabic. Use syllabus or textbook evidence for chapter mappings, since section numbers can change between terms. For timed exams, use verified `duration_minutes` from the source or maintainer. Leave unknown durations unset so the viewer opens untimed. Link a verified formula sheet through the course's `formula_sheet` PDF and preview fields when applicable.
5. Test both grading and review. A running exam shows one question at a time with a question map and flags, or all on one page; submitted exams show all. Keep Markdown, math, and figures working. Shuffle independent choices while preserving the meaning of choices such as “all of the above.” On submission or expiry, provide review links for wrong questions, mark the correct choice, and retain the student's radio selection. Keep question printing and model solutions available through the existing viewer.

## Preserve the site behavior

- The site is **Muaath KFUPM Archive**, with the one-line MKA monogram. No KFUPM seal or university logo, no footer, and do not call the site "unofficial". Say **Practice**, never "practise".
- Type is IBM Plex Sans, self-hosted in `assets/fonts/` (Latin and Arabic subsets). The interface accent is neutral slate and dark mode is neutral charcoal. Colour means department: every course prefix has its own hue in `assets/style.css`, applied with `class="dpt" data-dept="ICS"`. Add a hue when a new prefix appears.
- Header: **Courses**, **Instructors**, **Compare majors**, search, text size, theme and a menu. **Saved**, **Log in**, Mistakes, Departments, Majors and the Telegram contact live in the menu. Phones get a bottom bar: Courses, Search, Instructors, More.
- Home is compact: one search line with a **Filters** panel (major, department, only courses with…), removable filter chips, a closable "Continue where you left off" card that leaves nothing behind, pinned courses, then every course as a small tile without a description, ordered by course number. No "show more" button. Maintain canonical, social, and sitemap metadata in the build.
- A course page has one tab per kind of material, and a tab exists only when the course has it: **Overview** (always), **Old exams**, **Quizzes**, **Homeworks**, **Projects**, **Labs**, **Slides**, **Books**, **Sections**, and developer-only **Archive notes**. The open tab is in the address (`#exams`) and remembered per course. Keep published anchors (`#exam-…`, `#syllabus-…`, resource anchors) working.
- **Overview** holds the description, pre/co-requisites, linked and equivalent courses, what the course opens, majors taking it, syllabus history, your progress and who teaches it this term.
- **Old exams**: your question progress at the top, then **Exam by chapter**, **Practice your mistakes**, **Endless Practice** and **Custom exam**. From six old exams show a term-by-type table with clear borders and only the formats in each cell; with fewer, a list. Quizzes are never in this tab, and interactive quizzes are only in **Quizzes**.
- Show the latest lecture syllabus as the primary button, with lab or linked-course syllabi beside it, and keep bookmarks as icons.
- Keep **Compare Majors** as the plan entry point. Use published plan credits and distinct major/plan IDs, show hours for common and major-only courses, separate core and other courses, and compare both elective requirements and named common/distinct electives. Preserve placeholders such as `IAS xxx`, `ICS/SWE xxx`, `XE xxx`, and `XXX xxx` as slots with their source categories. Keep elective pools out of the required-course view for the selected major. Place training, internship, and senior project requirements under **Special Courses** and omit those courses from the main catalog. Keep each course's statistics route for plan usage and later section history.
- Never ask for a student's details unprompted: the login window opens only from **Log in**. **My courses** is developer-only. Instructor profiles list classes from the registrar data only, leave out thesis, dissertation and research supervision, and are not indexed by search engines.
- Keep local storage for filters, pins, open tabs, bookmarks, exam attempts, and missed questions. Keep **Exam by chapter**, **Custom exam**, and **Endless Practice** using existing data. Endless Practice filters by available source types, deduplicates questions, gives immediate feedback, and retries misses. Show distinct, correct, wrong, completion, current streak, and best streak. Completion is the share of distinct questions cleared in the selected pool. Auto-skip advances after a correct answer and pauses on misses. Reset clears the round while retaining filters, auto-skip preference, and saved misses.
- Keep `/completion/` for catalog, syllabus, and resource coverage. It and **Archive notes** are developer-only: ten quick clicks on **Reset filters** toggle the `kfupm_dev=1` cookie (`html[data-dev]`), and elements marked `data-dev-only` show only then. This is a client-side convenience, not access control, since the static files stay public. Preserve `/cses` as a hidden redirect to `https://cses.fi/`.

## Build and deliver

Run from the repository root. CI uses Python 3.12 and Node 22. The build itself uses the Python standard library.

```bash
python3 builder/build.py
python3 -m unittest discover -s tests -v
npm ci --ignore-scripts --no-audit --no-fund
npm test
git diff --check
```

Use `python3 -m http.server 8000 --directory dist` to preview over HTTP. Open the affected course, exam or comparison route at desktop and mobile sizes. Verify real download links, resource filenames, exam modes, or filters affected by the change. For a failing GitHub check, reproduce the workflow locally and correct the source error it reports.

Start from the maintainer's intended base, normally the current `origin/main`. Inspect the working tree and stage only task files. Preserve the user's changes. The maintainer applies updates directly to `main` and prefers one commit per delivered change. Prepare a local commit or patch unless the maintainer explicitly requests a remote write. Use a mail-format patch so PDFs and images travel with the commit:

```bash
git diff --cached --check
git commit -m "Describe the archive change"
git format-patch -1 --stdout --full-index --binary --no-signature > /path/to/kfupm_syllabi_update.patch
```

Apply the patch with `git am` in a disposable worktree at the intended base and check the resulting tree and commit count. Deliver the verified patch with its filename, test results, and any unresolved source details. When the maintainer is already on `main` with a clean working tree, give these commands using the delivered filename:

```bash
git pull --ff-only origin main &&
git am "$HOME/Downloads/kfupm_syllabi_update.patch" &&
git push origin main
```

For an apply conflict, inspect the current diff and patch before proceeding. Regenerate against the newer base or reconcile the intended changes and rerun the checks. GitHub Actions publishes `dist/` to the custom domain after the checks pass on `main`.
