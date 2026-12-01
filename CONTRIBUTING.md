# Contributing to This Living Book

Every commit to `main` validates and compiles our **Web Edition**, **Print PDF**, and **EPUB3**.

## How to Contribute
1. **Browser-Only:** Click the **Pencil icon (`Edit this file`)** on any `.md` file inside `manuscript/` (or press `.` to open the web editor), edit in Markdown, and choose **Create a new branch for this commit and start a pull request**.
2. **Local Developer:** Fork the repo, create a branch (`git checkout -b feat/chapter-update`), run `python engine/validate.py`, and open a Pull Request.

## Standards Enforced by CI (`engine/validate.py`)
- Pure Markdown only in `manuscript/*.md` (no raw HTML/JSX).
- Follow terminology rules in `knowledge/style-rules.json`.
- Store images in `assets/images/` and link with relative paths.
- Define citations in `knowledge/references.bib` and cite as `[@key]`.
- Use `widget:compound-calculator` fences for interactive models and `python test` for verified code blocks.
