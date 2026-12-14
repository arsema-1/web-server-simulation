"""
build_report.py
---------------
Convert report/REPORT.md into a formatted Word document.

The script:
  1. creates a Pandoc reference document with the report's styles;
  2. converts the Markdown report to DOCX (with a table-of-contents field);
  3. moves the TOC behind the title page and inserts a page break;
  4. sets A4 page size, margins, header and "Page X of Y" footer;
  5. formats tables (borders, shaded repeated header row, small font);
  6. asks Word to refresh fields (including the TOC) when the file is opened.

Usage:
    python build_report.py
"""

import os

import pypandoc
from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

REPORT_DIR = "report"
SOURCE = os.path.join(REPORT_DIR, "REPORT.md")
REFERENCE = os.path.join(REPORT_DIR, "_reference.docx")
OUTPUT = os.path.join(REPORT_DIR, "Web_Server_Simulation_Report.docx")

NAVY = RGBColor(0x1F, 0x38, 0x64)
BLUE = RGBColor(0x2E, 0x54, 0x96)
GREY = RGBColor(0x59, 0x59, 0x59)


# ---------------------------------------------------------------------------
# Reference document
# ---------------------------------------------------------------------------

def _set_font(style, name="Calibri", size=None, bold=None, italic=None,
              color=None):
    style.font.name = name
    if size is not None:
        style.font.size = Pt(size)
    if bold is not None:
        style.font.bold = bold
    if italic is not None:
        style.font.italic = italic
    if color is not None:
        style.font.color.rgb = color


def _get_or_add_style(doc, name):
    """Return a paragraph style, creating it when the template lacks it."""
    try:
        return doc.styles[name]
    except KeyError:
        style = doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
        style.base_style = doc.styles["Normal"]
        return style


def create_reference_document():
    doc = Document()

    normal = doc.styles["Normal"]
    _set_font(normal, "Calibri", 11)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.15

    for name in ("Body Text", "First Paragraph", "Compact"):
        style = _get_or_add_style(doc, name)
        _set_font(style, "Calibri", 11)
        style.paragraph_format.space_after = Pt(6)
        style.paragraph_format.line_spacing = 1.15
        if name != "Compact":
            style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    title = doc.styles["Title"]
    _set_font(title, "Calibri Light", 26, bold=True, color=NAVY)
    title.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title.paragraph_format.space_before = Pt(90)
    title.paragraph_format.space_after = Pt(12)

    subtitle = doc.styles["Subtitle"]
    _set_font(subtitle, "Calibri Light", 14, italic=True, color=GREY)
    subtitle.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle.paragraph_format.space_after = Pt(30)

    author = _get_or_add_style(doc, "Author")
    _set_font(author, "Calibri", 11, color=GREY)
    author.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    author.paragraph_format.space_after = Pt(0)
    author.paragraph_format.line_spacing = 1.15

    date = _get_or_add_style(doc, "Date")
    _set_font(date, "Calibri", 11, color=GREY)
    date.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    date.paragraph_format.space_before = Pt(18)
    date.paragraph_format.space_after = Pt(0)

    heading_specs = {
        "Heading 1": (16, NAVY, 18, 8),
        "Heading 2": (13, BLUE, 14, 6),
        "Heading 3": (11.5, BLUE, 10, 4),
    }
    for name, (size, color, before, after) in heading_specs.items():
        try:
            style = doc.styles[name]
        except KeyError:
            continue
        _set_font(style, "Calibri Light", size, bold=True, color=color)
        style.paragraph_format.space_before = Pt(before)
        style.paragraph_format.space_after = Pt(after)
        style.paragraph_format.keep_with_next = True

    caption = _get_or_add_style(doc, "Image Caption")
    _set_font(caption, "Calibri", 9, italic=True, color=GREY)
    caption.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    caption.paragraph_format.space_after = Pt(12)
    caption.paragraph_format.space_before = Pt(4)

    for name in ("Source Code", "Verbatim Char"):
        try:
            style = doc.styles[name]
            _set_font(style, "Consolas", 9)
        except KeyError:
            pass

    doc.save(REFERENCE)


# ---------------------------------------------------------------------------
# XML helpers
# ---------------------------------------------------------------------------

def _find_first_page_break_paragraph(doc):
    for paragraph in doc.paragraphs:
        for br in paragraph._p.iter(qn("w:br")):
            if br.get(qn("w:type")) == "page":
                return paragraph._p
    return None


def _insert_page_break_after(element):
    """Insert a new paragraph containing a page break after *element*."""
    p = OxmlElement("w:p")
    r = OxmlElement("w:r")
    br = OxmlElement("w:br")
    br.set(qn("w:type"), "page")
    r.append(br)
    p.append(r)
    element.addnext(p)
    return p


def _move_toc_after_title_page(doc):
    """Pandoc puts the TOC above the first page break; move it below."""
    body = doc.element.body
    sdt = body.find(qn("w:sdt"))
    pagebreak = _find_first_page_break_paragraph(doc)
    if sdt is None or pagebreak is None:
        return
    # Only move the TOC if it currently precedes the page break.
    if list(body).index(sdt) < list(body).index(pagebreak):
        pagebreak.addnext(sdt)
        _insert_page_break_after(sdt)


def _add_field(paragraph, instruction, placeholder="1"):
    def _run_with(element):
        run = paragraph.add_run()
        run._r.append(element)
        return run

    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    _run_with(begin)

    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = f" {instruction} "
    _run_with(instr)

    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    _run_with(separate)

    text = OxmlElement("w:t")
    text.text = placeholder
    _run_with(text)

    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    _run_with(end)


def _add_bottom_border(paragraph, color="BFBFBF", size="6"):
    pPr = paragraph._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), size)
    bottom.set(qn("w:space"), "4")
    bottom.set(qn("w:color"), color)
    pBdr.append(bottom)
    pPr.append(pBdr)


