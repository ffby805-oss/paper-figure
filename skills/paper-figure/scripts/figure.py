"""Build new, editable diagrams from one geometry. Coordinates are absolute with a top-left origin."""
from pathlib import Path
from contextlib import contextmanager
from xml.etree import ElementTree as ET
from itertools import count
import base64
import json
import math
import re
import warnings

import pymupdf as fitz

LIB = Path(__file__).resolve().parents[1] / "assets" / "paper-icons.xml"
ICONS = {row["title"]: row["data"] for row in json.loads(ET.parse(LIB).getroot().text)}
INK = "#172F48"


def rgb(value):
    if value in (None, "none"):
        return None
    if not re.fullmatch(r"#[A-Fa-f0-9]{6}", value):
        raise ValueError("Use #RRGGBB colors")
    return tuple(v / 255 for v in bytes.fromhex(value[1:]))


def svg_data(name):
    if name in ICONS:
        return base64.b64decode(ICONS[name].split(",", 1)[1], validate=True)
    data = Path(name).read_bytes()
    if re.search(br'<!DOCTYPE|<!ENTITY|url\s*\(|@import', data, re.I):
        raise ValueError("Use a self-contained SVG with solid fills")
    root = ET.fromstring(data)
    if root.tag.split("}")[-1] != "svg":
        raise ValueError("Expected SVG")
    for el in root.iter():
        if (el.tag.split("}")[-1] not in {"svg", "path", "rect", "circle", "g", "desc", "title",
                                         "line", "polygon", "polyline", "ellipse", "metadata"}
                or any(k.split("}")[-1].lower().startswith(("href", "on")) for k in el.attrib)):
            raise ValueError("Use path-only icons without active content or external resources")
    return data


