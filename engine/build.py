#!/usr/bin/env python3
import os
import re
import shutil
import subprocess
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
ENGINE_DIR = ROOT / "engine"

def slugify(text: str) -> str:
    return re.sub(r"[^a-zA-Z0-9]+", "-", text.lower()).strip("-") or "living-book"

def get_filter_path() -> Path:
    if os.name == "nt":
        bat = ENGINE_DIR / "widget_filter.bat"
        if not bat.exists():
            bat.write_text("@python \"%~dp0widget_filter.py\" %*\n", encoding="utf-8")
        return bat
    return ENGINE_DIR / "widget_filter.py"

def run_cmd(cmd: list[str], cwd: Path = ROOT) -> None:
    print(f"-> {' '.join(cmd)}")
    subprocess.run(cmd, cwd=cwd, check=True)

def generate_contributors_markdown(temp_dir: Path, meta: dict) -> Path | None:
    try:
        res = subprocess.run(
            ["git", "shortlog", "-sn", "--no-merges", "HEAD", "--", "manuscript/", "assets/"],
            cwd=ROOT, capture_output=True, text=True, check=True,
        )
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None

    ignored = {"github-actions[bot]", "dependabot[bot]"}
    primary = meta.get("author", "").strip().lower()
    contributors = []
    for line in res.stdout.strip().splitlines():
        parts = line.strip().split("\t", 1)
        if len(parts) == 2:
            count, name = int(parts[0].strip()), parts[1].strip()
            if name.lower() not in ignored and name.lower() != primary:
                contributors.append((name, count))

    lines = [
        "# Acknowledgments & Contributors\n",
        "This living book is maintained as an open, version-controlled repository. "
        "We gratefully acknowledge the contributors whose chapters, edits, and diagrams helped shape this edition:\n",
    ]
    if contributors:
        for name, count in contributors:
            label = "commit" if count == 1 else "commits"
            lines.append(f"- **{name}** ({count} {label})")
    else:
        lines.append("- *Open for community contributions via GitHub Pull Requests.*")

    out_md = temp_dir / "99-contributors.md"
    out_md.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out_md

def main() -> None:
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir(parents=True)
    temp_dir = DIST / ".build_tmp"
    temp_dir.mkdir(parents=True, exist_ok=True)

    meta = yaml.safe_load((ROOT / "book.yaml").read_text(encoding="utf-8"))
    chapters = list(meta["chapters"])
    slug = slugify(meta["title"])
    version = meta.get("version", "0.1.0")
    w_filter = get_filter_path()
    bib_file = ROOT / "knowledge" / "references.bib"

    contrib_md = generate_contributors_markdown(temp_dir, meta)
    all_chapters = [*chapters, str(contrib_md.relative_to(ROOT))] if contrib_md else chapters

    pdf_out = DIST / f"{slug}-v{version}.pdf"
    pdf_cmd = [
        "pandoc", *all_chapters,
        f"--metadata-file={ROOT / 'book.yaml'}",
        "--pdf-engine=typst",
        f"--template={ENGINE_DIR / 'templates' / 'print.typ'}",
        f"--filter={w_filter}",
        "--toc", "--toc-depth=2",
        "-o", str(pdf_out),
    ]
    if bib_file.exists():
        pdf_cmd.extend([f"--bibliography={bib_file}", "--citeproc"])
    run_cmd(pdf_cmd)

    epub_out = DIST / f"{slug}-v{version}.epub"
    epub_cmd = [
        "pandoc", *all_chapters,
        f"--metadata-file={ROOT / 'book.yaml'}",
        f"--css={ENGINE_DIR / 'templates' / 'epub.css'}",
        f"--filter={w_filter}",
        "--toc", "--toc-depth=2", "--split-level=1",
        "-o", str(epub_out),
    ]
    if bib_file.exists():
        epub_cmd.extend([f"--bibliography={bib_file}", "--citeproc"])
    run_cmd(epub_cmd)

    web_dir = ROOT / "web"
    web_dist = DIST / "web"
    content_dir = web_dir / "src" / "content" / "chapters"
    if content_dir.exists():
        shutil.rmtree(content_dir)
    content_dir.mkdir(parents=True, exist_ok=True)

    synced = []
    for chap in all_chapters:
        src = ROOT / chap
        shutil.copy2(src, content_dir / src.name)
        synced.append(f"manuscript/{src.name}")

    web_meta = dict(meta)
    web_meta["chapters"] = synced
    web_meta["downloads"] = {"pdf": f"/downloads/{pdf_out.name}", "epub": f"/downloads/{epub_out.name}"}
    (web_dir / "src" / "content" / "book.yaml").write_text(yaml.safe_dump(web_meta, sort_keys=False), encoding="utf-8")

    if (web_dir / "package.json").exists() and (web_dir / "node_modules").exists():
        run_cmd(["npm", "run", "build"], cwd=web_dir)
        shutil.copytree(web_dir / "dist", web_dist, dirs_exist_ok=True)
    else:
        web_dist.mkdir(parents=True, exist_ok=True)
        run_cmd(["pandoc", *all_chapters, f"--metadata-file={ROOT / 'book.yaml'}", "--standalone", "--toc", "--self-contained", "-o", str(web_dist / "index.html")])

    dl_dir = web_dist / "downloads"
    dl_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(pdf_out, dl_dir / pdf_out.name)
    shutil.copy2(epub_out, dl_dir / epub_out.name)

    shutil.rmtree(temp_dir, ignore_errors=True)
    print(f"All editions built in {DIST.resolve()}")

if __name__ == "__main__":
    main()
