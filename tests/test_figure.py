"""End-to-end and structural tests. These checks do not require a model or network."""
import base64
import re
import sys
import tempfile
import unittest
import zlib
from pathlib import Path
from urllib.parse import quote
from xml.etree import ElementTree as ET

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "paper-figure"
sys.path.insert(0, str(SKILL / "scripts"))
sys.path.insert(0, str(ROOT / "examples"))
import build_examples as examples  # noqa: E402
from check_drawio import check, main as preflight, model  # noqa: E402
from figure import Figure, ICONS  # noqa: E402


class FigureTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.work = Path(folder.name)

    def test_three_views_share_the_same_evidence(self):
        self.assertEqual(len({r[0] for r in examples.ROWS}), 10)
        self.assertEqual([examples.score(i) for i in (2, 3)], [(8, 10), (8, 10)])
        self.assertEqual([examples.score(i, "N") for i in (2, 3)], [(3, 5), (4, 5)])
        self.assertIn(("N04", 1, 0, 1), examples.ROWS)

    def test_editable_exports_and_print_width(self):
        for build, mm in [(examples.motivation, 84), (examples.method, 162), (examples.case, 84)]:
            with self.subTest(name=build.__name__):
                xml, pdf, png = build().export(self.work / build.__name__, dpi=120)
                preflight(xml)
                cells = ET.parse(xml).findall(".//mxCell")
                labels = [c.get("value") for c in cells if c.get("value")]
                self.assertGreater(len(labels), 3)
                self.assertTrue(png.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"))
                with pymupdf.open(pdf) as doc:
                    self.assertEqual(len(doc), 1)
                    self.assertAlmostEqual(doc[0].rect.width * 25.4 / 72, mm, places=2)
                    self.assertFalse(doc[0].get_images())
                    self.assertTrue(doc[0].get_drawings())
                    text = "".join(doc[0].get_text().split())
                    for value in labels:
                        self.assertIn("".join(value.split()), text)
                if build == examples.method:
                    self.assertEqual(sum(c.get("edge") == "1" for c in cells), 6)
                    self.assertEqual(sum(c.get("style", "").startswith("group;") for c in cells), 2)

    def test_all_icons_stay_vector(self):
        self.assertEqual(len(ICONS), 32)
        f = Figure(800, 400, width_mm=160)
        for i, key in enumerate(ICONS):
            f.icon(key, 50 + (i % 8) * 100, 50 + (i // 8) * 100, 64)
        xml, pdf, _ = f.export(self.work / "icons", dpi=96)
        preflight(xml)
        self.assertEqual(xml.read_text("utf-8").count("image=data:image/svg+xml,"), 32)
        with pymupdf.open(pdf) as doc:
            self.assertFalse(doc[0].get_images())
            self.assertGreater(len(doc[0].get_drawings()), 32)

    def test_refuses_conflicting_output_and_preserves_edits(self):
        pdf = self.work / "kept.pdf"
        pdf.write_bytes(b"manual change")
        f = examples.case()
        with self.assertRaises(FileExistsError):
            f.export(self.work / "kept")
        self.assertEqual(pdf.read_bytes(), b"manual change")
        self.assertFalse((self.work / "kept.drawio").exists())
        f.doc.close()

    def test_bad_inputs_fail_early(self):
        f = Figure(440, 130, width_mm=84)
        self.addCleanup(f.doc.close)
        with self.assertRaises(ValueError):
            f.text(200, 40, "Too long", max_width=2)
        with self.assertRaises(ValueError):
            f.text(200, 60, "画像")
        with self.assertRaises(ValueError):
            f.arrow(15, 20, 15, 20)
        bad = self.work / "linked.svg"
        bad.write_text('<svg xmlns="http://www.w3.org/2000/svg"><image href="file.png"/></svg>')
        with self.assertRaises(ValueError):
            f.icon(bad, 40, 40, 30)

    def test_compressed_diagram_and_broken_reference(self):
        source = (ROOT / "examples/gallery/method.drawio").read_bytes()
        graph = ET.fromstring(source).find(".//mxGraphModel")
        data = quote(ET.tostring(graph, encoding="unicode"), safe="").encode()
        compressed = zlib.compress(data)[2:-4]
        packed = ET.Element("diagram")
        packed.text = base64.b64encode(compressed).decode("ascii")
        restored = model(packed)
        check(restored)
        restored.find(".//mxCell[@edge='1']").set("target", "lost")
        with self.assertRaisesRegex(ValueError, "missing target"):
            check(restored)

    def test_reject_duplicate_or_cyclic_ids(self):
        for inner, expected in [
            ('<mxCell id="1"/><mxCell id="1"/>', "duplicate"),
            ('<mxCell id="1" parent="2"/><mxCell id="2" parent="1"/>', "cycle"),
        ]:
            graph = ET.fromstring(f"<mxGraphModel><root>{inner}</root></mxGraphModel>")
            with self.assertRaisesRegex(ValueError, expected):
                check(graph)

    def test_documentation_links(self):
        documents = [*ROOT.glob("*.md"), *SKILL.rglob("*.md")]
        for doc in documents:
            for uri in re.findall(r"\]\(([^)]+)\)", doc.read_text(encoding="utf-8")):
                if "://" not in uri and not uri.startswith("#"):
                    target = (doc.parent / uri.split("#")[0]).resolve()
                    self.assertTrue(target.is_relative_to(ROOT) and target.exists(), (doc, uri))


if __name__ == "__main__":
    unittest.main()
