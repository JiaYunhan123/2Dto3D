from docx import Document
d=Document(r"report.docx")
for name in ("Normal","Title","Heading 1","Heading 2","List Bullet"):
    st=d.styles[name]
    pf=st.paragraph_format
    print(name, "font", st.font.size.pt if st.font.size else None,
          "line", pf.line_spacing, "before", pf.space_before.pt if pf.space_before else None,
          "after", pf.space_after.pt if pf.space_after else None)
