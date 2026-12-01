#!/usr/bin/env python3
import json
import sys

def plain_cell(text: str) -> dict:
    words = text.split(" ")
    inlines = []
    for i, word in enumerate(words):
        if i > 0:
            inlines.append({"t": "Space"})
        inlines.append({"t": "Str", "c": word})
    return {"t": "Cell", "c": [["", [], []], {"t": "AlignDefault"}, 1, 1, [{"t": "Plain", "c": inlines}]]}

def make_pandoc_table(caption_text: str, headers: list[str], rows: list[list[str]]) -> dict:
    col_specs = [[{"t": "AlignDefault"}, {"t": "ColWidthDefault"}] for _ in headers]
    header_row = {"t": "Row", "c": [["", [], []], [plain_cell(h) for h in headers]]}
    body_rows = [{"t": "Row", "c": [["", [], []], [plain_cell(c) for c in row]]} for row in rows]
    caption = [None, [{"t": "Plain", "c": [{"t": "Str", "c": caption_text}]}]]
    return {
        "t": "Table",
        "c": [
            ["", [], []], caption, col_specs,
            {"t": "TableHead", "c": [["", [], []], [header_row]]},
            [{"t": "TableBody", "c": [["", [], []], 0, [], body_rows]}],
            {"t": "TableFoot", "c": [["", [], []], []]},
        ],
    }

def render_widget_fallback(widget_name: str, raw_body: str) -> dict:
    params = {}
    for line in raw_body.strip().splitlines():
        if ":" in line and not line.strip().startswith("#"):
            k, v = line.split(":", 1)
            params[k.strip()] = v.strip()
    if widget_name == "compound-calculator":
        p = float(params.get("principal", 10000))
        r = float(params.get("rate", 0.07))
        y = int(float(params.get("years", 20)))
        proj = p * ((1 + r) ** y)
        return make_pandoc_table(
            "Interactive Model Summary: Compound Growth (See Web Edition)",
            ["Model Parameter", "Default Value"],
            [["Initial Principal", f"${p:,.2f}"], ["Annual Growth Rate", f"{r*100:.1f}%"], ["Time Horizon", f"{y} years"], ["Projected Final Value", f"${proj:,.2f}"]],
        )
    rows = [[k, v] for k, v in params.items()] or [["Widget", widget_name]]
    return make_pandoc_table(f"Interactive Component: {widget_name}", ["Parameter", "Value"], rows)

def walk_blocks(blocks: list[dict]) -> list[dict]:
    out = []
    for block in blocks:
        if block.get("t") == "CodeBlock":
            attr, code_text = block["c"]
            classes = attr[1] if len(attr) > 1 else []
            w_classes = [c for c in classes if c.startswith("widget:")]
            if w_classes:
                out.append(render_widget_fallback(w_classes[0].split(":", 1)[1], code_text))
                continue
        out.append(block)
    return out

def main() -> None:
    doc = json.load(sys.stdin)
    if "blocks" in doc:
        doc["blocks"] = walk_blocks(doc["blocks"])
    json.dump(doc, sys.stdout)

if __name__ == "__main__":
    main()
