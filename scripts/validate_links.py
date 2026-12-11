"""Extract every hyperlink from the final .docx and check that each one is live.

DOI links are checked through the doi.org handle API (responseCode 1 = registered and resolvable);
other links are fetched over HTTP and must return 200.
Usage: python validate_links.py "<file.docx>"
"""
import re
import sys
import zipfile

import requests

H = {"User-Agent": "link-check-script/1.0"}
z = zipfile.ZipFile(sys.argv[1])
rels = z.read("word/_rels/document.xml.rels").decode("utf8")
links = sorted(set(re.findall(r'Target="(https?://[^"]+)"\s+TargetMode="External"', rels)
                   + re.findall(r'TargetMode="External"\s+Target="(https?://[^"]+)"', rels)))
bad = 0
for url in links:
    if url.startswith("https://doi.org/"):
        doi = url[len("https://doi.org/"):]
        r = requests.get(f"https://doi.org/api/handles/{doi}", headers=H, timeout=30).json()
        target = next((v["data"]["value"] for v in r.get("values", []) if v["type"] == "URL"), "")
        ok = r.get("responseCode") == 1 and target
        print(f"{'OK ' if ok else 'BAD'}  {url}  ->  {target}")
    else:
        code = requests.get(url, headers=H, timeout=30, allow_redirects=True).status_code
        ok = code == 200
        print(f"{'OK ' if ok else 'BAD'}  {url}  (HTTP {code})")
    bad += not ok
print(f"\n{len(links)} unique links checked, {bad} failed")
sys.exit(1 if bad else 0)
