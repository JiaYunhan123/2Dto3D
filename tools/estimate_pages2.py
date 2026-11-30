import math, unicodedata
from docx import Document
from docx.oxml.ns import qn

d = Document(r"report.docx")
s = d.sections[0]
ML, MR = s.left_margin.pt, s.right_margin.pt
MT, MB = s.top_margin.pt, s.bottom_margin.pt
PAGE_H = s.page_height.pt - MT - MB
USABLE = s.page_width.pt - ML - MR

def parent_p(node):
    while node is not None and node.tag != qn("w:p"):
        node = node.getparent()
    return node

imgs_by_p = {}
for sh in d.inline_shapes:
    node = parent_p(sh._inline)
    imgs_by_p.setdefault(node, []).append(sh)

def style_size(p):
    sz = p.style.font.size.pt if (p.style is not None and p.style.font.size) else None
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
tot = 0.0
body_h = 0.0
note_h = 0.0
img_h_total = 0.0
for p in d.paragraphs:
    brs = p._p.findall(".//" + qn("w:br"))
    for br in brs:
        if br.get(qn("w:type")) == "page":
            pages += 1
            y = 0.0
    size = style_size(p)
    ind = p.paragraph_format.left_indent.pt if p.paragraph_format.left_indent else 0
    width = max(50, USABLE - ind)
    tw = text_width(p.text, size)
    lines = max(1, math.ceil(tw / width)) if p.text else 1
    line_h = size * 1.22
    img_h = max([sh.height.pt for sh in imgs_by_p.get(p._p, [])], default=0)
    img_h_total += img_h
    before = p.paragraph_format.space_before.pt if p.paragraph_format.space_before is not None else 0
    after = p.paragraph_format.space_after.pt if p.paragraph_format.space_after is not None else 0
    h = before + lines * line_h + img_h + after
    if p.text.startswith("\u4e2d\u6587\u7b80\u8ff0\uff1a"):
        note_h += h
    else:
        body_h += h
    tot += h
    if y + h > PAGE_H:
        pages += 1
        y = 0.0
    y += h

table_h = sum(len(t.rows) * 16 + 8 for t in d.tables)
tot += table_h
y += table_h
while y > PAGE_H:
    pages += 1
    y -= PAGE_H

print("pages_estimate", pages)
print("total_h", round(tot,1), "body_h", round(body_h,1), "note_h", round(note_h,1), "img_h", round(img_h_total,1), "table_h", table_h)
print("content_pages", round(tot / PAGE_H, 2))
