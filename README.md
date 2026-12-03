# KFUPM CS Syllabi

A small, mobile-friendly syllabus catalog for **syllabi.muaath.dev**. Built using the [MuStatic architecture](https://muaath.dev/blog/mustatic): JSON metadata and PDFs are processed by Python into a fully static website. GitHub Actions builds and deploys it to GitHub Pages.

No Python packages, npm dependencies, database, or runtime server are required. Python 3.11 or newer is enough to build. Download links are rendered into the HTML; JavaScript adds search, filters, theme selection, and term dropdowns.

## Start here: add your T261 files

Put your collected PDFs inside `syllabi/261/` using these names:

| Course | Course syllabus filename | Optional lab filename |
| --- | --- | --- |
| ICS104 | `ics_104.pdf` | `ics_104_lab.pdf` |
| ICS108 | `ics_108.pdf` | `ics_108_lab.pdf` |
| ICS202 | `ics_202.pdf` | `ics_202_lab.pdf` |
| ICS253 | `ics_253.pdf` | `ics_253_lab.pdf` |
| ICS321 | `ics_321.pdf` | `ics_321_lab.pdf` |
| ICS343 | `ics_343.pdf` | `ics_343_lab.pdf` |
| ICS344 | `ics_344.pdf` | `ics_344_lab.pdf` |
| ICS381 | `ics_381.pdf` | `ics_381_lab.pdf` |
| ICS410 | `ics_410.pdf` | `ics_410_lab.pdf` |
| ICS433 | `ics_433.pdf` | `ics_433_lab.pdf` |

Only add lab files when you have them. Any supported course with no PDFs shows **[Coming Soon]** and a disabled download button. The project intentionally ships without sample syllabi.

You can upload the files using GitHub's **Add file → Upload files** inside `syllabi/261/`. No JSON change is needed for a new version of an existing course.

## Publish on GitHub Pages

1. Create a repository named **kfupm_syllabi** with a **main** branch. Upload this project's contents at the repository root, including `.github/workflows/pages-deploy.yml`. If extracting the ZIP, upload the contents of its `kfupm_syllabi` folder rather than the enclosing folder itself. Some file pickers hide dotfolders; check that the workflow appears on GitHub.
2. Open **Settings → Pages → Build and deployment** and set **Source** to **GitHub Actions**.
3. Push a change, or run **Build and deploy syllabi** manually from the Actions tab. Pull requests run validation and build without deploying.
4. In **Settings → Pages → Custom domain**, enter **syllabi.muaath.dev** and save it.
5. At your DNS provider, add a **CNAME** record named `syllabi` pointing to **YOUR-GITHUB-USERNAME.github.io**, replacing the placeholder with the account or organization that owns the repository. Do not include `https://`, `/kfupm_syllabi`, or a trailing path.
6. When GitHub finishes provisioning the certificate, enable **Enforce HTTPS** in Pages settings.

The GitHub username is not baked into the site. All local assets and downloads use relative paths, so they also work at `https://YOUR-GITHUB-USERNAME.github.io/kfupm_syllabi/`. The canonical URL defaults to your intended custom domain; edit `site.url` in `courses.json` if that changes. A custom Actions deployment still requires configuring the custom domain in GitHub settings; adding a `CNAME` file alone does not configure it.

Official instructions: [custom workflows](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages) and [custom domains](https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/managing-a-custom-domain-for-your-github-pages-site).

## Build and preview locally

Run these from the project directory:

```sh
python3 -m unittest discover -s tests -v
python3 builder/build.py
python3 -m http.server 8000 --directory root
```

Open `http://localhost:8000`. Re-run the builder and refresh after changing data, files, templates, or assets. Stop the preview with Ctrl+C. Never edit `root/` directly; it is regenerated and ignored by Git.

## Update the collection

**New term:** create `syllabi/262/`, add PDFs with the same filename convention, and push. Old files stay in their original folders. Update `site.current_term` in `courses.json` when the academic term changes; this only changes the current-term note and does not limit discovery.

**Correct a file:** replace the PDF at the same course, type, and term path, then push. Git preserves earlier revisions. There is one course PDF and one optional lab PDF per course per term.

**Add a course or department:** add an entry to the `courses` array in `courses.json`, then add PDFs. For example:

```json
{
  "department": "SWE",
  "number": "316",
  "title": "Your preferred course title"
}
```

Use uppercase letters for departments and a three-digit string for numbers. PDF filenames use the lowercase department: `swe_316.pdf` and `swe_316_lab.pdf`. A department filter appears automatically when there is more than one department. Course titles are plain editable text; if omitted, the code is used instead.

**Edit site text:** `courses.json` contains the site name, description, canonical URL, current term, and Telegram URL. `templates/index.html` holds the remaining interface copy. Colors, layout, and typography live in `assets/style.css`.

## Terms, lab files, and dropdowns

- `251` = first semester of 2025; `252` = second semester; `253` = summer; `261` = first semester of 2026.
- Terms are ordered by year and semester, never by file modification time. They must contain three digits and end in `1`, `2`, or `3`.
- A course's bracketed term, e.g. **[T261]**, is the latest available document across its course and lab syllabi.
- The default **Latest available** view selects the newest course syllabus and newest lab syllabus independently. For example, the course can show T261 while the lab shows T252. Every download displays its own term.
- When documents exist in multiple terms, a dropdown lets visitors choose a specific term. That selection shows only files from that exact term. Missing document types are disabled rather than silently substituted from another term.
- If only a lab exists, it remains downloadable and the course syllabus button is disabled. If a course has never had a lab PDF, no lab button is shown.
- Without JavaScript, current downloads remain available and older versions are exposed in an expandable **All available terms** section.
- Download links request a descriptive filename such as `ICS344_T261_lab.pdf`. A mobile browser may open its PDF viewer according to browser preferences.

## Validation and output

The build rejects duplicate course codes, unregistered courses, invalid folder or file names, symbolic links in the syllabus collection, and files without a PDF header. This is a basic file-type check, not full PDF validation. Missing course and lab syllabi are allowed. Keep unrelated files outside `syllabi/`; `.gitkeep` is allowed as an empty-folder placeholder.

The workflow publishes only `root/`, containing generated HTML, assets, available PDFs, and JSON. It does not publish source templates, tests, or builder code. These sources remain visible in a public GitHub repository.

- `courses.json`: editable source metadata, also copied to the published site.
- `data/catalog.json`: generated public catalog including terms, paths, types, and sizes.

## Default title sources

The ten initial course titles were checked against the official KFUPM Bulletin on December 3, 2026. They are stored locally and are never fetched during builds, so you can edit them freely.

| Course | Default title | Official source |
| --- | --- | --- |
| ICS104 | Introduction to Programming in Python and C | [Bulletin](https://bulletin.kfupm.edu.sa/course-detail?course_code=ICS104) |
| ICS108 | Object-Oriented Programming | [Bulletin](https://bulletin.kfupm.edu.sa/course-detail?course_code=ICS108) |
| ICS202 | Data Structures and Algorithms | [Bulletin](https://bulletin.kfupm.edu.sa/course-detail?course_code=ICS202) |
| ICS253 | Discrete Structures | [Bulletin](https://bulletin.kfupm.edu.sa/course-detail?course_code=ICS253) |
| ICS321 | Database Systems | [Bulletin](https://bulletin.kfupm.edu.sa/course-detail?course_code=ICS321) |
| ICS343 | Fundamentals of Computer Networks | [Bulletin](https://bulletin.kfupm.edu.sa/course-detail?course_code=ICS343) |
| ICS344 | Information Security | [Bulletin](https://bulletin.kfupm.edu.sa/course-detail?course_code=ICS344) |
| ICS381 | Principles of Artificial Intelligence | [Bulletin](https://bulletin.kfupm.edu.sa/course-detail?course_code=ICS381) |
| ICS410 | Programming Languages | [Bulletin](https://bulletin.kfupm.edu.sa/course-detail?course_code=ICS410) |
| ICS433 | Operating Systems | [Bulletin](https://bulletin.kfupm.edu.sa/course-detail?course_code=ICS433) |
