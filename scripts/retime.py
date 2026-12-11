"""Re-measure training/prediction time of the four final models on an otherwise idle machine
(the main run overlapped with other jobs, which inflated its timings). Scores are not changed."""
import json, time, sys
from pathlib import Path
sys.argv = [sys.argv[0]]
import numpy as np, pandas as pd
from sklearn.model_selection import train_test_split
ROOT = Path(__file__).resolve().parents[1]
src = (ROOT / "scripts" / "phishing_ml.py").read_text(encoding="utf8")
# reuse definitions (features, model builders) without running the experiment body
head = src[: src.index("# ----------------------------------------------------------------- 4. Random stratified split")]
g = {"__file__": str(ROOT / "scripts" / "phishing_ml.py"), "__name__": "retime"}
exec(compile(head, "phishing_ml_head", "exec"), g)
R = json.load(open(ROOT / "results" / "results.json"))
for n in g["MODELS"]:
    if n in R["tuning"]:
        g["BEST"][n] = R["tuning"][n]["best"] if n != "DNN" else tuple(R["tuning"]["DNN"]["best"]["hidden_layers"])
df = g["df"]
train, test = train_test_split(df, test_size=0.20, stratify=df["label"].to_numpy(), random_state=42)
Xtr, Xte, _ = g["matrices"](train, test)
ytr, yte = train["label"].to_numpy(), test["label"].to_numpy()
out = {}
for n in g["MODELS"]:
    m, p, s = g["fit_eval"](n, Xtr, ytr, Xte, yte)
    out[n] = {"train_seconds": s["train_seconds"], "predict_ms_per_1k": s["predict_ms_per_1k"], "accuracy_check": s["accuracy"]}
    print(n, out[n], flush=True)
json.dump(out, open(ROOT / "results" / "timing.json", "w"), indent=1)
