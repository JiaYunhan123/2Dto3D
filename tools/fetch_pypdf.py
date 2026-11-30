import urllib.request, zipfile, pathlib
url = "https://pypi.tuna.tsinghua.edu.cn/packages/9d/b5/36b52010264f40f35fcd469f62586c0d88753c16682f2e156c42347f884b/pypdf-7.2.0-py3-none-any.whl"
root = pathlib.Path(r"D:/Graphics Programming/2Dto3D/tools")
root.mkdir(parents=True, exist_ok=True)
whl = root / "pypdf.whl"
urllib.request.urlretrieve(url, whl)
libs = root / ".pylibs"
libs.mkdir(exist_ok=True)
with zipfile.ZipFile(whl) as z:
    z.extractall(libs)
print("OK", whl.stat().st_size, len(list(libs.iterdir())))
