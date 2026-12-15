"""Rebuild three editable diagrams using the same ten synthetic observations."""
import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "skills" / "paper-figure" / "scripts"))
from figure import Figure, INK  # noqa: E402

# Each tuple contains frame ID, ground truth, prediction A and prediction B.
# 1 = bird present, 0 = empty. D and N mean day and night.
ROWS = [
    ("D01", 1, 1, 1), ("D02", 1, 1, 0), ("D03", 0, 0, 0),
    ("D04", 0, 0, 0), ("D05", 1, 1, 1),
    ("N01", 0, 0, 0), ("N02", 1, 0, 0), ("N03", 1, 1, 1),
    ("N04", 1, 0, 1), ("N05", 0, 0, 0),
]
NAVY, TEAL, AMBER = "#1C4872", "#115D54", "#8B4217"
SOFT, MINT, PEACH = "#ECF4FD", "#E3F5EE", "#FFEDD6"
WHITE, GRAY = "#FFFFFF", "#455D73"


def score(column, subset=""):
    rows = [r for r in ROWS if r[0].startswith(subset)]
    return sum(r[1] == r[column] for r in rows), len(rows)


def motivation():
    f = Figure(800, 418, width_mm=84, title="Why separate day and night?")
    f.box(3, 3, 794, 412, "#F7FAFE", "#375A7F", sw=3, r=21)
    f.text(400, 46, "Same accuracy, different night errors", 36, bold=True)
    f.text(400, 88, "Correct predictions on ten synthetic wildlife frames", 26, color=GRAY)
    f.box(394, 121, 193, 201, PEACH, r=14)
    for x, icon, title in [(277, "sun", "Day"), (490, "moon", "Night")]:
        f.icon(HERE / (icon + ".svg"), x-42, 151, 38)
        f.text(x+25, 151, title, 27, bold=True)
    f.text(686, 151, "Overall", 27, bold=True)
    for i, name in enumerate(("Model A", "Model B")):
        col, y = i+2, 211+i*79
        f.text(96, y, name, 30, color=NAVY, bold=True)
        for x, tag in ((277, "D"), (490, "N")):
            correct, total = score(col, tag)
            f.text(x, y-10, f"{correct} / {total}", 29, bold=True,
                   color=AMBER if tag == "N" else INK)
            for j in range(total):
                f.box(x-76+j*31, y+14, 27, 10, "#287D79" if j < correct else "#BFCEDE", r=4)
        n, t = score(col)
        f.text(686, y, f"{n/t:.0%}", 38, bold=True, color=TEAL)
    f.box(21, 344, 758, 54, NAVY, r=12)
    misses = [sum(r[0].startswith("N") and r[1] == 1 and r[col] == 0 for r in ROWS)
              for col in (2, 3)]
    f.text(400, 371, f"At night, A misses {misses[0]} birds and B misses {misses[1]}.",
           28, bold=True, color=WHITE, max_width=727)
    return f


def method():
    f = Figure(1120, 410, width_mm=162, title="Evaluation protocol")
    f.text(560, 39, "Comparing two classifiers on the same frames", 36, bold=True)
    f.box(12, 83, 224, 274, SOFT, NAVY, sw=2.6, r=18)
    f.icon(HERE / "bird.svg", 124, 171, 130)
    f.text(124, 272, f"{len(ROWS)} frames", 30, bold=True)
    f.text(124, 313, "Day and night", 24, color=GRAY)
    for y, title in [(74, "Model A"), (189, "Model B")]:
        with f.group(318, y, 225, 85):
            f.box(320, y+2, 221, 81, SOFT, NAVY, sw=2.5, r=14)
            f.icon("model", 365, y+42, 54)
            f.text(463, y+42, title, 26, bold=True)
        start = 143 if y == 74 else 204
        f.arrow(239, start, 315, y+42, via=(272, y+42), color=NAVY)
        end = 146 if y == 74 else 206
        f.arrow(545, y+42, 627, end, via=(577, end), color=NAVY)
    f.box(633, 110, 202, 130, MINT, TEAL, sw=2.6, r=15)
    f.icon("check", 734, 151, 58)
    f.text(734, 205, "Score by frame", 24, bold=True, color=TEAL)
    f.arrow(839, 175, 885, 175, color=TEAL)
    f.box(890, 84, 216, 180, MINT, TEAL, sw=2.6, r=15)
    f.icon("metrics", 998, 135, 69)
    f.text(998, 198, "Accuracy by", 26, bold=True, color=TEAL)
    f.text(998, 231, "lighting", 26, bold=True, color=TEAL)
    f.box(314, 312, 533, 63, PEACH, "#B16B29", sw=2.5, r=12)
    f.icon("label", 352, 343, 44)
    f.text(604, 343, "Reference labels and lighting", 26, bold=True, color=AMBER)
    f.arrow(734, 308, 734, 244, color=AMBER, dashed=True)
    return f


def case():
    row = next(r for r in ROWS if r[0] == "N04")
    label = ("Empty", "Bird present")
    f = Figure(800, 368, width_mm=84, title="One disagreement")
    f.box(3, 3, 794, 362, "#F7FAFE", NAVY, sw=3, r=21)
    f.text(400, 47, f"Night frame {row[0]}   /   One disagreement", 33, bold=True)
    f.icon(HERE / "bird.svg", 152, 210, 231)
    f.text(320, 115, "Reference", 27, color=GRAY, align="left")
    f.text(745, 115, label[row[1]], 29, bold=True, align="right")
    for index, title in enumerate(("Model A", "Model B")):
        prediction, y = row[index+2], 193+85*index
        correct = prediction == row[1]
        f.box(300, y-33, 465, 66, MINT if correct else PEACH, r=12)
        f.text(320, y, title, 27, bold=True, align="left")
        f.text(745, y, label[prediction], 28, bold=True,
               color=TEAL if correct else AMBER, align="right")
    return f


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("build/gallery"))
    args = parser.parse_args()
    for draw in (motivation, method, case):
        print(draw.__name__)
        draw().export(args.out / draw.__name__, dpi=320)


if __name__ == "__main__":
    main()
