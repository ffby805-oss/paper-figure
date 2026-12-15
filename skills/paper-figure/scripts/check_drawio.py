"""Offline structural checks for editable diagrams.net XML. Python 3.9+, no third-party dependencies."""
import base64
import re
import sys
import zlib
from pathlib import Path
from urllib.parse import unquote_to_bytes
from xml.etree import ElementTree as ET


def model(page):
    if page.tag == "mxGraphModel":
        return page
    graph = page.find("mxGraphModel")
    if graph is not None:
        return graph
    text = (page.text or "").strip()
    if text.startswith("<"):
        return ET.fromstring(text)
    payload = base64.b64decode("".join(text.split()), validate=True)
    dec = zlib.decompressobj(-15)
    data = dec.decompress(payload, 32 * 1024 * 1024 + 1)
    if len(data) > 32 * 1024 * 1024 or not dec.eof:
        raise ValueError("Truncated or unusually large diagram; inspect manually")
    return ET.fromstring(unquote_to_bytes(data.decode()))


def check(graph):
    root = graph.find("root")
    if graph.tag != "mxGraphModel" or root is None:
        raise ValueError("Missing mxGraphModel/root")
    cells, errors, notes = {}, [], []
    text_count = edge_count = image_count = svg_count = 0
    for node in root:
        cell = node if node.tag == "mxCell" else node.find("mxCell")
        if cell is None:
            continue
        key = node.get("id") or cell.get("id")
        if not key or key in cells:
            errors.append(f"missing or duplicate ID: {key}")
            continue
        cells[key] = cell
        value = node.get("label") or cell.get("value", "")
        text_count += int(bool(value.strip()))
        edge_count += int(cell.get("edge") == "1")
        style = cell.get("style", "")
        if "image=" in style:
            image_count += 1
            source = style.split("image=", 1)[1]
            if source.startswith("data:image/svg+xml"):
                svg_count += 1
                try:
                    encoding, raw = source.split(",",1)
                    raw = raw.split(";", 1)[0]
                    data = unquote_to_bytes(raw) if raw.startswith(("%", "<")) else base64.b64decode(raw,validate=True)
                    if ET.fromstring(data).tag.split("}")[-1] != "svg":
                        raise ValueError("not SVG")
                    if re.search(br"(?:href\s*=\s*['\"](?:https?:|file:)|<script\b)", data, re.I):
                        notes.append(f"{key}: check linked or active SVG content")
                except (ValueError, ET.ParseError) as exc:
                    errors.append(f"{key}: unreadable SVG ({exc})")
            elif source.startswith("data:image/"):
                notes.append(f"{key}: raster or non-SVG image")
            else:
                notes.append(f"{key}: linked image; confirm portability")
        if cell.get("vertex") == "1" and cell.find("mxGeometry") is None:
            notes.append(f"{key}: missing vertex geometry")
    for key, cell in cells.items():
        for prop in ("parent","source","target"):
            ref = cell.get(prop)
            if ref and ref not in cells:
                errors.append(f"{key}: missing {prop} {ref}")
        chain = {key}
        parent = cell.get("parent")
        while parent in cells:
            if parent in chain:
                errors.append(f"{key}: parent cycle")
                break
            chain.add(parent)
            parent = cells[parent].get("parent")
    if not cells:
        errors.append("empty diagram")
    if not text_count:
        notes.append("no native labels; check whether this is a flattened picture")
    print(f"  cells={len(cells)} labels={text_count} edges={edge_count} images={image_count} SVG={svg_count}")
    for note in notes[:10]:
        print("  REVIEW",note)
    if len(notes)>10:
        print(f"  + {len(notes)-10} further warnings")
    if errors:
        raise ValueError("; ".join(errors[:10]))


def main(path):
    doc = ET.parse(path).getroot()
    pages = doc.findall("diagram") if doc.tag == "mxfile" else [doc]
    if not pages:
        raise ValueError("No pages")
    for index, page in enumerate(pages,1):
        print(f"{path} | {index} {page.get('name','')}")
        check(model(page))


if __name__ == "__main__":
    if len(sys.argv)<2:
        raise SystemExit("Usage: python check_drawio.py FILE.drawio [...]")
    failed = False
    for arg in sys.argv[1:]:
        try:
            main(Path(arg))
        except (ET.ParseError, ValueError, OSError, zlib.error) as error:
            print("ERROR",arg,error,file=sys.stderr)
            failed = True
    raise SystemExit(int(failed))
