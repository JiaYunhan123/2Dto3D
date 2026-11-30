import docx, pathlib
src = r"C:/Users/涵/Downloads/Start2Dto3D.docx"
out = pathlib.Path(r"D:/Graphics Programming/2Dto3D/tools/start2d.txt")
d = docx.Document(src)
out.write_text("\n".join(p.text for p in d.paragraphs), encoding="utf-8")
print("PARAS", len(d.paragraphs), "BYTES", out.stat().st_size)
