import math, unicodedata
from docx import Document
from docx.oxml.ns import qn

d = Document(r"report.docx")
s = d.sections[0]
ML, MR = s.left_margin.pt, s.right_margin.pt
MT, MB = s.top_margin.pt, s.bottom_margin.pt
PAGE_H = s.page_height.pt - MT - MB
USABLE = s.page_width.pt - ML - MR

def style_size(p):
    sz = None
    if p.style is not None and p.style.font.size:
        sz = p.style.font.size.pt
    for r in p.runs:
        if r.font.size:
            sz = max(sz or 0, r.font.size.pt)
    return sz or 10.5

def text_width(text, size):
    w = 0.0
    for ch in text:
        if ch == " ":
            w += size * 0.28
        elif unicodedata.east_asian_width(ch) in ("W", "F"):
            w += size
        else:
            w += size * 0.52
    return w

y = 0.0
pages = 1
blocks = 0
for p in d.paragraphs:
    if p._p.findall(".//" + qn("w:br")):
        for br in p._p.findall(".//" + qn("w:br")):
            if br.get(qn("w:type")) == "page":
                pages += 1
                y = 0.0
    size = style_size(p)
    ind = p.paragraph_format.left_indent.pt if p.paragraph_format.left_indent else 0
    width = max(50, USABLE - ind)
    tw = text_width(p.text, size)
    lines = max(1, math.ceil(tw / width)) if p.text else 1
    line_h = size * 1.22
    imgs = [sh for sh in d.inline_shapes if sh._inline.getparent() is p._p]
    img_h = max([sh.height.pt for sh in imgs], default=0)
    before = p.paragraph_format.space_before.pt if p.paragraph_format.space_before is not None else 0
    after = p.paragraph_format.space_after.pt if p.paragraph_format.space_after is not None else 0
    h = before + lines * line_h + img_h + after
    if y + h > PAGE_H:
        pages += 1
        y = 0.0
    y += h
    blocks += 1

# crude table contribution
table_h = sum(len(t.rows) * 16 + 8 for t in d.tables)
y += table_h
while y > PAGE_H:
    pages += 1
    y -= PAGE_H

print("paragraphs", blocks, "pages_estimate", pages)
print("text_height_pt", round(y,1), "page_height_pt", round(PAGE_H,1))
print("table_height_pt", table_h)
