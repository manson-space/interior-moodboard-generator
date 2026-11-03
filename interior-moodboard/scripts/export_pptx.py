"""Write the board as an editable one-slide PowerPoint file (.pptx).

Standard library only. Every element (text, colour chips, samples, photos,
placeholders) is its own shape, so the board can be rearranged in
PowerPoint, Keynote or Google Slides. The layout mirrors templates/board.html.

Fonts are Georgia and Arial so the slide looks the same on any computer.
"""

from __future__ import annotations

import math
import struct
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

from compose import (COL_GAP, COLUMNS, FURNITURE_GAP, PAD_BOTTOM, PAD_SIDE, PAD_TOP, ROW_GAP,
                     SCENE_LAYOUTS, SHEET_H, SHEET_W, furniture_grow, furniture_row_mm, image_size)
from textures import swatch_png

INK, MUTED, LINE = "2F2C29", "8A847D", "D6D0C8"
SERIF, SANS = "Georgia", "Arial"
PPTX_IMAGES = {".png": "png", ".jpg": "jpeg", ".jpeg": "jpeg", ".gif": "gif"}
CONCEPT_MM = 3.5

NO_LINE = "<a:ln><a:noFill/></a:ln>"
SHADOW = ('<a:effectLst><a:outerShdw blurRad="63500" dist="19050" dir="5400000" algn="t" '
          'rotWithShape="0"><a:srgbClr val="000000"><a:alpha val="24000"/></a:srgbClr>'
          '</a:outerShdw></a:effectLst>')
# Makes pure white transparent, like the multiply blend in board.html.
KNOCKOUT_WHITE = ('<a:clrChange><a:clrFrom><a:srgbClr val="FFFFFF"/></a:clrFrom>'
                  '<a:clrTo><a:srgbClr val="FFFFFF"><a:alpha val="0"/></a:srgbClr></a:clrTo></a:clrChange>')


def emu(mm: float) -> int:
    return int(round(mm * 36000))


def font_size(mm: float) -> int:
    """Font size in hundredths of a point."""
    return int(round(mm * 72 / 25.4 * 100))


def attr(value: str) -> str:
    return escape(value, {'"': "&quot;"})


def xfrm(box, rot: float = 0.0) -> str:
    x, y, w, h = box
    turn = f' rot="{int(rot * 60000) % 21600000}"' if rot else ""
    return (f'<a:xfrm{turn}><a:off x="{emu(x)}" y="{emu(y)}"/>'
            f'<a:ext cx="{emu(w)}" cy="{emu(h)}"/></a:xfrm>')


def solid(hex_color: str) -> str:
    return f'<a:solidFill><a:srgbClr val="{hex_color.lstrip("#").upper()}"/></a:solidFill>'


def gradient(a: str, b: str) -> str:
    return (f'<a:gradFill rotWithShape="1"><a:gsLst>'
            f'<a:gs pos="0"><a:srgbClr val="{a.lstrip("#").upper()}"/></a:gs>'
            f'<a:gs pos="100000"><a:srgbClr val="{b.lstrip("#").upper()}"/></a:gs>'
            f'</a:gsLst><a:lin ang="2700000" scaled="0"/></a:gradFill>')


def contain(box, size, align_x: str = "center", align_y: str = "center"):
    """Largest box with the image's shape that fits inside box (object-fit: contain)."""
    x, y, w, h = box
    iw, ih = size
    scale = min(w / iw, h / ih)
    dw, dh = iw * scale, ih * scale
    dx = 0 if align_x == "left" else (w - dw) / 2
    dy = {"top": 0, "bottom": h - dh}.get(align_y, (h - dh) / 2)
    return x + dx, y + dy, dw, dh


def cover(box, size):
    """Crop fractions (left, top, right, bottom) that fill box (object-fit: cover)."""
    _, _, w, h = box
    iw, ih = size
    if iw / ih > w / h:
        cut = (1 - (w / h) / (iw / ih)) / 2
        return cut, 0, cut, 0
    cut = (1 - (iw / ih) / (w / h)) / 2
    return 0, cut, 0, cut


