"""IEEE-format reference entries built from Crossref metadata (results/doi_check.json)."""
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

KEY_BY_DOI = {
    "10.1038/s41598-026-51981-2": "almomani", "10.1038/s41598-026-63981-3": "asiri",
    "10.1038/s41598-026-60046-3": "chaudhuri", "10.1038/s41598-025-34790-x": "chen",
    "10.1109/ACCESS.2026.3687862": "dam", "10.1038/s41598-024-74725-6": "ghalechyan",
    "10.1038/s41598-026-46481-2": "gobinath", "10.1109/ACCESS.2025.3626819": "goenka",
    "10.1038/s41598-025-31447-7": "jain", "10.1109/ACCESS.2025.3601387": "kailas",
    "10.1038/s41598-025-27984-w": "kehkashan", "10.1038/s41598-025-26653-2": "kibriya",
    "10.1109/ACCESS.2025.3630334": "kustiawanA", "10.1109/ACCESS.2025.3614126": "kustiawanB",
    "10.1109/ACCESS.2025.3605302": "lee", "10.1109/ACCESS.2024.3516754": "li",
    "10.1109/ACCESS.2026.3672690": "misiek", "10.1109/ACCESS.2025.3610961": "naseeb",
    "10.1109/ACCESS.2024.3412331": "rafsanjani", "10.1109/ACCESS.2024.3409049": "remya",
    "10.1109/ACCESS.2025.3561237": "setu", "10.1109/ACCESS.2024.3387437": "skula",
    "10.1109/ACCESS.2025.3591843": "wei", "10.1109/ACCESS.2025.3629370": "zan",
    "10.1038/s41598-025-91148-z": "zhou",
}
# Short author labels used in tables (as in the original assignment)
SHORT = {
    "almomani": "Almomani et al.", "asiri": "Asiri & Alasmari", "chaudhuri": "Chaudhuri & Mohankumar",
    "chen": "Chen & Meng", "dam": "Dam et al.", "ghalechyan": "Ghalechyan et al.",
    "gobinath": "Gobinath & Manikandan", "goenka": "Goenka et al.", "jain": "Jain et al.",
    "kailas": "Kailas & Roopalakshmi", "kehkashan": "Kehkashan et al.", "kibriya": "Kibriya et al.",
    "kustiawanA": "Kustiawan & Ghauth (a)", "kustiawanB": "Kustiawan & Ghauth (b)", "lee": "Lee & Kwon",
    "li": "Li et al.", "misiek": "Misiek & Hyla", "naseeb": "Naseeb et al.", "rafsanjani": "Rafsanjani et al.",
    "remya": "Remya et al.", "setu": "Setu et al.", "skula": "Skula & Kvet", "wei": "Wei et al.",
    "zan": "Zan et al.", "zhou": "Zhou et al.", "dataset": "Pugazhandhi (Kaggle)",
}
# Crossref "family" for single-name authors stored only as given name
NAME_FIX = {"Mohankumar B": "B. Mohankumar"}
SCI_REP_YEAR = {"14": 2024, "15": 2025, "16": 2026}
DATASET_URL = "https://www.kaggle.com/datasets/prakashpugazhandhi/phishing-url-detection-dataset"


def initials(full):
    if full in NAME_FIX:
        return NAME_FIX[full]
    parts = full.split()
    family, given = parts[-1], parts[:-1]
    ini = []
    for g in given:
        if "-" in g:
            ini.append("-".join(x[0] + "." for x in g.split("-") if x))
        elif g.endswith(".") and len(g) <= 3:
            ini.append(g)
        else:
            ini.append(g[0] + ".")
    return " ".join(ini + [family])


def author_list(names):
    names = [initials(n) for n in names]
    if len(names) > 6:  # IEEE: more than six authors -> first author et al.
        return names[0] + " et al."
    if len(names) == 1:
        return names[0]
    if len(names) == 2:
        return f"{names[0]} and {names[1]}"
    return ", ".join(names[:-1]) + ", and " + names[-1]


def clean_title(t):
    t = html.unescape(t)
    t = t.replace("�", "–")
    t = re.sub(r"^–Think Before You Click––", "“Think Before You Click”—", t)
    return t


def load():
    meta = json.load(open(ROOT / "results" / "doi_check.json", encoding="utf8"))
    refs, urls, info = {}, {}, {}
    for m in meta:
        k = KEY_BY_DOI[m["doi"]]
        title = clean_title(m["title"])
        if k == "kailas":
            title = "‘Think before you click’—Malicious URL detection in cybersecurity: A systematic review and research roadmap"
        if m["journal"] == "Scientific Reports":
            year = SCI_REP_YEAR[m["volume"]]
            runs = [(f"{author_list(m['authors'])}, “{title},” ", ""), ("Sci. Rep.", "i"),
                    (f", vol. {m['volume']}, Art. no. {m['article_number']}, {year}, doi: ", "")]
        else:
            year = m["issued"][0]
            pages = m["page"].replace("-", "–")
            runs = [(f"{author_list(m['authors'])}, “{title},” ", ""), ("IEEE Access", "i"),
                    (f", vol. {m['volume']}, pp. {pages}, {year}, doi: ", "")]
        refs[k] = runs
        urls[k] = f"https://doi.org/{m['doi']}"
        urls[k + "__tail"] = "."
        info[k] = {"doi": m["doi"], "year": year, "journal": "Sci. Rep." if m["journal"] == "Scientific Reports" else "IEEE Access",
                   "volume": m["volume"], "resolves_to": m["resolves_to"], "handle_code": m["handle_code"],
                   "crossref": m["crossref_status"], "title": title}
    refs["dataset"] = [("P. Pugazhandhi, “Phishing URL detection dataset: 242K URLs with engineered features for "
                        "phishing detection,” Kaggle, ver. 1, Apr. 2026. [Online]. Available: ", "")]
    urls["dataset"] = DATASET_URL
    urls["dataset__tail"] = ". Accessed: Dec. 5, 2026."
    return refs, urls, info