class Figure:
    """Use Helvetica by default, or supply installed font files and a family name."""

    def __init__(self, width, height, *, width_mm, family="Helvetica", regular=None, bold=None, title="Figure"):
        if min(width, height, width_mm) <= 0:
            raise ValueError("Page dimensions must be positive")
        self.s = width_mm * 72 / (25.4 * width)
        self.doc = fitz.open()
        self.page = self.doc.new_page(width=width*self.s, height=height*self.s)
        self.doc.set_metadata({"title": title})
        if not family or ";" in family:
            raise ValueError("Use a single font family")
        self.family = family
        if regular is None:
            if bold or family != "Helvetica":
                raise ValueError("Supply a regular font file when using a custom family")
            self.names = ["helv", "hebo"]
            self.fonts = [fitz.Font(name) for name in self.names]
        else:
            self.names = ["PF0", "PF1"] if bold else ["PF0"]
            self.fonts = []
            for name, font_file in zip(self.names, (regular, bold)):
                self.fonts.append(fitz.Font(fontfile=str(font_file)))
                self.page.insert_font(fontname=name, fontfile=str(font_file))
        self.has_bold = len(self.fonts) == 2
        self.xml = ET.Element("mxfile", host="app.diagrams.net", compressed="false", type="device")
        diagram = ET.SubElement(self.xml, "diagram", id="figure", name=title)
        model = ET.SubElement(diagram, "mxGraphModel", pageWidth=str(width), pageHeight=str(height),
                              page="1", pageScale="1", grid="0", guides="1", background="#FFFFFF")
        self.root = ET.SubElement(model, "root")
        ET.SubElement(self.root, "mxCell", id="0")
        ET.SubElement(self.root, "mxCell", id="1", parent="0")
        self.id_gen = count(2)
        self.parent = ("1", 0, 0, width, height)
        self.text_boxes = []
        self.minimum_pt = float("inf")

    def _point(self, x, y):
        return fitz.Point(x*self.s, y*self.s)

    def _cell(self, x, y, w, h, style, value=""):
        par, ox, oy, pw, ph = self.parent
        if w <= 0 or h <= 0:
            raise ValueError("Object dimensions must be positive")
        if x < ox-.5 or y < oy-.5 or x+w > ox+pw+.5 or y+h > oy+ph+.5:
            warnings.warn(f"Outside parent {par}: {value or style[:20]} at {x:g}, {y:g}")
        key = str(next(self.id_gen))
        obj = ET.SubElement(self.root, "mxCell", id=key, parent=par, vertex="1", style=style, value=value)
        ET.SubElement(obj, "mxGeometry", x=str(x-ox), y=str(y-oy), width=str(w), height=str(h),
                      attrib={"as": "geometry"})
        return key

    @contextmanager
    def group(self, x, y, w, h):
        old = self.parent
        key = self._cell(x, y, w, h, "group;html=0;")
        self.parent = (key, x, y, w, h)
        try:
            yield
        finally:
            self.parent = old

    def box(self, x, y, w, h, fill, stroke="none", sw=2, r=10):
        if r < 0 or r > min(w, h)/2:
            raise ValueError("Corner radius outside the box")
        self._cell(x,y,w,h,f"rounded={int(r>0)};absoluteArcSize=1;arcSize={2*r};fillColor={fill};"
                   f"strokeColor={stroke};strokeWidth={sw};html=0;")
        rect = fitz.Rect(self._point(x,y), self._point(x+w,y+h))
        self.page.draw_rect(rect, color=rgb(stroke), fill=rgb(fill), width=sw*self.s,
                            radius=r/min(w,h) if r else None)

    def text(self, x, y, s, size=26, *, bold=False, color=INK, align="center", max_width=None):
        """One line, anchored by x and vertical center y. Use one call per line."""
        if not s.strip() or any(ord(c) < 32 for c in s) or size <= 0:
            raise ValueError("Supply one nonempty line and a positive size")
        if bold and not self.has_bold:
            raise ValueError("Specify a bold font file or use regular weight")
        idx = int(bool(bold))
        f = self.fonts[idx]
        missing = {ch for ch in s if not f.has_glyph(ord(ch))
                   or (self.names[0] == "helv" and ord(ch) > 255)}
        if missing:
            raise ValueError(f"Missing glyphs in {self.family}: {missing}")
        tw = f.text_length(s, fontsize=size)
        if max_width is not None and tw > max_width+.1:
            raise ValueError(f"Line needs {tw:.1f} units, available {max_width}: {s}")
        factor = {"center": .5, "left": 0, "right": 1}[align]
        left = x-tw*factor
        bounds = fitz.Rect(left, y-size*.47, left+tw, y+size*.5)
        for other, label in self.text_boxes:
            overlap = other & bounds
            if overlap.width > .5 and overlap.height > .5:
                warnings.warn(f"Potential text overlap: {label} / {s}")
        self.text_boxes.append((bounds,s))
        self._cell(x-(tw+6)*factor, y-size*.58, tw+6, size*1.16,
                   f"text;html=0;whiteSpace=nowrap;align={align};verticalAlign=middle;spacing=0;"
                   f"fillColor=none;strokeColor=none;fontFamily={self.family};fontSize={size};"
                   f"fontStyle={idx};fontColor={color};",s)
        self.page.insert_text(self._point(left,y+size*.33),s,fontsize=size*self.s,
                              fontname=self.names[idx],color=rgb(color))
        self.minimum_pt = min(self.minimum_pt, size*self.s)

    def icon(self, name, x, y, size):
        """Center a bundled icon or a local, static SVG in a square."""
        data = svg_data(name)
        with fitz.open(stream=data,filetype="svg") as source:
            pdf = source.convert_to_pdf()
        with fitz.open(stream=pdf,filetype="pdf") as converted:
            if converted[0].get_images():
                raise ValueError("The SVG renderer rasterized this icon")
            r = size/2
            frame = fitz.Rect(self._point(x-r,y-r), self._point(x+r,y+r))
            self.page.show_pdf_page(frame,converted,0,keep_proportion=True)
        data64 = base64.b64encode(data).decode("ascii")
        self._cell(x-r, y-r, size, size, "shape=image;aspect=fixed;imageAspect=1;"
                   f"image=data:image/svg+xml,{data64};")

    def arrow(self, x1, y1, x2, y2, *, via=None, color=INK, sw=3, dashed=False, head=True):
        """A free connector, optionally with one quadratic control point."""
        par, ox, oy, _, _ = self.parent
        cx, cy = via or (x1,y1)
        n = math.hypot(x2-cx, y2-cy)
        if n < .01 or sw <= 0:
            raise ValueError("Invalid arrow endpoint or width")
        tip = min(4.5*sw,.55*n) if head else 0
        dx,dy = tip*(x2-cx)/n,tip*(y2-cy)/n
        style = (f"edgeStyle=none;curved={int(bool(via))};strokeColor={color};strokeWidth={sw};"
                 f"dashed={int(dashed)};dashPattern=3 2;startArrow=none;endSize=4;"
                 f"endArrow={'block' if head else 'none'};endFill=1;")
        obj = ET.SubElement(self.root,"mxCell",id=str(next(self.id_gen)),parent=par,edge="1",style=style)
        geo = ET.SubElement(obj,"mxGeometry",relative="1",attrib={"as":"geometry"})
        for key, x, y in [("sourcePoint",x1,y1),("targetPoint",x2,y2)]:
            ET.SubElement(geo,"mxPoint",x=str(x-ox),y=str(y-oy),attrib={"as":key})
        attr = dict(color=rgb(color),width=sw*self.s,
                    dashes=f"[{3*sw*self.s} {2*sw*self.s}] 0" if dashed else None)
        a,b=self._point(x1,y1),self._point(x2-.75*dx,y2-.75*dy)
        if via:
            pts=ET.SubElement(geo,"Array",attrib={"as":"points"})
            ET.SubElement(pts,"mxPoint",x=str(cx-ox),y=str(cy-oy))
            self.page.draw_curve(a,self._point(cx,cy),b,**attr)
        else:
            self.page.draw_line(a,b,**attr)
        if head:
            poly=[self._point(x2,y2), self._point(x2-dx+dy*.5,y2-dy-dx*.5),
                  self._point(x2-dx-dy*.5,y2-dy+dx*.5)]
            self.page.draw_polyline(poly,fill=rgb(color),color=None,closePath=True)

    def export(self, stem, dpi=450):
        """Write three fresh siblings. Existing files are never overwritten."""
        out=[Path(str(stem)+s) for s in (".drawio",".pdf",".png")]
        for target in out:
            if target.exists() or target.is_symlink():
                raise FileExistsError(target)
        if not 72 <= dpi <= 1200:
            raise ValueError("Specify a DPI between 72 and 1200")
        if self.names[0] != "helv":
            self.doc.subset_fonts()
        # Fresh, unencrypted PDFs otherwise receive a different trailer ID at every run.
        pdf = self.doc.tobytes(garbage=4, deflate=True, no_new_id=True)
        with fitz.open(stream=pdf,filetype="pdf") as check:
            if check[0].get_images():
                raise ValueError("Unexpected raster images in the PDF")
            stream=check[0].get_pixmap(dpi=dpi,alpha=False).tobytes("png")
            actual="".join(check[0].get_text().split())
            for _,s in self.text_boxes:
                if "".join(s.split()) not in actual:
                    warnings.warn(f"Check PDF text and fonts: {s}")
        xml=ET.tostring(self.xml,encoding="utf-8",xml_declaration=True)
        out[0].parent.mkdir(exist_ok=True,parents=True)
        # Remove only siblings created by this attempt if another writer wins the race.
        created = []
        try:
            for path, data in zip(out, (xml, pdf, stream)):
                with path.open("xb") as dest:
                    created.append(path)
                    dest.write(data)
        except OSError:
            for path in created:
                path.unlink(missing_ok=True)
            raise
        if self.text_boxes:
            print(f"Minimum text size at requested width: {self.minimum_pt:.1f} pt")
        self.doc.close()
        return out
