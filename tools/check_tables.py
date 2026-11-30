from docx import Document
d=Document(r"report.docx")
for i,t in enumerate(d.tables):
    cells=[]
    for row in t.rows[:3]:
        cells.append([c.text.replace("\n"," ")[:32] for c in row.cells])
    print(i, "rows", len(t.rows), "cols", len(t.columns), cells)
