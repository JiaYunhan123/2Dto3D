from docx import Document
d = Document(r"report.docx")
prefix = "\u4e2d\u6587\u7b80\u8ff0\uff1a"
notes = [p for p in d.paragraphs if p.text.startswith(prefix)]
bad = []
for p in d.paragraphs:
    for r in p.runs:
        c = r.font.color.rgb
        if c is not None and str(c) != "000000":
            bad.append((p.text[:30], str(c)))
for t in d.tables:
    for row in t.rows:
        for cell in row.cells:
            for p in cell.paragraphs:
                for r in p.runs:
                    c = r.font.color.rgb
                    if c is not None and str(c) != "000000":
                        bad.append(("TABLE:" + p.text[:24], str(c)))
figs = [p.text for p in d.paragraphs if p.text.startswith("Figure ")]
print("paragraphs", len(d.paragraphs))
print("notes", len(notes))
print("tables", len(d.tables))
print("images", len(d.inline_shapes))
print("figures", len(figs))
print("bad_colours", len(bad), bad[:5])
print("first_notes", [p.text[:45] for p in notes[:3]])
print("last_notes", [p.text[:45] for p in notes[-3:]])