class Slide:
    def __init__(self):
        self.shapes: list[str] = []
        self.media: list[tuple[str, bytes]] = []
        self._next_id = 2

    def _id(self) -> int:
        self._next_id += 1
        return self._next_id - 1

    def _paragraphs(self, paragraphs, align: str) -> str:
        out = []
        for text, style in paragraphs:
            run = f'lang="en-GB" sz="{font_size(style.get("size", CONCEPT_MM))}" dirty="0"'
            if style.get("caps"):
                run += f' cap="{style["caps"]}"'
            if style.get("spacing"):
                run += f' spc="{style["spacing"]}"'
            line = int(style.get("line", 1.2) * 100000)
            out.append(f'<a:p><a:pPr algn="{align}"><a:lnSpc><a:spcPct val="{line}"/></a:lnSpc></a:pPr>'
                       f'<a:r><a:rPr {run}>{solid(style.get("colour", INK))}'
                       f'<a:latin typeface="{style.get("font", SANS)}"/></a:rPr>'
                       f'<a:t>{escape(text)}</a:t></a:r></a:p>')
        return "".join(out)

    def shape(self, box, *, geometry="rect", fill="<a:noFill/>", line=NO_LINE, effect="",
              paragraphs=(), align="l", anchor="t", name="Shape", text_box=False):
        body = ""
        if paragraphs or text_box:
            body = (f'<p:txBody><a:bodyPr wrap="square" lIns="0" tIns="0" rIns="0" bIns="0" '
                    f'anchor="{anchor}"><a:noAutofit/></a:bodyPr><a:lstStyle/>'
                    f'{self._paragraphs(paragraphs, align) or "<a:p/>"}</p:txBody>')
        box_flag = ' txBox="1"' if text_box else ""
        self.shapes.append(
            f'<p:sp><p:nvSpPr><p:cNvPr id="{self._id()}" name="{attr(name)}"/>'
            f'<p:cNvSpPr{box_flag}/><p:nvPr/></p:nvSpPr>'
            f'<p:spPr>{xfrm(box)}<a:prstGeom prst="{geometry}"><a:avLst/></a:prstGeom>'
            f'{fill}{line}{effect}</p:spPr>{body}</p:sp>')

    def text(self, box, paragraphs, *, align="l", anchor="t", name="Text"):
        self.shape(box, paragraphs=paragraphs, align=align, anchor=anchor, name=name, text_box=True)

    def add_media(self, data: bytes, ext: str) -> str:
        self.media.append((f"image{len(self.media) + 1}.{ext}", data))
        return f"rId{len(self.media) + 1}"  # rId1 is the slide layout

    def picture(self, box, data: bytes, ext: str, *, crop=None, geometry="rect", rot=0.0,
                shadow=False, knockout=False, name="Picture"):
        rel = self.add_media(data, ext)
        src = ""
        if crop:
            left, top, right, bottom = (int(c * 100000) for c in crop)
            src = f'<a:srcRect l="{left}" t="{top}" r="{right}" b="{bottom}"/>'
        self.shapes.append(
            f'<p:pic><p:nvPicPr><p:cNvPr id="{self._id()}" name="{attr(name)}"/>'
            f'<p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr><p:nvPr/></p:nvPicPr>'
            f'<p:blipFill><a:blip r:embed="{rel}">{KNOCKOUT_WHITE if knockout else ""}</a:blip>'
            f'{src}<a:stretch><a:fillRect/></a:stretch></p:blipFill>'
            f'<p:spPr>{xfrm(box, rot)}<a:prstGeom prst="{geometry}"><a:avLst/></a:prstGeom>'
            f'{SHADOW if shadow else ""}</p:spPr></p:pic>')


