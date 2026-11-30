from docx import Document
d=Document(r"report.docx")
for p in d.paragraphs:
    if p.style.name in ("Title","Heading 1","Heading 2") and p.text.strip():
        print(p.style.name, "|", p.text)
