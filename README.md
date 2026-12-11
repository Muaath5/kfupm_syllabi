# KFUPM Course Archive

An unofficial student archive of KFUPM course syllabi, exams, books, and study materials. The first catalog covers the named courses in the CS, SWE, and COE summer-training plans.

The project source and content live in [`archive/`](archive/). GitHub Actions builds `archive/dist/` and deploys it to [syllabi.muaath.dev](https://syllabi.muaath.dev).

```sh
python3 archive/builder/build.py
python3 -m http.server 8000 --directory archive/dist
```

Open `http://localhost:8000/` after starting the local server. Python 3.12 is used in CI. The site builder uses the standard library.

See the [content and migration guide](archive/CONTENT_GUIDE.md) for file paths, course fields, exams, cutoffs, and deployment.
