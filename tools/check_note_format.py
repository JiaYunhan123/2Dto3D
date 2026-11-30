from docx import Document
from docx.oxml.ns import qn
d = Document(r"report.docx")
prefix = "\u4e2d\u6587\u7b80\u8ff0\uff1a"
n = [p for p in d.paragraphs if p.text.startswith(prefix)][0]
print("text", n.text.encode("unicode_escape").decode("ascii")[:120])
for r in n.runs:
    rf = r._element.rPr.rFonts if r._element.rPr is not None else None
    print("run", r.text.encode("unicode_escape").decode("ascii")[:30],
          "size", r.font.size.pt if r.font.size else None,
          "bold", r.bold,
          "colour", r.font.color.rgb,
          "eastAsia", rf.get(qn("w:eastAsia")) if rf is not None else None,
          "name", r.font.name)
print("space", n.paragraph_format.space_before.pt,
      n.paragraph_format.space_after.pt,
      "indent", n.paragraph_format.left_indent.cm)
