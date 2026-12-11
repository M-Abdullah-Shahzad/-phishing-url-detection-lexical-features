"""Verify every DOI resolves (doi.org handle API) and pull Crossref metadata for IEEE references."""
import json, sys, requests
DOIS = """10.1038/s41598-026-51981-2
10.1038/s41598-026-63981-3
10.1038/s41598-026-60046-3
10.1038/s41598-025-34790-x
10.1109/ACCESS.2026.3687862
10.1038/s41598-024-74725-6
10.1038/s41598-026-46481-2
10.1109/ACCESS.2025.3626819
10.1038/s41598-025-31447-7
10.1109/ACCESS.2025.3601387
10.1038/s41598-025-27984-w
10.1038/s41598-025-26653-2
10.1109/ACCESS.2025.3630334
10.1109/ACCESS.2025.3614126
10.1109/ACCESS.2025.3605302
10.1109/ACCESS.2024.3516754
10.1109/ACCESS.2026.3672690
10.1109/ACCESS.2025.3610961
10.1109/ACCESS.2024.3412331
10.1109/ACCESS.2024.3409049
10.1109/ACCESS.2025.3561237
10.1109/ACCESS.2024.3387437
10.1109/ACCESS.2025.3591843
10.1109/ACCESS.2025.3629370
10.1038/s41598-025-91148-z""".split()
H = {"User-Agent": "doi-check-script/1.0"}
out = []
for d in DOIS:
    r = {"doi": d}
    try:
        h = requests.get(f"https://doi.org/api/handles/{d}", headers=H, timeout=30).json()
        r["handle_code"] = h.get("responseCode")
        r["resolves_to"] = next((v["data"]["value"] for v in h.get("values", []) if v["type"] == "URL"), None)
    except Exception as e:
        r["handle_err"] = str(e)
    try:
        m = requests.get(f"https://api.crossref.org/works/{d}", headers=H, timeout=30)
        r["crossref_status"] = m.status_code
        if m.ok:
            w = m.json()["message"]
            r["title"] = (w.get("title") or [""])[0]
            r["authors"] = [f'{a.get("given","")} {a.get("family","")}'.strip() for a in w.get("author", [])]
            r["journal"] = (w.get("container-title") or [""])[0]
            r["volume"] = w.get("volume"); r["issue"] = w.get("issue"); r["page"] = w.get("page")
            r["article_number"] = w.get("article-number")
            for k in ("published-print", "published-online", "issued"):
                if w.get(k): r[k] = w[k]["date-parts"][0]
    except Exception as e:
        r["crossref_err"] = str(e)
    out.append(r)
    print(d, r.get("handle_code"), r.get("crossref_status"), "|", r.get("title", "")[:70], "|", r.get("volume"), r.get("page"), r.get("article_number"), r.get("issued"), file=sys.stderr)
json.dump(out, open(sys.argv[1], "w", encoding="utf8"), indent=1, ensure_ascii=False)
