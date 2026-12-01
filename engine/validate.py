#!/usr/bin/env python3
import json
import re
import subprocess
import sys
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parent.parent
WIDGET_SCHEMAS = {
    "compound-calculator": {"required": ["principal", "rate", "years"], "numeric": ["principal", "rate", "years"]},
}

def load_bibtex_keys(bib_path: Path) -> set[str]:
    if not bib_path.exists():
        return set()
    return set(re.findall(r"@\w+\s*\{\s*([^,\s]+)\s*,", bib_path.read_text(encoding="utf-8")))

def validate_widget_block(chapter_rel: str, widget_name: str, raw_yaml: str) -> list[str]:
    errors = []
    try:
        data = yaml.safe_load(raw_yaml) or {}
    except yaml.YAMLError as exc:
        return [f"[{chapter_rel}] Invalid YAML inside widget:{widget_name}: {exc}"]
    if not isinstance(data, dict):
        return [f"[{chapter_rel}] widget:{widget_name} must contain key: value pairs."]
    schema = WIDGET_SCHEMAS.get(widget_name)
    if not schema:
        return [f"[{chapter_rel}] Unknown widget '{widget_name}'."]
    for req in schema.get("required", []):
        if req not in data:
            errors.append(f"[{chapter_rel}] widget:{widget_name} missing required key '{req}'.")
    for num in schema.get("numeric", []):
        if num in data:
            try:
                float(data[num])
            except (TypeError, ValueError):
                errors.append(f"[{chapter_rel}] widget:{widget_name} key '{num}' must be numeric.")
    return errors

def validate_chapter(chapter_rel: str, bib_keys: set[str], has_bib: bool, style_rules: dict) -> list[str]:
    errors = []
    chapter_path = ROOT / chapter_rel
    if not chapter_path.exists():
        return [f"Missing chapter file: {chapter_rel}"]
    content = chapter_path.read_text(encoding="utf-8")

    for match in re.finditer(r"!\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)", content):
        img = match.group(1)
        if not img.startswith(("http://", "https://", "data:")):
            if not any(p.exists() for p in ((chapter_path.parent / img).resolve(), (ROOT / "assets" / img).resolve(), (ROOT / img).resolve())):
                errors.append(f"[{chapter_rel}] Broken relative image link: '{img}'")

    for group in re.findall(r"\[([^\]]*@[a-zA-Z0-9_.:-]+[^\]]*)\]", content):
        for key in re.findall(r"@([a-zA-Z0-9_.:-]+)", group):
            if not has_bib or key not in bib_keys:
                errors.append(f"[{chapter_rel}] Undefined BibTeX citation key: '@{key}'")

    for w_match in re.finditer(r"```widget:([a-zA-Z0-9_-]+)\n([\s\S]*?)```", content):
        errors.extend(validate_widget_block(chapter_rel, w_match.group(1), w_match.group(2)))

    for banned, preferred in style_rules.get("term_replacements", {}).items():
        if re.search(rf"\b{re.escape(banned)}\b", content):
            errors.append(f"[{chapter_rel}] Replace '{banned}' with '{preferred}'")

    for idx, code in enumerate(re.findall(r"```python\s+test\n([\s\S]*?)```", content), start=1):
        proc = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True, timeout=15)
        if proc.returncode != 0:
            last = proc.stderr.strip().splitlines()[-1] if proc.stderr.strip() else "Non-zero exit"
            errors.append(f"[{chapter_rel}] Python test block #{idx} failed: {last}")
    return errors

def main() -> None:
    meta = yaml.safe_load((ROOT / "book.yaml").read_text(encoding="utf-8")) or {}
    chapters = meta.get("chapters", [])
    bib_path = ROOT / "knowledge" / "references.bib"
    rules_path = ROOT / "knowledge" / "style-rules.json"
    style_rules = json.loads(rules_path.read_text(encoding="utf-8")) if rules_path.exists() else {}
    all_errors = []
    for chap in chapters:
        all_errors.extend(validate_chapter(chap, load_bibtex_keys(bib_path), bib_path.exists(), style_rules))
    if all_errors:
        print(f"VALIDATION FAILED ({len(all_errors)} error(s)):", file=sys.stderr)
        for err in all_errors:
            print(f"  - {err}", file=sys.stderr)
        sys.exit(1)
    print(f"Validation passed across {len(chapters)} chapter(s).")

if __name__ == "__main__":
    main()
