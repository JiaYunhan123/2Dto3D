import json, urllib.request, zipfile, os, sys, glob
url = "https://pypi.org/pypi/pygame/2.6.1/json"
data = json.load(urllib.request.urlopen(url, timeout=60))
urls = [u["url"] for u in data["urls"] if u["filename"].endswith("cp312-cp312-win_amd64.whl")]
print(urls)
if not urls:
    print("NO WHEEL")
    sys.exit(1)
os.makedirs("vendor", exist_ok=True)
wheel = "vendor/pygame-2.6.1-cp312-cp312-win_amd64.whl"
urllib.request.urlretrieve(urls[0], wheel)
print("downloaded", os.path.getsize(wheel))
with zipfile.ZipFile(wheel) as z:
    z.extractall("vendor")
print("extracted")
