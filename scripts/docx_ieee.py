"""Small helper layer over python-docx for an IEEE-style (two-column) paper."""
import re

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

FONT = "Times New Roman"
ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII", "XIII",
         "XIV", "XV", "XVI", "XVII", "XVIII", "XIX", "XX"]
LINK_BLUE = RGBColor(0x0B, 0x4F, 0x9C)


def _font(run_or_style, size=None, bold=None, italic=None, smallcaps=None):
    f = run_or_style.font
    f.name = FONT
    rpr = run_or_style.element.get_or_add_rPr() if hasattr(run_or_style, "element") else None
    if rpr is not None:
        fonts = rpr.find(qn("w:rFonts"))
        if fonts is None:
            fonts = OxmlElement("w:rFonts")
            rpr.insert(0, fonts)
        for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
            fonts.set(qn(a), FONT)
    if size is not None:
        f.size = Pt(size)
    if bold is not None:
        f.bold = bold
    if italic is not None:
        f.italic = italic
    if smallcaps is not None:
        f.small_caps = smallcaps


def _cols(section, n, space_in=0.25):
    sp = section._sectPr
    for c in sp.findall(qn("w:cols")):
        sp.remove(c)
    cols = OxmlElement("w:cols")
    cols.set(qn("w:num"), str(n))
    cols.set(qn("w:space"), str(int(space_in * 1440)))
    sp.append(cols)


