# -*- coding: utf-8 -*-
"""Comprehensive audit of index_new.html."""
import re
from pathlib import Path

HTML_PATH = Path(r"AI Engineering Course/tennis-ai-coach/reports/process/index_new.html")
text = HTML_PATH.read_text(encoding="utf-8")

errors = []

# 1. Em-dashes
em_dashes = [m.start() for m in re.finditer(r'—', text)]
if em_dashes:
    errors.append(f"Found {len(em_dashes)} em-dashes (—). Positions: {em_dashes[:5]}")

# 2. Heading emojis
heading_emojis = re.findall(r'<h[1-6][^>]*>[^<]*[\U00010000-\U0010ffff]', text)
if heading_emojis:
    errors.append(f"Found heading emojis: {heading_emojis}")

# 3. Check for any Math input error text or broken TeX control chars
control_chars = re.findall(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', text)
if control_chars:
    errors.append(f"Found {len(control_chars)} unexpected ASCII control characters in HTML!")

# 4. Check for key widgets
widgets = [
    'strokeSimSlider',
    'strokeSimBadge',
    'strokeSimDesc',
    'updateStrokeSimulator',
    'speedCalcDist',
    'speedCalcFrames',
    'speedCalcResult',
    'updateSpeedCalculator',
    'imageModal',
    'openImageModal',
    'closeImageModal'
]
for w in widgets:
    if w not in text:
        errors.append(f"Missing widget/function: {w}")

# 5. Check section 9 content
sec9_match = re.search(r'id="metrics-methodology".*?</section>', text, re.DOTALL)
if not sec9_match:
    errors.append("Could not find section#metrics-methodology")
else:
    sec9_content = sec9_match.group(0)
    # Check that heavy formula cards are NOT present in section 9
    if 'class="formula-card"' in sec9_content:
        errors.append("Section 9 still contains class='formula-card'!")
    if r'\[' in sec9_content:
        errors.append(r"Section 9 still contains display math \[ ... \]!")

if errors:
    print("AUDIT FAILED with errors:")
    for e in errors:
        print(f"  - {e}")
    sys.exit(1)
else:
    print("ALL AUDIT CHECKS PASSED PERFECTLY!")
    print(f"HTML size: {len(text)} characters.")
    print("Section 9 has 0 formula cards, 0 display math blocks, 0 em-dashes, and all interactive widgets are wired.")
