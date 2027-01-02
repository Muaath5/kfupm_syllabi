# Degree-plan sources

Checked 10 December 2026. Degree years only; preparatory year excluded. Each plan is versioned and retains its source link and page number.

| Major | Included option | Source | Pages | Credits |
| --- | --- | --- | --- | --- |
| Computer Science | Summer training | [CS student guide, revision 9 November 2026](https://ics.kfupm.edu.sa/docs/default-source/default-document-library/cs-student-guide2020-2026-nov-9.pdf) | 7 | 129 |
| Software Engineering | Summer training | [SWE student guide, revision 9 November 2026](https://ics.kfupm.edu.sa/docs/default-source/default-document-library/swe-student-guide-november-9-2026.pdf) | 7 | 129 |
| Computer Engineering | Summer training | [Official linked plan](https://coe.kfupm.edu.sa/docs/default-source/default-document-library/degree-plan-summer-training-option-latest.pdf) | 1 | 128 |

The COE PDF is linked from the [department's program-plan page](https://coe.kfupm.edu.sa/academics/undergraduate-programs/b.s.-in-computer-engineering/program-plan-(new)). Its revision date is not stated; the metadata describes it as the published plan checked on the date above.

The CS guide's explicit semester table was used rather than conflicting older flow-chart details: ICS253 appears in the table. CS/SWE use STAT201 in this revision; COE uses STAT319. STAT201 is the replacement code for STAT319, so every plan here lists STAT201 even where the published plan still prints STAT319. COE399 is zero credit hours in the linked plan; the total is preserved.

Course names/credits added for the degree plans come from the named plan tables. The existing catalog's descriptions and bulletin links were preserved. New plan-only course records leave descriptions empty pending a bulletin transcription; the site links to the official source instead of inventing descriptions.

Existing original exam PDFs come from the user-supplied files and are unchanged. Each resource's SHA-256 and byte count are in `archive.json`. Multiple upload names for the same PDF are aliases on one original entry. Existing live syllabi and exam filenames were reconciled against the public repository on 10 December 2026.

The rebuilt course reference links point to the department entries in the KFUPM undergraduate bulletin. Prerequisites were reviewed against those entries. A course’s requirement note preserves explicit alternatives and concurrent enrollment markers where a simple array would misrepresent them. The ICS381 term 261 and COE202 lab syllabi provide the indicated corequisite references. Book entries link to their syllabus sources.

Exam durations cite original exam PDFs in the course metadata. The ICS108 252 final chapter tags are documented in `courses/ics108/old_exams/ICS108_252_CHAPTER_NOTES.md`. Student grade cutoff records are ready to add when survey data is supplied.

The catalog descriptions were completed using the department entries in the KFUPM undergraduate bulletin. The nine additional term-261 syllabi from `main` at `17cc237c` were retained as uploaded. Syllabus references supplied the new book entries and the recitation flags for CHEM101, MATH101, PHYS101, and PHYS102. The physics syllabi also document their math corequisites.

## Programs added in December 2026

The imported plans use KFUPM Bulletin semester tables checked 12 December 2026. The preparatory year is excluded. Individual semester subtotals were checked against the published degree total.

| Program | Degree credits | Published plan |
| --- | ---: | --- |
| Artificial Intelligence and Cybersecurity | 127 | [KFUPM Bulletin](https://bulletin.kfupm.edu.sa/main/program?program_id=1160) |
| Bioengineering | 129 | [KFUPM Bulletin](https://bulletin.kfupm.edu.sa/main/program?program_id=95) |
| Chemical Engineering | 129 | [KFUPM Bulletin](https://bulletin.kfupm.edu.sa/main/program?program_id=96) |
| Data Science and Engineering | 129 | [KFUPM Bulletin](https://bulletin.kfupm.edu.sa/main/program?program_id=1157) |
| Industrial and Systems Engineering | 129 | [KFUPM Bulletin](https://bulletin.kfupm.edu.sa/main/program?program_id=110) |
| Electrical Engineering | 129 | [KFUPM Bulletin](https://bulletin.kfupm.edu.sa/main/program?program_id=105) |
| Mechanical Engineering | 129 | [KFUPM Bulletin](https://bulletin.kfupm.edu.sa/main/program?program_id=116) |
| Semiconductor Design and Engineering | 129 | [KFUPM Bulletin](https://bulletin.kfupm.edu.sa/main/program?program_id=1159) |

Named choices are sourced in each plan’s `elective_pools`. The EE department’s new summer-training plan provides major, lab, science, and additional general options. CS and SWE use their November 2026 student guides. COE, DSE, and Bioengineering use their department elective lists. CHE has a published range-based policy. The AICS, SDE, and ME bulletin schedules specify elective slots without naming a complete set of options.

Course codes are preserved as published, including AISC codes for Artificial Intelligence and Cybersecurity. DATA211 and ISE291 retain their separate bulletin codes. BUS300 replaces CGS392, and STAT201 replaces STAT319: plans list the new codes even where the published plan prints the old one.

Aerospace Engineering uses the KFUPM Bulletin’s [Summer Training plan](https://bulletin.kfupm.edu.sa/program?program_id=86) and [Internship plan](https://bulletin.kfupm.edu.sa/program?program_id=87). The semester tables total 129 and 128 credit hours respectively. The schedules identify elective requirements by category. Individual electives are compared only where a published source names the course codes.

ICS480 uses the title, credits, and prerequisites in the [ICS undergraduate course listing](https://bulletin.kfupm.edu.sa/course-details?level=Undergraduate&subject_code=ICS). The 24 courses with current archived files were audited for descriptions.

ISE (summer training option) was added 19 December 2026 from the bulletin's degree plan tab. The ISE electives are slots only, because the bulletin does not name a complete set; the internship option (program 109) is not yet imported. Prerequisite alternatives that the `prerequisites` array cannot express are in each course's `requirements_note`.

## Mathematics, Physics, Chemistry, Civil Engineering, and Electrical Engineering and Physics

Added 28 December 2026 from the KFUPM Bulletin 2026–2027 semester tables, with department pages used for elective lists. Semester credits add up to each published total.

| Program | Degree credits | Published plan |
| --- | ---: | --- |
| Mathematics | 126 | [KFUPM Bulletin](https://bulletin.kfupm.edu.sa/program?program_id=115) |
| Physics | 125 | [KFUPM Bulletin](https://bulletin.kfupm.edu.sa/program?program_id=118) |
| Chemistry | 123 | [KFUPM Bulletin](https://bulletin.kfupm.edu.sa/program?program_id=97) |
| Civil Engineering (summer training) | 129 | [KFUPM Bulletin](https://bulletin.kfupm.edu.sa/program?program_id=98) |
| Electrical Engineering and Physics | 129 | [KFUPM Bulletin](https://bulletin.kfupm.edu.sa/program?program_id=120) |

- **Mathematics:** the Bulletin's semester table lists MATH202 in Year 2, but its core requirement table and the [department's degree plan](https://math.kfupm.edu.sa/bsinmathematics/degree-plan) list MATH371. The plan uses MATH371. The MATH451 or STAT301 choice is one slot.
- **Civil Engineering:** the semester table matches the department's [February 2026 plan](https://ce.kfupm.edu.sa/academic-programs/undergraduate-program), which also supplies the technical elective list. Its footnote allows RES200 in place of the IAS elective. The internship option (program 89) is not imported.
- **Electrical Engineering and Physics:** elective lists come from the [EE department's current page](https://ee.kfupm.edu.sa/academics/Undergraduate_Programs/bs-in-electrical-engineering-and-physics-(new)).
- **Physics and Chemistry:** the Bulletin names no list for the PHYS, CHEM, or XE elective slots, apart from the Chemistry Math/STAT options.
- The bulletin course listing gives PHYS399 2 credit hours; the Physics plan counts it as 1, and the course record follows the plan. The listing for ARE420 carries another course's description, so its description here comes from the title only.

## Petroleum Engineering and Mining Science and Engineering

Added 2 January 2027 from the KFUPM Bulletin 2026–2027 degree plan tabs. Both total 129 credit hours and the semester credits add up.

| Program | Published plan |
| --- | --- |
| Petroleum Engineering (no concentration) | [KFUPM Bulletin](https://bulletin.kfupm.edu.sa/main/program?program_id=117) |
| Mining Science and Engineering | [KFUPM Bulletin](https://bulletin.kfupm.edu.sa/main/program?program_id=1132) |

- The PETE elective list comes from the [college's program page](https://cpg.kfupm.edu.sa/program/b-s-in-petroleum-engineering/). The concentration option on that page is not imported.
- No source names the eligible MINE, geology or geophysics electives, so those are slots only.
- The Mining year-by-year tabs do not add up to 129; the plan follows the combined semester table.
- The bulletin pages for the new courses do not list prerequisites reliably, so only MINE201 and MSE436 have one.

## Course offerings

`data/offerings/` holds the sections listed by [KFUPM's Banner class search](https://banner9-registration.kfupm.edu.sa/StudentRegistrationSsb/ssb/term/termSelection?mode=search), one file per term, plus `courses.json` (section counts per course and term) and `index.json` (fetch date and totals). It is internal data and is not published. Refresh it with `python3 tools/archive_offerings.py`. A course missing from recent terms is a candidate for review, not proof that it was retired.