def _set_cell_shading(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcPr.append(shd)


def _set_table_borders(table, color="A6A6A6", size="4"):
    tbl = table._tbl
    tblPr = tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        element = OxmlElement(f"w:{edge}")
        element.set(qn("w:val"), "single")
        element.set(qn("w:sz"), size)
        element.set(qn("w:space"), "0")
        element.set(qn("w:color"), color)
        borders.append(element)
    tblPr.append(borders)


def _set_cell_margins(table, top=40, bottom=40, left=80, right=80):
    tblPr = table._tbl.tblPr
    margins = OxmlElement("w:tblCellMar")
    for side, value in (("top", top), ("left", left),
                        ("bottom", bottom), ("right", right)):
        element = OxmlElement(f"w:{side}")
        element.set(qn("w:w"), str(value))
        element.set(qn("w:type"), "dxa")
        margins.append(element)
    tblPr.append(margins)


def _repeat_header_row(row):
    trPr = row._tr.get_or_add_trPr()
    tblHeader = OxmlElement("w:tblHeader")
    tblHeader.set(qn("w:val"), "true")
    trPr.append(tblHeader)


def _cant_split(row):
    trPr = row._tr.get_or_add_trPr()
    cantSplit = OxmlElement("w:cantSplit")
    trPr.append(cantSplit)


def keep_figures_with_captions(doc):
    """Prevent an image paragraph from being separated from its caption."""
    for paragraph in doc.paragraphs:
        if paragraph._p.findall(".//" + qn("w:drawing")):
            paragraph.paragraph_format.keep_with_next = True
            paragraph.paragraph_format.space_before = Pt(6)
            paragraph.paragraph_format.space_after = Pt(2)


def format_tables(doc):
    for table in doc.tables:
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = True
        _set_table_borders(table)
        _set_cell_margins(table)
        for row_index, row in enumerate(table.rows):
            _cant_split(row)
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    paragraph.paragraph_format.space_after = Pt(2)
                    paragraph.paragraph_format.space_before = Pt(1)
                    paragraph.paragraph_format.line_spacing = 1.0
                    for run in paragraph.runs:
                        run.font.size = Pt(9)
                        if row_index == 0:
                            run.font.bold = True
                if row_index == 0:
                    _set_cell_shading(cell, "D9E2F3")
        _repeat_header_row(table.rows[0])


# ---------------------------------------------------------------------------
# Page setup, header, footer
# ---------------------------------------------------------------------------

def format_document(doc):
    section = doc.sections[0]
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.4)
    section.bottom_margin = Cm(2.2)
    section.left_margin = Cm(2.5)
    section.right_margin = Cm(2.5)
    section.header_distance = Cm(1.0)
    section.footer_distance = Cm(1.0)

    section.different_first_page_header_footer = True

    header = section.header
    header_para = header.paragraphs[0]
    header_para.text = "Web Server Queueing Simulation — Mini Project Report"
    header_para.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    for run in header_para.runs:
        run.font.size = Pt(8)
        run.font.color.rgb = GREY
        run.font.name = "Calibri"
    _add_bottom_border(header_para)

    footer = section.footer
    footer_para = footer.paragraphs[0]
    footer_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = footer_para.add_run("Page ")
    run.font.size = Pt(9)
    run.font.color.rgb = GREY
    _add_field(footer_para, "PAGE")
    run = footer_para.add_run(" of ")
    run.font.size = Pt(9)
    run.font.color.rgb = GREY
    _add_field(footer_para, "NUMPAGES")
    for r in footer_para.runs:
        r.font.size = Pt(9)
        r.font.color.rgb = GREY
        r.font.name = "Calibri"

    # Empty first-page header/footer (title page).
    section.first_page_header.paragraphs[0].text = ""
    section.first_page_footer.paragraphs[0].text = ""

    # Ask Word to refresh the TOC and page-number fields on open.
    settings = doc.settings.element
    update = OxmlElement("w:updateFields")
    update.set(qn("w:val"), "true")
    settings.append(update)


def set_properties(doc):
    props = doc.core_properties
    props.title = "Simulation and Modeling of a Web Server Queueing System"
    props.subject = "Mini Project Report — Simulation and Modeling in Software Engineering"
    props.author = ("ANASIMOS DERBE, ARSEMA TEFERA, ARSEMA TEWODROS, "
                    "ARSEMA TSEGAY, AZARYA MELKAMU")
    props.keywords = ("discrete-event simulation, queueing theory, SimPy, "
                      "capacity planning, M/M/c, verification and validation")
    props.comments = ("Generated from report/REPORT.md. Results are reproducible "
                      "from the repository.")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    if not os.path.isfile(SOURCE):
        raise FileNotFoundError(f"Report source not found: {SOURCE}")

    print("Creating reference document...")
    create_reference_document()

    print("Converting Markdown to DOCX...")
    pypandoc.convert_file(
        SOURCE,
        "docx",
        outputfile=OUTPUT,
        extra_args=[
            f"--reference-doc={REFERENCE}",
            "--toc",
            "--toc-depth=2",
            f"--resource-path={REPORT_DIR}",
            "--standalone",
        ],
    )

    print("Post-processing DOCX...")
    doc = Document(OUTPUT)

    _move_toc_after_title_page(doc)
    format_document(doc)
    format_tables(doc)
    keep_figures_with_captions(doc)
    set_properties(doc)

    doc.save(OUTPUT)

    os.remove(REFERENCE)
    print(f"Created: {os.path.abspath(OUTPUT)}")
    print(f"Size: {os.path.getsize(OUTPUT) / 1024:.1f} KB")


if __name__ == "__main__":
    main()
