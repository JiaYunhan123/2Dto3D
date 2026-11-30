from docx import Document
d=Document(r"report.docx")
prefix="\u4e2d\u6587\u7b80\u8ff0\uff1a"
ps=d.paragraphs
for i,p in enumerate(ps):
    t=p.text.strip()
    if not t or t.startswith(prefix): continue
    if p.style.name.startswith("Heading") or p.style.name=="Title": continue
    if t.startswith("Figure ") or t.startswith("Table "): continue
    nxt=ps[i+1].text if i+1<len(ps) else ""
    if not nxt.startswith(prefix):
        print(i, p.style.name, len(t), t[:120].encode("ascii","replace").decode("ascii"))
