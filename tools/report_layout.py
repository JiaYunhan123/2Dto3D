import json
from docx import Document
from docx.shared import Emu
d = Document(r"report.docx")
prefix = "\u4e2d\u6587\u7b80\u8ff0\uff1a"
s = d.sections[0]
out = {}
out["page_pt"] = [round(s.page_width.pt,1), round(s.page_height.pt,1)]
out["margins_pt"] = [round(s.top_margin.pt,1), round(s.bottom_margin.pt,1), round(s.left_margin.pt,1), round(s.right_margin.pt,1)]
out["inline"] = [(round(i.width.inches,2), round(i.height.inches,2)) for i in d.inline_shapes]
out["tables_rows"] = [len(t.rows) for t in d.tables]
out["styles"] = {}
for p in d.paragraphs:
    out["styles"][p.style.name] = out["styles"].get(p.style.name,0)+1
notes = [p.text for p in d.paragraphs if p.text.startswith(prefix)]
out["note_lens"] = [len(x) for x in notes]
out["note_total_chars"] = sum(len(x) for x in notes)
out["has_fffd"] = any("\ufffd" in p.text for p in d.paragraphs)
out["page_breaks"] = 0
for p in d.paragraphs:
    for r in p.runs:
        for br in r._element.findall(".//{http://schemas.openxmlformats.org/wordprocessingml/2006/main}br"):
            if br.get("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}type") == "page":
                out["page_breaks"] += 1
out["first_note_escaped"] = notes[0].encode("unicode_escape").decode("ascii") if notes else ""
print(json.dumps(out, ensure_ascii=True, indent=1))