class Paper:
    def __init__(self, ref_order, ref_text):
        self.doc = Document()
        self.ref_order = ref_order            # list of keys, IEEE numbering = position + 1
        self.ref_text = ref_text              # key -> list of (text, style) runs
        self.num = {k: i + 1 for i, k in enumerate(ref_order)}
        self.seen = []                        # order of first citation, to assert IEEE ordering
        self.h1 = 0
        self.h2 = 0
        self.tables = 0
        self.figs = 0
        self._setup()

    # ------------------------------------------------------------ setup
    def _setup(self):
        d = self.doc
        s = d.sections[0]
        s.page_width, s.page_height = Inches(8.5), Inches(11)
        s.top_margin, s.bottom_margin = Inches(0.75), Inches(1.0)
        s.left_margin = s.right_margin = Inches(0.625)
        _cols(s, 1)
        st = d.styles["Normal"]
        _font(st, 10)
        st.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
        pf = st.paragraph_format
        pf.space_before, pf.space_after, pf.line_spacing = Pt(0), Pt(0), 1.0
        for name, size, italic, smallcaps, align, before, after in [
            ("Heading 1", 10, False, True, WD_ALIGN_PARAGRAPH.CENTER, 10, 5),
            ("Heading 2", 10, True, False, WD_ALIGN_PARAGRAPH.LEFT, 6, 3),
        ]:
            h = d.styles[name]
            _font(h, size, bold=False, italic=italic, smallcaps=smallcaps)
            h.font.color.rgb = RGBColor(0, 0, 0)
            rpr = h.element.get_or_add_rPr()
            rf = rpr.find(qn("w:rFonts"))
            if rf is None:
                rf = OxmlElement("w:rFonts"); rpr.insert(0, rf)
            for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
                rf.set(qn(a), FONT)
            for a in ("w:asciiTheme", "w:hAnsiTheme", "w:cstheme", "w:eastAsiaTheme"):
                if rf.get(qn(a)) is not None:
                    del rf.attrib[qn(a)]
            h.paragraph_format.alignment = align
            h.paragraph_format.space_before, h.paragraph_format.space_after = Pt(before), Pt(after)
            h.paragraph_format.keep_with_next = True
            h.paragraph_format.first_line_indent = Inches(0)
        self._page_numbers()

    def _page_numbers(self):
        p = self.doc.sections[0].footer.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run()
        _font(r, 9)
        for tag, text in (("begin", None), (None, "PAGE"), ("end", None)):
            if tag:
                e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), tag); r._r.append(e)
            else:
                e = OxmlElement("w:instrText"); e.set(qn("xml:space"), "preserve"); e.text = text; r._r.append(e)

    # ------------------------------------------------------------ layout
    def two_columns(self):
        s = self.doc.add_section(WD_SECTION.CONTINUOUS)
        _cols(s, 2)

    def one_column(self):
        s = self.doc.add_section(WD_SECTION.CONTINUOUS)
        _cols(s, 1)

    # ------------------------------------------------------------ text
    def cite(self, keys):
        nums = []
        for k in keys:
            if k not in self.seen:
                self.seen.append(k)
            nums.append(self.num[k])
        nums = sorted(set(nums))
        # IEEE: consecutive runs of 3+ as [3]-[5]
        out, i = [], 0
        while i < len(nums):
            j = i
            while j + 1 < len(nums) and nums[j + 1] == nums[j] + 1:
                j += 1
            if j - i >= 2:
                out.append(f"[{nums[i]}]–[{nums[j]}]")
            else:
                out.extend(f"[{n}]" for n in nums[i:j + 1])
            i = j + 1
        return ", ".join(out)

    def _rich(self, p, text, size=10, italic=False, bold=False):
        """Supports [@key; @key] citations, **bold**, *italic*, `code` (rendered in Courier New)."""
        text = re.sub(r"\[@([^\]]+)\]", lambda m: self.cite([k.strip().lstrip("@") for k in m.group(1).split(";")]), text)
        for tok in re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)", text):
            if not tok:
                continue
            b, it, code = bold, italic, False
            if tok.startswith("**"):
                tok, b = tok[2:-2], True
            elif tok.startswith("*"):
                tok, it = tok[1:-1], True
            elif tok.startswith("`"):
                tok, code = tok[1:-1], True
            r = p.add_run(tok)
            _font(r, size - (0.5 if code else 0), bold=b, italic=it)
            if code:
                r.font.name = "Courier New"
                r._r.rPr.rFonts.set(qn("w:ascii"), "Courier New")
                r._r.rPr.rFonts.set(qn("w:hAnsi"), "Courier New")
        return p

    def para(self, text, indent=True, size=10, align=WD_ALIGN_PARAGRAPH.JUSTIFY, after=0, before=0,
             italic=False, keep=False):
        p = self.doc.add_paragraph()
        p.alignment = align
        pf = p.paragraph_format
        pf.first_line_indent = Inches(0.14) if indent else Inches(0)
        pf.space_after, pf.space_before = Pt(after), Pt(before)
        pf.keep_with_next = keep
        return self._rich(p, text, size=size, italic=italic)

    def items(self, rows, style="num", size=10):
        """IEEE-style inline lists: 1) ... or bullets drawn with a hanging indent."""
        for i, t in enumerate(rows, 1):
            p = self.doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            pf = p.paragraph_format
            pf.left_indent, pf.first_line_indent = Inches(0.3), Inches(-0.2)
            pf.space_after = Pt(1)
            lead = f"{i})" if style == "num" else "•"
            r = p.add_run(lead + "\t")
            _font(r, size)
            pf.tab_stops.add_tab_stop(Inches(0.3))
            self._rich(p, t, size=size)

    def h1_(self, title):
        self.h2 = 0
        roman = ROMAN[self.h1]
        self.h1 += 1
        p = self.doc.add_paragraph(style="Heading 1")
        r = p.add_run(f"{roman}. {title}")
        _font(r, 10, smallcaps=True)
        return p

    def h1_unnumbered(self, title):
        p = self.doc.add_paragraph(style="Heading 1")
        r = p.add_run(title)
        _font(r, 10, smallcaps=True)

    def h2_(self, title):
        letter = chr(ord("A") + self.h2)
        self.h2 += 1
        p = self.doc.add_paragraph(style="Heading 2")
        r = p.add_run(f"{letter}. {title}")
        _font(r, 10, italic=True)

    # ------------------------------------------------------------ hyperlink
    def link(self, p, url, text=None, size=8):
        part = self.doc.part
        rid = part.relate_to(url, "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
                             is_external=True)
        h = OxmlElement("w:hyperlink")
        h.set(qn("r:id"), rid)
        r = OxmlElement("w:r")
        rpr = OxmlElement("w:rPr")
        fonts = OxmlElement("w:rFonts")
        for a in ("w:ascii", "w:hAnsi", "w:cs"):
            fonts.set(qn(a), FONT)
        rpr.append(fonts)
        col = OxmlElement("w:color"); col.set(qn("w:val"), "0B4F9C"); rpr.append(col)
        u = OxmlElement("w:u"); u.set(qn("w:val"), "single"); rpr.append(u)
        sz = OxmlElement("w:sz"); sz.set(qn("w:val"), str(int(size * 2))); rpr.append(sz)
        r.append(rpr)
        t = OxmlElement("w:t"); t.text = text or url; t.set(qn("xml:space"), "preserve")
        r.append(t)
        h.append(r)
        p._p.append(h)

    # ------------------------------------------------------------ tables
    def table(self, title, header, rows, widths, size=8, align=None, note=None, link_cols=(), new_page=False):
        """IEEE table: 'TABLE I' + small-caps title above; grid lines; header shaded."""
        roman = ROMAN[self.tables]
        self.tables += 1
        cap = self.doc.add_paragraph()
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cap.paragraph_format.space_before = Pt(6)
        cap.paragraph_format.keep_with_next = True
        cap.paragraph_format.page_break_before = new_page
        r = cap.add_run(f"TABLE {roman}")
        _font(r, 8)
        cap2 = self.doc.add_paragraph()
        cap2.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cap2.paragraph_format.space_after = Pt(3)
        cap2.paragraph_format.keep_with_next = True
        r = cap2.add_run(title)
        _font(r, 8, smallcaps=True)

        t = self.doc.add_table(rows=1 + len(rows), cols=len(header))
        t.style = self.doc.styles["Table Grid"]
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = False
        tw = OxmlElement("w:tblLayout"); tw.set(qn("w:type"), "fixed")
        t._tbl.tblPr.append(tw)
        align = align or ["l"] * len(header)
        amap = {"l": WD_ALIGN_PARAGRAPH.LEFT, "c": WD_ALIGN_PARAGRAPH.CENTER, "r": WD_ALIGN_PARAGRAPH.RIGHT}
        for ri, row in enumerate([header] + rows):
            tr = t.rows[ri]
            if ri == 0:
                trpr = tr._tr.get_or_add_trPr()
                th = OxmlElement("w:tblHeader"); th.set(qn("w:val"), "true"); trpr.append(th)
            cant = OxmlElement("w:cantSplit"); cant.set(qn("w:val"), "true")
            tr._tr.get_or_add_trPr().append(cant)
            for ci, val in enumerate(row):
                c = tr.cells[ci]
                c.width = Inches(widths[ci])
                c.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
                p = c.paragraphs[0]
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER if ri == 0 else amap[align[ci]]
                p.paragraph_format.first_line_indent = Inches(0)
                if ri == 0:
                    shd = OxmlElement("w:shd")
                    shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), "E7EEF7")
                    c._tc.get_or_add_tcPr().append(shd)
                    rr = p.add_run(str(val)); _font(rr, size, bold=True)
                elif ci in link_cols and str(val).startswith("http"):
                    self.link(p, str(val), size=size)
                else:
                    self._rich(p, str(val), size=size)
        # caption + header + first rows always together; small tables kept whole on one page
        for tr in (t.rows[:-1] if len(rows) <= 14 else t.rows[:3]):
            for c in tr.cells:
                for q in c.paragraphs:
                    q.paragraph_format.keep_with_next = True
        # column widths in grid as well
        grid = t._tbl.tblGrid
        for gc, w in zip(grid.findall(qn("w:gridCol")), widths):
            gc.set(qn("w:w"), str(int(w * 1440)))
        if note:
            n = self.doc.add_paragraph()
            n.paragraph_format.space_before = Pt(2)
            self._rich(n, note, size=7.5)
        sp = self.doc.add_paragraph()
        sp.paragraph_format.space_after = Pt(4)
        return roman

    # ------------------------------------------------------------ figures
    def figure(self, path, caption, width):
        self.figs += 1
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.keep_with_next = True
        p.add_run().add_picture(str(path), width=Inches(width))
        c = self.doc.add_paragraph()
        c.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        c.paragraph_format.space_after = Pt(8)
        r = c.add_run(f"Fig. {self.figs}. ")
        _font(r, 8)
        self._rich(c, caption, size=8)
        return self.figs

    def page_break(self):
        self.doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    # ------------------------------------------------------------ references
    def references(self, urls):
        for k in self.ref_order:
            p = self.doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            pf = p.paragraph_format
            pf.left_indent, pf.first_line_indent = Inches(0.3), Inches(-0.3)
            pf.tab_stops.add_tab_stop(Inches(0.3))
            pf.space_after = Pt(2)
            r = p.add_run(f"[{self.num[k]}]\t"); _font(r, 8)
            for text, sty in self.ref_text[k]:
                r = p.add_run(text); _font(r, 8, italic=(sty == "i"))
            if k in urls:
                self.link(p, urls[k], text=urls[k].replace("https://doi.org/", ""), size=8)
                r = p.add_run(urls.get(k + "__tail", "")); _font(r, 8)

    def save(self, path):
        self.doc.save(path)
