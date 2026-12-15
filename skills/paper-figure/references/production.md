# Building and checking a figure

## Start from the current source

For an existing diagram, keep the user's latest nodes, layers, anchors and unaffected styles. Inspect a PDF or SVG for an embedded diagram before rebuilding from a screenshot. A bitmap on a canvas is still a bitmap. If an editable reconstruction is necessary, identify what was reconstructed.

## Layout and visual vocabulary

Use the paper template's actual column width when available. If unavailable, 80 mm for one column or 165 mm for two are design estimates. Approximate printed point size as design font size × width in mm × 72 / (25.4 × canvas width). A 26-unit label on a 780-unit canvas at 80 mm prints near 7.6 pt. When too small, shorten text, split the figure or use a wider layout.

Match the paper's typography. For a light panel style, try a pale fill with a dark stroke. Blue (#EAF2FF, #365F94) can mark inputs, amber (#FFF5DF, #B2691E) an unresolved choice, and green (#E0F4EB, #20715D) an outcome. Add non-color cues. Use curved arrows to route around objects and match the legend to the diagram.

See the [icon sheet](icons.png) for names. Open [paper-icons.xml](../assets/paper-icons.xml) as a custom library in diagrams.net. Each SVG is individually movable. Its internal paths require an SVG editor. Preserve [third-party notices](../assets/ICON-SOURCES.md) with redistributed assets.

## Generating a new figure

The optional [figure.py](../scripts/figure.py) helper uses Python 3.10+ and [PyMuPDF](../requirements.txt). Run from the skill folder or add its scripts directory to the temporary generator's import path. Keep project-specific code and documents outside the installed skill.

```python
from pathlib import Path
import sys

sys.path.insert(0, str(Path("scripts").resolve()))
from figure import Figure

f = Figure(760, 180, width_mm=80, title="Review workflow")
for x, name, symbol in [(8, "Source data", "database"), (452, "Human review", "review")]:
    with f.group(x, 8, 300, 164):
        f.box(x + 2, 10, 296, 160, "#EAF2FF", "#365F94", sw=3, r=14)
        f.icon(symbol, x + 150, 66, 75)
        f.text(x + 150, 133, name, 28, bold=True, max_width=265)
f.arrow(314, 90, 446, 90)
f.export("build/review-v1")
```

- Use absolute coordinates from the page's top left even inside groups. Boxes and groups take an origin and dimensions. Icons and text default to a center point. Pass one text line per call. Use max_width to catch overflow.
- Defaults use PDF base fonts for simple Latin text. For Chinese or other scripts, pass family, regular and optionally bold as a draw.io family name and matching local font file paths. Ensure glyph coverage and embedding permissions. Only request bold text if its file was supplied. Inspect special glyphs and extract text from the PDF to verify the result.
- Icons accept a library ID or a trusted, simple, standalone SVG path. Convert gradients, links, text and filters to supported path geometry first. Built-in checks do not establish file safety.
- An arrow may take via=(x, y) for a quadratic control point, dashed=True or head=False. The connectors are free edges. Bind endpoints in the editor if they should track moved nodes.
- export(stem, dpi=450) creates .drawio, .pdf and .png siblings and refuses to overwrite them. It does not read prior manual edits. Export again from the editor after hand-editing the XML. PDF and diagrams.net text metrics can differ.

## Preflight and delivery

Run `python scripts/check_drawio.py path/to/diagram.drawio` from the skill folder. It checks plain and compressed diagram XML, IDs, parent cycles, connector references and embedded SVG data. Warnings identify issues for review. It cannot judge scientific accuracy, layout collisions or browser rendering.

Inspect the final raster at print scale. Check arrows, labels, contrast, clipping and ambiguous alternatives. Compare exports against the same source version and confirm the PDF's dimensions and font handling. Never claim an unperformed browser or LaTeX test.

Use a single-column figure and column width, or a spanning figure and text width as appropriate. Captions should answer one question, account for omissions and make symbol meanings explicit. When the author asks for LaTeX, verify the filenames and paths from the manuscript's working directory.