def write_pptx(spec: dict, base: Path, out: Path) -> list[str]:
    """Write the board to out. Returns notes about anything that couldn't go in."""
    notes: list[str] = []
    slide = Slide()

    def image(rel, slot):
        """(data, extension, (width, height)) for an image PowerPoint can show, or None."""
        if not rel:
            return None
        path = (base / rel).resolve()
        if not path.is_file():
            return None  # already reported when board.html was built
        ext = PPTX_IMAGES.get(path.suffix.lower())
        if not ext:
            notes.append(f"{slot}: {path.suffix} images can't go into PowerPoint; left as a placeholder")
            return None
        data = path.read_bytes()
        try:
            size = image_size(data)
        except (struct.error, IndexError):
            size = None
        return data, ext, size or (1, 1)

    palette = spec["palette"]
    materials = spec.get("materials") or []
    scenes = spec.get("scenes") or []
    furniture = spec.get("furniture") or []
    plan = image((spec.get("floor_plan") or {}).get("image"), "floor plan")
    pieces = [(piece, image(piece.get("image"), f"furniture: {piece.get('name', '')}"))
              for piece in furniture]
    aspects = [photo[2][0] / photo[2][1] if photo else 1.0 for _, photo in pieces]

    # Columns and rows, as in the CSS grid.
    inner_w, inner_h = SHEET_W - 2 * PAD_SIDE, SHEET_H - PAD_TOP - PAD_BOTTOM
    col1, col2 = inner_w * COLUMNS[0], inner_w * COLUMNS[1]
    col3 = inner_w - col1 - col2 - 2 * COL_GAP
    x1 = PAD_SIDE
    x2 = x1 + col1 + COL_GAP
    x3 = x2 + col2 + COL_GAP
    left_w = col1 if plan else col1 + COL_GAP + col2

    project = str(spec.get("project") or "")
    concept = [p.strip() for p in str(spec.get("concept") or "").split("\n\n") if p.strip()]
    text_w = min(125.0, left_w)
    per_line = text_w / (CONCEPT_MM * 0.5)
    lines = sum(math.ceil(len(p) / per_line) for p in concept)
    head_h = (5.5 if project else 0) + 13 + lines * CONCEPT_MM * 1.45 + 1.5 * len(concept)
    row1 = max(head_h, 30.0)
    row3 = furniture_row_mm(aspects)
    row2 = inner_h - row1 - row3 - 2 * ROW_GAP
    y1 = PAD_TOP
    y2 = y1 + row1 + ROW_GAP
    y3 = y2 + row2 + ROW_GAP

    # Title and concept
    y = y1
    if project:
        slide.text((x1, y, left_w, 4), [(project, {"size": 2.8, "caps": "all", "spacing": 150,
                                                  "colour": MUTED})], name="Project")
        y += 5.5
    slide.text((x1, y, left_w, 11), [(spec["title"], {"size": 10, "font": SERIF, "caps": "small",
                                                    "spacing": 50, "line": 1.0})], name="Title")
    if concept:
        slide.text((x1, y + 13, text_w, y1 + row1 - (y + 13)),
                   [(p, {"size": CONCEPT_MM, "line": 1.4}) for p in concept], name="Concept")

    # Palette
    cell = col3 / len(palette)
    for i, colour in enumerate(palette):
        chip = (x3 + cell * i + (cell - 21) / 2, y1, 21, 21)
        if colour.get("texture"):
            # An ellipse filled with the texture is round in every app; a cropped picture isn't.
            rel = slide.add_media(swatch_png(colour["texture"], colour["hex"], colour.get("name", "")), "png")
            slide.shape(chip, geometry="ellipse", effect=SHADOW, name=colour.get("name", "Colour"),
                        fill=f'<a:blipFill rotWithShape="1"><a:blip r:embed="{rel}"/>'
                             f'<a:stretch><a:fillRect/></a:stretch></a:blipFill>')
        else:
            slide.shape(chip, geometry="ellipse", fill=solid(colour["hex"]), effect=SHADOW,
                        name=colour.get("name", "Colour"))
        slide.text((x3 + cell * i, y1 + 23, cell, 8),
                   [(colour.get("name", ""), {"size": 2.5}),
                    (colour["hex"].upper(), {"size": 2.5, "colour": MUTED, "spacing": 30})],
                   align="ctr", name=f'{colour.get("name", "Colour")} label')

    # Materials: one flat-lay photo, or a grid of samples
    mats = (x1, y2, left_w, row2)
    flatlay = image((spec.get("materials_flatlay") or {}).get("image"), "materials flat-lay")
    if flatlay:
        data, ext, size = flatlay
        legend = " · ".join(m["name"] for m in materials)
        photo_box = (x1, y2, left_w, row2 - (7 if legend else 0))
        slide.picture(contain(photo_box, size, align_x="left"), data, ext,
                      knockout=True, name="Material flat-lay")
        if legend:
            slide.text((x1, y2 + row2 - 5, left_w, 5), [(legend, {"size": 2.5, "colour": MUTED})],
                       name="Material legend")
    elif materials:
        count = len(materials)
        cols = 1 if count == 1 else 2 if count in (2, 4) else 3
        rows = math.ceil(count / cols)
        cell_w = (left_w - (cols - 1) * 4) / cols
        cell_h = (row2 - (rows - 1) * 4.5) / rows
        for i, material in enumerate(materials):
            cx = x1 + (i % cols) * (cell_w + 4)
            cy = y2 + (i // cols) * (cell_h + 4.5)
            face = (cx, cy, cell_w, cell_h - 7)
            photo = image(material.get("image"), f"material: {material['name']}")
            data, ext, size = photo or (swatch_png(material.get("texture", "paint"), material["hex"],
                                                   material["name"]), "png", (1, 1))
            slide.picture(face, data, ext, crop=cover(face, size), shadow=True,
                          rot={0: -1.2, 1: 0.8}.get(i % 3, 0.0), name=material["name"])
            caption = [(material["name"], {"size": 2.5})]
            if material.get("finish"):
                caption.append((material["finish"], {"size": 2.5, "colour": MUTED}))
            slide.text((cx, cy + cell_h - 5.5, cell_w, 6), caption, name=f"{material['name']} label")

    # Floor plan
    if plan:
        data, ext, size = plan
        caption = (spec.get("floor_plan") or {}).get("caption")
        plan_h = row1 + ROW_GAP + row2
        slide.picture(contain((x2, y1, col2, plan_h - (7 if caption else 0)), size), data, ext,
                      knockout=True, name="Floor plan")
        if caption:
            slide.text((x2, y1 + plan_h - 5, col2, 5), [(caption, {"size": 2.5, "colour": MUTED})],
                       align="ctr", name="Floor plan caption")

    # Inspiration photos on a 6 x 6 grid, placed row by row like CSS grid auto-flow
    scene_h = row2 + ROW_GAP + row3
    gap = 2.5
    unit_w, unit_h = (col3 - 5 * gap) / 6, (scene_h - 5 * gap) / 6
    col = row = 0
    tints = [c["hex"] for c in palette]
    for i, (scene, (span_c, span_r)) in enumerate(zip(scenes, SCENE_LAYOUTS.get(len(scenes), []))):
        if col + span_c > 6:
            col, row = 0, row + span_r
        box = (x3 + col * (unit_w + gap), y2 + row * (unit_h + gap),
               span_c * unit_w + (span_c - 1) * gap, span_r * unit_h + (span_r - 1) * gap)
        col += span_c
        title = scene.get("title") or f"Scene {i + 1}"
        photo = image(scene.get("image"), f"scene: {title}")
        if photo:
            data, ext, size = photo
            slide.picture(box, data, ext, crop=cover(box, size), name=title)
        else:
            slide.shape(box, fill=gradient(tints[i % len(tints)], tints[(i + 1) % len(tints)]),
                        anchor="ctr", align="ctr", name=f"{title} (image to add)",
                        paragraphs=[(title, {"size": 3}),
                                    ("IMAGE TO ADD", {"size": 2.2, "colour": MUTED, "spacing": 100})])

    # Furniture: wider images get a wider share of the row
    if pieces:
        grows = [furniture_grow(a) for a in aspects]
        usable = col1 + COL_GAP + col2 - (len(pieces) - 1) * FURNITURE_GAP
        x = x1
        for (piece, photo), grow in zip(pieces, grows):
            w = usable * grow / sum(grows)
            name = piece.get("name") or "Furniture"
            slot = (x, y3, w, row3 - 6)
            if photo:
                data, ext, size = photo
                slide.picture(contain(slot, size, align_y="bottom"), data, ext, knockout=True, name=name)
            else:
                slide.shape(slot, line=f'<a:ln w="9525">{solid(LINE)}<a:prstDash val="dash"/></a:ln>',
                            anchor="ctr", align="ctr", name=f"{name} (image to add)",
                            paragraphs=[("IMAGE TO ADD", {"size": 2.2, "colour": MUTED, "spacing": 100})])
            slide.text((x, y3 + row3 - 4, w, 4), [(name, {"size": 2.5, "colour": MUTED})],
                       align="ctr", name=f"{name} label")
            x += w + FURNITURE_GAP

    _write_package(out, slide, spec["title"])
    return notes


NS = ('xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
      'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
      'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"')
XML = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
EMPTY_TREE = ('<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
              '<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/>'
              '<a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>')


def _rels(*targets: tuple[str, str]) -> str:
    items = "".join(f'<Relationship Id="rId{i}" Type="{kind}" Target="{target}"/>'
                    for i, (kind, target) in enumerate(targets, 1))
    return f'{XML}<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">{items}</Relationships>'


def _theme() -> str:
    colours = {"dk1": INK, "lt1": "FFFFFF", "dk2": "5A5550", "lt2": "E9E7E3", "accent1": "C49A6C",
               "accent2": "A9A8A4", "accent3": "B08D4F", "accent4": "8A5A33", "accent5": "6F7A5A",
               "accent6": "3C3C3E", "hlink": "8C6A43", "folHlink": MUTED}
    scheme = "".join(f'<a:{k}><a:srgbClr val="{v}"/></a:{k}>' for k, v in colours.items())
    three = lambda item: item * 3
    fill = '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
    line = '<a:ln w="6350"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln>'
    return (f'{XML}<a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="Mood board">'
            f'<a:themeElements><a:clrScheme name="Mood board">{scheme}</a:clrScheme>'
            f'<a:fontScheme name="Mood board">'
            f'<a:majorFont><a:latin typeface="{SERIF}"/><a:ea typeface=""/><a:cs typeface=""/></a:majorFont>'
            f'<a:minorFont><a:latin typeface="{SANS}"/><a:ea typeface=""/><a:cs typeface=""/></a:minorFont>'
            f'</a:fontScheme><a:fmtScheme name="Mood board">'
            f'<a:fillStyleLst>{three(fill)}</a:fillStyleLst><a:lnStyleLst>{three(line)}</a:lnStyleLst>'
            f'<a:effectStyleLst>{three("<a:effectStyle><a:effectLst/></a:effectStyle>")}</a:effectStyleLst>'
            f'<a:bgFillStyleLst>{three(fill)}</a:bgFillStyleLst></a:fmtScheme></a:themeElements>'
            f'<a:objectDefaults/><a:extraClrSchemeLst/></a:theme>')


def _write_package(out: Path, slide: Slide, title: str) -> None:
    pml = "application/vnd.openxmlformats-officedocument.presentationml"
    content_types = (
        f'{XML}<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Default Extension="png" ContentType="image/png"/>'
        '<Default Extension="jpeg" ContentType="image/jpeg"/>'
        '<Default Extension="gif" ContentType="image/gif"/>'
        f'<Override PartName="/ppt/presentation.xml" ContentType="{pml}.presentation.main+xml"/>'
        f'<Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="{pml}.slideMaster+xml"/>'
        f'<Override PartName="/ppt/slideLayouts/slideLayout1.xml" ContentType="{pml}.slideLayout+xml"/>'
        f'<Override PartName="/ppt/slides/slide1.xml" ContentType="{pml}.slide+xml"/>'
        '<Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>'
        '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
        '<Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>'
        '</Types>')
    presentation = (
        f'{XML}<p:presentation {NS}>'
        '<p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst>'
        '<p:sldIdLst><p:sldId id="256" r:id="rId2"/></p:sldIdLst>'
        f'<p:sldSz cx="{emu(SHEET_W)}" cy="{emu(SHEET_H)}"/><p:notesSz cx="6858000" cy="9144000"/>'
        '</p:presentation>')
    master = (
        f'{XML}<p:sldMaster {NS}><p:cSld><p:spTree>{EMPTY_TREE}</p:spTree></p:cSld>'
        '<p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" '
        'accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" '
        'folHlink="folHlink"/>'
        '<p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst></p:sldMaster>')
    layout = (
        f'{XML}<p:sldLayout {NS} type="blank" preserve="1"><p:cSld name="Blank">'
        f'<p:spTree>{EMPTY_TREE}</p:spTree></p:cSld>'
        '<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sldLayout>')
    slide_xml = (
        f'{XML}<p:sld {NS}><p:cSld>'
        f'<p:bg><p:bgPr>{solid("FFFFFF")}<a:effectLst/></p:bgPr></p:bg>'
        f'<p:spTree>{EMPTY_TREE}{"".join(slide.shapes)}</p:spTree></p:cSld>'
        '<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>')
    core = (
        f'{XML}<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
        'xmlns:dc="http://purl.org/dc/elements/1.1/">'
        f'<dc:title>{escape(title)}</dc:title></cp:coreProperties>')
    app = (
        f'{XML}<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties">'
        '<Application>interior-moodboard</Application><Slides>1</Slides></Properties>')

    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as package:
        package.writestr("[Content_Types].xml", content_types)
        package.writestr("_rels/.rels", _rels(
            (f"{REL}/officeDocument", "ppt/presentation.xml"),
            ("http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties",
             "docProps/core.xml"),
            (f"{REL}/extended-properties", "docProps/app.xml")))
        package.writestr("docProps/core.xml", core)
        package.writestr("docProps/app.xml", app)
        package.writestr("ppt/presentation.xml", presentation)
        package.writestr("ppt/_rels/presentation.xml.rels", _rels(
            (f"{REL}/slideMaster", "slideMasters/slideMaster1.xml"),
            (f"{REL}/slide", "slides/slide1.xml"),
            (f"{REL}/theme", "theme/theme1.xml")))
        package.writestr("ppt/slideMasters/slideMaster1.xml", master)
        package.writestr("ppt/slideMasters/_rels/slideMaster1.xml.rels", _rels(
            (f"{REL}/slideLayout", "../slideLayouts/slideLayout1.xml"),
            (f"{REL}/theme", "../theme/theme1.xml")))
        package.writestr("ppt/slideLayouts/slideLayout1.xml", layout)
        package.writestr("ppt/slideLayouts/_rels/slideLayout1.xml.rels", _rels(
            (f"{REL}/slideMaster", "../slideMasters/slideMaster1.xml")))
        package.writestr("ppt/theme/theme1.xml", _theme())
        package.writestr("ppt/slides/slide1.xml", slide_xml)
        package.writestr("ppt/slides/_rels/slide1.xml.rels", _rels(
            (f"{REL}/slideLayout", "../slideLayouts/slideLayout1.xml"),
            *((f"{REL}/image", f"../media/{name}") for name, _ in slide.media)))
        for name, data in slide.media:
            package.writestr(f"ppt/media/{name}", data, compress_type=zipfile.ZIP_STORED)
