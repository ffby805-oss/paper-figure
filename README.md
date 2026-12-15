# Paper Figure

[简体中文](README.zh-CN.md) · [Figure gallery](examples/gallery/) · [Skill instructions](skills/paper-figure/SKILL.md)

Design editable figures for research papers with Codex. Plan the story, check the claims against the manuscript, and keep the text, nodes, icons and arrows editable in draw.io.

**One study, three questions.** Both of the toy classifiers below score 80%. What does that average hide?

![Both classifiers score 80 percent, but A misses twice as many birds at night.](examples/gallery/motivation.png)

## Try the examples

The [example script](examples/build_examples.py) uses ten synthetic records. The numbers are computed from the same records across all three views. No model calls, API keys, or private research data are needed to reproduce them.

| Question | Figure | Files |
| --- | --- | --- |
| Why break down the average? | Motivation | [draw.io](examples/gallery/motivation.drawio) · [PDF](examples/gallery/motivation.pdf) · [PNG](examples/gallery/motivation.png) |
| Which inputs go to scoring? | Method | [draw.io](examples/gallery/method.drawio) · [PDF](examples/gallery/method.pdf) · [PNG](examples/gallery/method.png) |
| Where do the classifiers disagree? | Worked example | [draw.io](examples/gallery/case.drawio) · [PDF](examples/gallery/case.pdf) · [PNG](examples/gallery/case.png) |

![Evaluation workflow showing the separate path for reference labels and lighting metadata.](examples/gallery/method.png)

<details>
<summary>Inspect the disagreement on night frame N04</summary>

![Model A predicts empty and model B predicts bird present.](examples/gallery/case.png)

[LaTeX captions and figure environments](examples/captions.tex)

</details>

### Run locally without Codex

Use Python 3.10+ in a fresh virtual environment. Run these commands from the repository root.

```sh
python -m pip install -r requirements.txt
python examples/build_examples.py
python skills/paper-figure/scripts/check_drawio.py build/gallery/method.drawio
```

The script writes to `build/gallery/`. To keep manual changes safe, it refuses to overwrite outputs. Use a fresh directory on the next run, for example `python examples/build_examples.py --out build/revision-2`.

## Install as a Codex skill

Download the repository or clone it. Copy just [skills/paper-figure](skills/paper-figure/) to your personal skills directory. Only the optional renderer needs PyMuPDF. The checker uses the Python standard library.

**macOS and Linux** · from the repository root

```sh
mkdir -p "$HOME/.agents/skills"
if [ ! -e "$HOME/.agents/skills/paper-figure" ] && [ ! -L "$HOME/.agents/skills/paper-figure" ]; then
  cp -R skills/paper-figure "$HOME/.agents/skills/"
else
  echo "Existing installation left untouched."
fi
```

**Windows PowerShell** · from the repository root

```powershell
$skills = Join-Path $HOME '.agents\skills'
New-Item -ItemType Directory -Path $skills -Force | Out-Null
if (Get-ChildItem -LiteralPath $skills -Force | Where-Object Name -eq 'paper-figure') {
    throw 'Existing installation left untouched.'
}
Copy-Item -LiteralPath '.\skills\paper-figure' -Destination $skills -Recurse
```

Start a new Codex session. Use the Python environment with the renderer installed when asking for files.

> $paper-figure Read the introduction. Propose a one-column motivation figure and explain what the reader should notice first. Do not draw yet.

> $paper-figure Draw the approved method diagram at 165 mm. Keep reference labels out of the inference path. Deliver draw.io, PDF, PNG and a caption.

> $paper-figure Review my edited diagram against the manuscript. Flag unsupported arrows and text that will be too small in print. Leave the files unchanged.

## What is included

- [Story guide](skills/paper-figure/references/story.md) for distinguishing motivation, method and case figures.
- [32 SVG icons](skills/paper-figure/references/icons.png) in a [draw.io custom library](skills/paper-figure/assets/paper-icons.xml). Open the XML via **File → Open Library from → Device**.
- [Production guide](skills/paper-figure/references/production.md) with a Python example and print-size checks.
- [Figure builder](skills/paper-figure/scripts/figure.py) and [structural checker](skills/paper-figure/scripts/check_drawio.py).

## Boundaries

Codex interprets the manuscript and proposes layouts. The Python helper draws explicitly positioned objects. Each icon moves as one SVG, and connectors are free edges. After moving a node, check its endpoints. Export manual edits from draw.io so they are reflected in the final files.

The sample uses built-in Latin PDF fonts. For Chinese or other scripts, supply matching local font files with glyph coverage and suitable embedding permissions. Editors can use different font metrics. The checker catches broken references and invalid embedded SVG data. Always inspect the layout at print size and verify scientific claims independently.

## Tests and contributions

Run `python -W error -m unittest discover -s tests -v`. For rendering changes, include a small reproducible example and a before/after preview at the intended column width. Use synthetic or public material in issues. Do not post confidential manuscripts or credentials.

## License

Project code, instructions and original examples are provided under [AGPL-3.0-only](LICENSE). The renderer depends on [PyMuPDF](https://pymupdf.readthedocs.io/en/latest/about.html), which offers AGPL and commercial licensing. Seven icons incorporate elements from IconPark under Apache 2.0. See [attribution](skills/paper-figure/assets/ICON-SOURCES.md) and the [included license](skills/paper-figure/assets/LICENSE-IconPark.txt).
