"""Build report/reference.docx (Word styles). Run: uv run --with python-docx python <this file>."""

import io
import subprocess
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

OUT = Path(__file__).resolve().parents[1] / "report/reference.docx"
INK, MUTED, BLUE = RGBColor(31, 42, 48), RGBColor(95, 107, 114), RGBColor(31, 111, 178)

raw = subprocess.check_output(["quarto", "pandoc", "--print-default-data-file", "reference.docx"])
doc = Document(io.BytesIO(raw))
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21), Cm(29.7)
sec.left_margin = sec.right_margin = Cm(2.4)
sec.top_margin, sec.bottom_margin = Cm(2.3), Cm(2.2)
sec.header_distance = sec.footer_distance = Cm(1.2)
sec.gutter = Cm(0)


def style(name, size, color=INK, bold=None, before=0, after=6, keep=False, italic=None):
    s = doc.styles[name]
    s.font.name, s.font.size, s.font.color.rgb = "Arial", Pt(size), color
    s.font.bold, s.font.italic = bold, italic
    fonts = s.element.get_or_add_rPr().get_or_add_rFonts()
    for a in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme"):
        fonts.attrib.pop(qn(f"w:{a}"), None)
    for a in ("ascii", "hAnsi", "cs"):
        fonts.set(qn(f"w:{a}"), "Arial")
    if hasattr(s, "paragraph_format"):
        f = s.paragraph_format
        f.space_before, f.space_after, f.keep_with_next = Pt(before), Pt(after), keep


style("Normal", 11)
style("Body Text", 11, after=7)
style("First Paragraph", 11, after=7)
style("Compact", 11, after=3)
style("Title", 26, bold=True, before=0, after=4)
style("Subtitle", 14, MUTED, bold=False, after=8)
style("Date", 11, MUTED, bold=False, after=16)
style("Heading 1", 18, bold=True, before=22, after=8, keep=True)
style("Heading 2", 13, BLUE, bold=True, before=14, after=5, keep=True)
style("Image Caption", 9.5, MUTED, after=12, italic=False)
style("Table Caption", 9.5, MUTED, after=4, keep=True, italic=False)
for n in ("Title", "Subtitle", "Date", "Image Caption", "Table Caption"):
    doc.styles[n].paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
doc.styles["Hyperlink"].font.color.rgb = BLUE

# Tables: thin row lines, some space in cells, bold header row
W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
table = doc.styles["Table"].element
for tag in ("w:tblPr", "w:tblStylePr"):
    for old in table.findall(qn(tag)):
        table.remove(old)
line = 'w:val="single" w:sz="4" w:space="0" w:color="D5DBDE"'
table.append(
    parse_xml(
        f'<w:tblPr {W}><w:tblInd w:w="0" w:type="dxa"/><w:tblBorders><w:bottom {line}/>'
        f"<w:insideH {line}/></w:tblBorders><w:tblCellMar>"
        '<w:top w:w="40" w:type="dxa"/><w:left w:w="80" w:type="dxa"/>'
        '<w:bottom w:w="40" w:type="dxa"/><w:right w:w="80" w:type="dxa"/></w:tblCellMar></w:tblPr>'
    )
)
table.append(
    parse_xml(
        f'<w:tblStylePr {W} w:type="firstRow"><w:rPr><w:b/></w:rPr><w:tcPr><w:tcBorders>'
        '<w:bottom w:val="single" w:sz="8" w:space="0" w:color="1F2A30"/></w:tcBorders></w:tcPr>'
        "</w:tblStylePr>"
    )
)

# Page number at the foot
p = sec.footer.paragraphs[0]
p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
run = p.add_run()
run.font.size, run.font.color.rgb = Pt(9), MUTED
for kind, text in (("begin", None), (None, "PAGE"), ("end", None)):
    e = OxmlElement("w:instrText" if text else "w:fldChar")
    if text:
        e.text = text
    else:
        e.set(qn("w:fldCharType"), kind)
    run._r.append(e)
doc.save(OUT)
