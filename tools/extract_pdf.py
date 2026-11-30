import sys, pathlib
sys.path.insert(0, r"D:/Graphics Programming/2Dto3D/tools/.pylibs")
from pypdf import PdfReader
src = pathlib.Path(r"C:/Users/涵/Downloads/Worms_Garden_Adventure_3D_Student_Project_Handbook_GEIAL31L-B2a.pdf")
out = pathlib.Path(r"D:/Graphics Programming/2Dto3D/tools/handbook.txt")
reader = PdfReader(str(src))
chunks = []
for i, page in enumerate(reader.pages, 1):
    chunks.append(f"\n===== PAGE {i} =====\n" + (page.extract_text() or ""))
out.write_text("\n".join(chunks), encoding="utf-8")
print("PAGES", len(reader.pages), "BYTES", out.stat().st_size)
