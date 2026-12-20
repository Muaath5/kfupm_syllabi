# Term data

One optional file per term, named by the three-digit term code (for example `261.json`).
No term files are committed yet. When one exists it is validated at build time and shown on the
My courses page as an exam countdown. Students can also enter their own date, which stays in their browser.

```json
{
  "term": 261,
  "source_url": "https://example.edu/official-schedule",
  "finals": [
    {"course_id": "ics108", "date": "YYYY-MM-DD", "time": "HH:MM", "note": "optional"}
  ]
}
```

- `course_id` must be a course in `data/courses.json`; each course may appear once.
- `date` is required (ISO format). `time` and `note` are optional. `source_url` is optional but recommended.
- Do not add dates that have not been published officially.
