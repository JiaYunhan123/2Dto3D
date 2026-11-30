import os, docx
p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "report.docx")
d = docx.Document(p)
text = "\n".join(x.text for x in d.paragraphs)
print("bytes", os.path.getsize(p))
print("paras", len(d.paragraphs), "tables", len(d.tables), "images", len(d.inline_shapes))
print("figures", sum(1 for x in d.paragraphs if x.text.startswith("Figure ")))
for s in ["21 x 13", "31.0 FPS", "19.8 FPS", "71.3", "navy marble", "medallions", "26.8 FPS", "384 x 240", "17 x 11", "20.7 FPS", "capped"]:
    print(repr(s), text.count(s))
for idx, t in enumerate(d.tables):
    print("TABLE", idx)
    for row in t.rows:
        print(" | ".join(c.text for c in row.cells))
