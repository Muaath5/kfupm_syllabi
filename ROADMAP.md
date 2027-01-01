# Roadmap

Goal: be the first and main resource for KFUPM students. Everything here is **planned, not built**.
Ask the maintainer for details before starting any item.

## Next to do

In the order raised; nothing here is built yet. The size item is urgent.

- [ ] Urgent: the built site is about 986 MiB and GitHub Pages allows 1 GB. Compress the PDFs or move them to other storage before adding large files.
- [ ] COE292 needs more cleaning.
- [ ] Turn the six EE236 exam PDFs (terms 242 to 261) into interactive practice. The 242 one is headed EE 234.
- [ ] Schedule planner.
- [ ] Move the site to `kfupm.muaath.dev` before publicising it, because saved progress is tied to the address (see Domain below).
- [ ] Get the syllabi for CHEM363 and COE406. COE406 is not in the course list yet.
- [ ] Explain why some exam questions are pictures rather than text (asked for after the scheduler).

## Reminders

- [ ] ICS104: upload the lab tests.
- [ ] ICS104: the term 261 midterm Part 2 question pages are missing.
- [ ] SWE216: the term 242 quizzes, which the maintainer may upload.
- [ ] EE201: the term 201 old final is explained in a YouTube video shared in the "الدرايف الشامل" group.

## Accounts and premium

- Most things stay free and work without logging in.
- Premium is cheap, ideally a one-time payment of about 49 SAR. Features that cost money per use, such as an AI tutor, do not fit that price and are ruled out.
- Premium features decided so far:
  - write a review comment on a course;
  - a course-registration "radar bot" (coming soon).
- This needs a server, a database and real accounts. Today "Log in" is only a profile kept in one browser, and a static site cannot enforce premium access.

## Grades

A **Grades** tab on each course so students can check grade boundaries. A course is graded one of two ways:

- **Standard:** cutoffs written in the syllabus.
- **Curve (average based):** boundaries depend on student-reported results, which the maintainer enters by hand.

The course `cutoffs` field already holds per-term tables; it has no field yet for which of the two systems a course uses.

## Schedules

1. Final exam schedule.
2. Planned weekly schedule by term, and for the current term.
3. Google Calendar integration, after the term's syllabi have been turned into structured data (dates of quizzes, majors, homework).

## Domain

Move to `kfupm.muaath.dev` later. Saved progress, pins and bookmarks live in browser storage, which belongs to one address,
so the old address needs a one-time transfer (export and import already exist on the Profile page) before it redirects.
