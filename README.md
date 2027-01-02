# Muaath KFUPM Archive (MKA)

A student-made archive of KFUPM course syllabi, exams, books, and study materials. Compare the published degree plans for CS, SWE, COE, AICS, SDE, DSE, EE, ME, ISE, Bioengineering, Chemical Engineering, and Aerospace Engineering.

Course materials live under [`archive/courses/`](archive/courses/), with a lowercase department folder and a course number folder. The builder, configuration, and layouts live at the repository root. GitHub Actions builds `dist/` and deploys it to [syllabi.muaath.dev](https://syllabi.muaath.dev).

```sh
python3 builder/build.py
python3 -m http.server 8000 --directory dist
```

Open `http://localhost:8000/` after starting the local server. Python 3.12 is used in CI. The schedule planner at `/planner/` is built from `data/offerings/` for the term before, the current term (`data/site.json`) and the next one.

The site builder needs `pip install -r requirements.txt` (pikepdf) to mark published PDFs with hidden metadata; without it the site still builds, unmarked.

See the [content and migration guide](CONTENT_GUIDE.md) for file paths, course fields, exams, cutoffs, and deployment.

Planned features are listed in the [roadmap](ROADMAP.md).

For coding agents and LLMs, use the [repository skill](SKILL.md).
