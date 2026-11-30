import re, zipfile, collections
z = zipfile.ZipFile(r"report.docx")
xml = z.read("word/document.xml").decode("utf-8")
colors = collections.Counter(re.findall(r'w:color w:val="([0-9A-Fa-f]+)"', xml))
fills = collections.Counter(re.findall(r'w:fill="([0-9A-Fa-f]+)"', xml))
print("text_colors", dict(colors))
print("fills", dict(fills))
print("theme_colors", sorted(set(re.findall(r'w:themeColor="([^"]+)"', xml))))
