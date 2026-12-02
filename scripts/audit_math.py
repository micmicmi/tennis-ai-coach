"""Audit MathJax wiring and formula-card integrity in the process report."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]
REPORT_DIR = PROJECT_ROOT / "reports" / "process"
HTML_PATH = REPORT_DIR / "index.html"
DATA_PATH = REPORT_DIR / "report_data.json"
FORBIDDEN_MATH_GLYPHS = set("×≤≥→≈∈·Δᵀ⁻²")


def formulas_in(node: Any) -> list[str]:
    values: list[str] = []
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "formula" and isinstance(value, str):
                values.append(value)
            elif key == "formulas" and isinstance(value, list):
                values.extend(item for item in value if isinstance(item, str))
            else:
                values.extend(formulas_in(value))
    elif isinstance(node, list):
        for value in node:
            values.extend(formulas_in(value))
    return values


def main() -> int:
    errors: list[str] = []
    html_text = HTML_PATH.read_text(encoding="utf-8")
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    formulas = formulas_in(data)

    if 'id="MathJax-script"' not in html_text or 'src="vendor/mathjax/tex-chtml.js"' not in html_text:
        errors.append("MathJax loader is missing.")
    if not (REPORT_DIR / "vendor" / "mathjax" / "tex-chtml.js").exists():
        errors.append("The local MathJax bundle is missing.")
    if "window.MathJax" not in html_text:
        errors.append("MathJax configuration is missing.")

    card_count = len(re.findall(r'class="formula-card"', html_text))
    expressions = re.findall(
        r'<div class="formula-expression">\\\[(.*?)\\\]</div>', html_text, re.DOTALL
    )
    if card_count == 0:
        errors.append("No formula-card components were rendered.")
    if card_count != len(expressions):
        errors.append(
            f"Rendered {card_count} formula cards but found {len(expressions)} display expressions."
        )
    if card_count != len(formulas):
        errors.append(
            f"Data contains {len(formulas)} formulas but HTML renders {card_count} cards."
        )
    if html_text.count(r"\[") != html_text.count(r"\]"):
        errors.append("Unbalanced MathJax display delimiters.")
    if re.search(r"(?<!\\)\$[^$]+\$", html_text):
        errors.append("Raw dollar-delimited math found; use formula-card display delimiters.")
    if 'class="formula"' in html_text or re.search(r"method-formulas[^<]*<code", html_text):
        errors.append("Legacy plain-text formula markup is still present.")

    for index, expression in enumerate(formulas, 1):
        glyphs = sorted({glyph for glyph in FORBIDDEN_MATH_GLYPHS if glyph in expression})
        if glyphs:
            errors.append(f"Formula {index} contains non-LaTeX glyphs: {''.join(glyphs)}")
        if expression.startswith(("$", r"\(", r"\[")):
            errors.append(f"Formula {index} includes its own MathJax delimiters.")

    if errors:
        print("Math audit failed:")
        for error in errors:
            print(f"- {error}")
        return 1
    print(f"Math audit passed: {card_count} formula cards and MathJax are valid.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
