"""
Phishing URL Detection - full ML pipeline.

Dataset : "Phishing URL Detection Dataset" (Prakash Pugazhandhi, Kaggle, CC0),
          file balanced_dataset.csv
Models  : Logistic Regression, Random Forest, XGBoost, Deep Neural Network (scikit-learn MLP)
Outputs : results/*.json, results/*.csv, results/figures/*.png

Run:  .venv/Scripts/python.exe scripts/phishing_ml.py
"""
import json
import os
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.ensemble import RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPClassifier
from sklearn.metrics import (accuracy_score, confusion_matrix, f1_score,
                             precision_score, recall_score, roc_auc_score,
                             roc_curve)
from sklearn.model_selection import (GridSearchCV, StratifiedGroupKFold,
                                     StratifiedKFold, train_test_split)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

warnings.filterwarnings("ignore")

SEED = 42
np.random.seed(SEED)

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "balanced_dataset.csv"
OUT = ROOT / "results"
FIG = OUT / "figures"
FIG.mkdir(parents=True, exist_ok=True)

NUMERIC = ["url_length", "url_entropy", "slash_count", "query_length",
           "domain_length", "domain_entropy", "sub_domain", "digit_count",
           "special_char_count", "hyphen_count", "https_flag", "ip_flag",
           "at_flag", "keyword_flag"]
MODELS = ["Logistic Regression", "Random Forest", "XGBoost", "DNN"]
SHORT = {"Logistic Regression": "LR", "Random Forest": "RF", "XGBoost": "XGB", "DNN": "DNN"}
# Validated categorical palette (dataviz reference slots 1-4), fixed per model.
COLORS = {"Logistic Regression": "#257de0", "Random Forest": "#f47230",
          "XGBoost": "#00b894", "DNN": "#f2a600"}
TEXT, TEXT2, GRID = "#191919", "#666666", "#e6e6e6"

plt.rcParams.update({
    "font.family": "Times New Roman", "font.size": 10, "axes.edgecolor": TEXT2,
    "axes.labelcolor": TEXT, "xtick.color": TEXT2, "ytick.color": TEXT2,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True,
    "savefig.dpi": 300, "savefig.bbox": "tight", "legend.frameon": False,
})

R = {}  # everything that goes into the report
t0 = time.time()


def log(*a):
    print(f"[{time.time() - t0:7.1f}s]", *a, flush=True)


# ----------------------------------------------------------------- 1. Load
df = pd.read_csv(DATA)
if os.environ.get("SMOKE"):
    df = df.sample(20000, random_state=SEED)
    OUT = ROOT / "results_smoke"; FIG = OUT / "figures"; FIG.mkdir(parents=True, exist_ok=True)
R["raw"] = {
    "rows": int(len(df)), "cols": int(df.shape[1]),
    "label_counts": {str(k): int(v) for k, v in df["label"].value_counts().items()},
    "missing": {c: int(v) for c, v in df.isna().sum().items() if v},
    "duplicate_urls": int(df["url"].duplicated().sum()),
    "duplicate_rows": int(df.duplicated().sum()),
    "tld_missing_by_label": {str(k): int(v) for k, v in df.loc[df["tld"].isna(), "label"].value_counts().items()},
    "domain_missing_by_label": {str(k): int(v) for k, v in df.loc[df["domain"].isna(), "label"].value_counts().items()},
    "distinct_tld": int(df["tld"].nunique()),
    "distinct_domain": int(df["domain"].nunique()),
}
log("loaded", R["raw"])

# Class-wise descriptive statistics for every numeric feature
desc = df.groupby("label")[NUMERIC].mean().T
desc.columns = ["legit_mean", "phish_mean"]
R["class_means"] = desc.round(4).to_dict(orient="index")
R["https_by_label"] = {str(k): float(v) for k, v in df.groupby("label")["https_flag"].mean().items()}

# ----------------------------------------------------------------- 2. Clean
df = df.dropna(subset=["domain"]).copy()          # 4 rows without a domain
df["tld"] = df["tld"].fillna("unknown")
# Group key for the domain-grouped split: same website => same group
df["site"] = df["domain"].str.lower().str.replace(r"^www\d*\.", "", regex=True)
R["clean"] = {"rows": int(len(df)),
              "label_counts": {str(k): int(v) for k, v in df["label"].value_counts().items()},
              "sites": int(df["site"].nunique())}
log("cleaned", R["clean"])

y_all = df["label"].to_numpy()


def add_tld_freq(train, test):
    """Frequency-encode tld using training data only (no leakage)."""
    freq = train["tld"].value_counts(normalize=True)
    return (train["tld"].map(freq).fillna(0.0).to_numpy(),
            test["tld"].map(freq).fillna(0.0).to_numpy())


def matrices(train, test, drop=()):
    feats = [f for f in NUMERIC if f not in drop]
    Xtr, Xte = train[feats].to_numpy(float), test[feats].to_numpy(float)
    names = list(feats)
    if "tld" not in drop:
        a, b = add_tld_freq(train, test)
        Xtr, Xte = np.column_stack([Xtr, a]), np.column_stack([Xte, b])
        names.append("tld_freq")
    return Xtr, Xte, names


# ----------------------------------------------------------------- 3. Models
class DeepMLP:
    """Deep feed-forward network (multi-layer perceptron): 128-64-32 ReLU, Adam, L2, early stopping.
    Implemented with scikit-learn's MLPClassifier (TensorFlow is blocked by Windows Application Control
    on the experiment machine)."""

    def __init__(self, arch=(128, 64, 32), max_iter=60):
        self.arch, self.max_iter, self.history = arch, max_iter, None

    def fit(self, X, y):
        self.model = make_pipeline(StandardScaler(), MLPClassifier(
            hidden_layer_sizes=self.arch, activation="relu", solver="adam", alpha=1e-4,
            batch_size=512, learning_rate_init=1e-3, max_iter=self.max_iter, early_stopping=True,
            validation_fraction=0.1, n_iter_no_change=5, random_state=SEED))
        self.model.fit(X, y)
        mlp = self.model[-1]
        self.history = {"loss": [float(v) for v in mlp.loss_curve_],
                        "val_accuracy": [float(v) for v in mlp.validation_scores_],
                        "epochs": int(mlp.n_iter_)}
        return self

    def predict_proba(self, X):
        return self.model.predict_proba(X)


BEST = {}


def build(name):
    if name == "Logistic Regression":
        return make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, **BEST.get(name, {})))
    if name == "Random Forest":
        return RandomForestClassifier(n_estimators=300, n_jobs=-1, random_state=SEED, **BEST.get(name, {}))
    if name == "XGBoost":
        return XGBClassifier(n_estimators=400, tree_method="hist", n_jobs=-1, random_state=SEED,
                             eval_metric="logloss", **BEST.get(name, {}))
    return DeepMLP(arch=tuple(BEST.get("DNN", (128, 64, 32))))


def scores(y, p, thr=0.5):
    yhat = (p >= thr).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, yhat).ravel()
    return {"accuracy": accuracy_score(y, yhat), "precision": precision_score(y, yhat),
            "recall": recall_score(y, yhat), "f1": f1_score(y, yhat),
            "roc_auc": roc_auc_score(y, p), "tp": int(tp), "tn": int(tn), "fp": int(fp), "fn": int(fn),
            "fpr": fp / (fp + tn), "fnr": fn / (fn + tp)}


def fit_eval(name, Xtr, ytr, Xte, yte):
    t = time.time()
    m = build(name).fit(Xtr, ytr)
    fit_s = time.time() - t
    t = time.time()
    p = m.predict_proba(Xte)[:, 1]
    pred_s = time.time() - t
    s = scores(yte, p)
    s["train_seconds"], s["predict_ms_per_1k"] = fit_s, pred_s / len(yte) * 1000 * 1000  # ms per 1,000 URLs
    return m, p, s


# ----------------------------------------------------------------- 4. Random stratified split
train, test = train_test_split(df, test_size=0.20, stratify=y_all, random_state=SEED)
Xtr, Xte, FEATS = matrices(train, test)
ytr, yte = train["label"].to_numpy(), test["label"].to_numpy()
R["split"] = {"train": int(len(train)), "test": int(len(test)), "features": FEATS}
log("split", R["split"])

# ----------------------------------------------------------------- 5. Hyperparameter tuning (train only)
rng = np.random.RandomState(SEED)
sub = rng.choice(len(Xtr), min(60000, len(Xtr)), replace=False)  # stratified-enough subsample for grid search speed
cv3 = StratifiedKFold(3, shuffle=True, random_state=SEED)
grids = {
    "Logistic Regression": (make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)),
                            {"logisticregression__C": [0.01, 0.1, 1, 10]}),
    "Random Forest": (RandomForestClassifier(n_estimators=150, n_jobs=-1, random_state=SEED),
                      {"max_depth": [None, 20], "min_samples_leaf": [1, 3], "max_features": ["sqrt", 0.5]}),
    "XGBoost": (XGBClassifier(n_estimators=400, tree_method="hist", n_jobs=-1, random_state=SEED,
                              eval_metric="logloss"),
                {"max_depth": [6, 10], "learning_rate": [0.05, 0.1], "subsample": [0.8, 1.0]}),
}
R["tuning"] = {}
for name, (est, grid) in grids.items():
    gs = GridSearchCV(est, grid, cv=cv3, scoring="f1", n_jobs=1 if name != "Logistic Regression" else -1)
    gs.fit(Xtr[sub], ytr[sub])
    bp = {k.split("__")[-1]: v for k, v in gs.best_params_.items()}
    BEST[name] = bp
    R["tuning"][name] = {"grid": {k.split("__")[-1]: v for k, v in grid.items()},
                         "best": bp, "cv_f1": float(gs.best_score_)}
    log("tuned", name, bp, round(gs.best_score_, 4))
# DNN: compare two depths on the same subsample with 3-fold CV, keep the better one
dnn_grid = {(64, 32): None, (128, 64, 32): None}
for arch in dnn_grid:
    est = make_pipeline(StandardScaler(), MLPClassifier(hidden_layer_sizes=arch, batch_size=512, max_iter=60,
                        early_stopping=True, n_iter_no_change=5, random_state=SEED))
    from sklearn.model_selection import cross_val_score
    dnn_grid[arch] = float(cross_val_score(est, Xtr[sub], ytr[sub], cv=cv3, scoring="f1").mean())
    log("dnn arch", arch, round(dnn_grid[arch], 4))
BEST["DNN"] = max(dnn_grid, key=dnn_grid.get)
R["tuning"]["DNN"] = {"grid": {"hidden_layers": [list(a) for a in dnn_grid]},
                      "best": {"hidden_layers": list(max(dnn_grid, key=dnn_grid.get)), "activation": "relu",
                               "optimizer": "adam", "early_stopping": "patience 5 (10% validation)"},
                      "cv_f1": max(dnn_grid.values()), "scores": {str(list(k)): v for k, v in dnn_grid.items()}}

# ----------------------------------------------------------------- 6. Stratified 5-fold CV on training set
cv5 = StratifiedKFold(5, shuffle=True, random_state=SEED)
R["cv"] = {}
for name in MODELS:
    fold = []
    for k, (a, b) in enumerate(cv5.split(Xtr, ytr)):
        tr_df, va_df = train.iloc[a], train.iloc[b]
        A, B, _ = matrices(tr_df, va_df)
        _, _, s = fit_eval(name, A, ytr[a], B, ytr[b])
        fold.append(s)
    R["cv"][name] = {m: {"mean": float(np.mean([f[m] for f in fold])), "std": float(np.std([f[m] for f in fold]))}
                     for m in ["accuracy", "precision", "recall", "f1", "roc_auc"]}
    log("cv", name, {m: round(v["mean"], 4) for m, v in R["cv"][name].items()})

# ----------------------------------------------------------------- 7. Final test evaluation
R["test"], PROBS, FITTED = {}, {}, {}
for name in MODELS:
    m, p, s = fit_eval(name, Xtr, ytr, Xte, yte)
    R["test"][name], PROBS[name], FITTED[name] = s, p, m
    log("test", name, {k: round(v, 4) for k, v in s.items() if isinstance(v, float)})
R["dnn_history"] = FITTED["DNN"].history

# ----------------------------------------------------------------- 8. Feature importance
rf, xgb = FITTED["Random Forest"], FITTED["XGBoost"]
gain = xgb.get_booster().get_score(importance_type="gain")
gain = np.array([gain.get(f"f{i}", 0.0) for i in range(len(FEATS))])
psub = rng.choice(len(Xte), min(20000, len(Xte)), replace=False)
perm = permutation_importance(xgb, Xte[psub], yte[psub], scoring="accuracy", n_repeats=5,
                              random_state=SEED, n_jobs=1)
imp = pd.DataFrame({"feature": FEATS, "rf_impurity": rf.feature_importances_,
                    "xgb_gain": gain / gain.sum(), "perm_acc_drop": perm.importances_mean,
                    "perm_std": perm.importances_std}).sort_values("perm_acc_drop", ascending=False)
imp.to_csv(OUT / "feature_importance.csv", index=False)
R["importance"] = imp.round(5).to_dict(orient="records")
log("importance\n", imp.round(4).to_string(index=False))

# ----------------------------------------------------------------- 9. Ablations (random split)
R["ablation"] = {"no_tld": {}, "no_https": {}}
for key, drop in [("no_tld", ("tld",)), ("no_https", ("https_flag",))]:
    A, B, _ = matrices(train, test, drop=drop)
    for name in MODELS:
        _, _, s = fit_eval(name, A, ytr, B, yte)
        R["ablation"][key][name] = s
        log("ablation", key, name, round(s["accuracy"], 4), round(s["f1"], 4))

# ----------------------------------------------------------------- 10. Domain-grouped split
sgkf = StratifiedGroupKFold(5, shuffle=True, random_state=SEED)
gi_tr, gi_te = next(sgkf.split(df, y_all, groups=df["site"]))
gtrain, gtest = df.iloc[gi_tr], df.iloc[gi_te]
assert not set(gtrain["site"]) & set(gtest["site"])
A, B, _ = matrices(gtrain, gtest)
R["grouped"] = {"train": int(len(gtrain)), "test": int(len(gtest)),
                "test_phish_share": float(gtest["label"].mean()),
                "shared_sites_random_split": int(len(set(train["site"]) & set(test["site"]))),
                "test_rows_with_seen_site_random_split": int(test["site"].isin(set(train["site"])).sum()),
                "models": {}}
for name in MODELS:
    _, _, s = fit_eval(name, A, gtrain["label"].to_numpy(), B, gtest["label"].to_numpy())
    R["grouped"]["models"][name] = s
    log("grouped", name, round(s["accuracy"], 4), round(s["f1"], 4))

# save everything needed to redraw figures without retraining
np.savez(OUT / "test_probs.npz", y=yte, **{SHORT[n]: PROBS[n] for n in MODELS})
json.dump(R, open(OUT / "results.json", "w"), indent=1, default=float)

# ----------------------------------------------------------------- 11. Figures
def save(fig, name):
    fig.savefig(FIG / name)
    plt.close(fig)


MARK = {"Logistic Regression": "o", "Random Forest": "s", "XGBoost": "D", "DNN": "^"}


def dotplot(rows, getter, xlabel, fname):
    """Cleveland dot plot: one row per category, one marker per model (shape + colour)."""
    fig, ax = plt.subplots(figsize=(7.0, 0.55 * len(rows) + 1.0))
    yy = np.arange(len(rows))[::-1]
    off = {n: (1.5 - i) * 0.13 for i, n in enumerate(MODELS)}
    allv = []
    for name in MODELS:
        vals = [getter(name, r) for r in rows]
        allv += vals
        ax.scatter(vals, yy + off[name], s=46, marker=MARK[name], color=COLORS[name], label=name,
                   edgecolors="white", linewidths=1.2, zorder=3)
    for y in yy:
        ax.axhline(y, color=GRID, lw=0.8, zorder=1)
    lo = min(allv)
    ax.set_xlim(np.floor((lo - 0.01) * 50) / 50, 1.0)
    ax.set_yticks(yy, [r[0] for r in rows])
    ax.set_ylim(-0.6, len(rows) - 0.4)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel(xlabel)
    ax.legend(ncol=4, loc="lower center", bbox_to_anchor=(0.5, 1.0), fontsize=9, handletextpad=0.3)
    save(fig, fname)


# Fig R1 - dot plot: test metrics per model
mets = [("Accuracy", "accuracy"), ("Precision", "precision"), ("Recall", "recall"),
        ("F1-score", "f1"), ("ROC-AUC", "roc_auc")]
dotplot(mets, lambda n, r: R["test"][n][r[1]], f"Score on the test set ({len(yte):,} URLs)", "fig_r1_metrics.png")

# Fig R2 - ROC curves: full range + zoom on the top-left corner
fig, (ax, ax2) = plt.subplots(1, 2, figsize=(7.2, 3.3))
for name in MODELS:
    fpr, tpr, _ = roc_curve(yte, PROBS[name])
    ax.plot(fpr, tpr, lw=2, color=COLORS[name], label=f"{name} (AUC = {R['test'][name]['roc_auc']:.4f})")
    ax2.plot(fpr, tpr, lw=2, color=COLORS[name])
ax.plot([0, 1], [0, 1], ls="--", lw=1, color=TEXT2, label="Random guess")
ax.set_xlim(0, 1); ax.set_ylim(0, 1.005)
ax.set_title("(a) Full ROC curve", fontsize=10)
ax.legend(loc="lower right", fontsize=7.8)
ax2.set_xlim(0, 0.15); ax2.set_ylim(0.75, 1.0)
ax2.set_title("(b) Zoom: false positive rate 0–0.15", fontsize=10)
for a_ in (ax, ax2):
    a_.set_xlabel("False positive rate")
ax.set_ylabel("True positive rate")
fig.tight_layout(w_pad=2)
save(fig, "fig_r2_roc.png")

# Fig R3 - confusion matrices (sequential blue ramp)
from matplotlib.colors import LinearSegmentedColormap
blues = LinearSegmentedColormap.from_list("seq", ["#cce3fd", "#6aabf1", "#257de0", "#1757ac", "#0e3d7e"])
fig, axes = plt.subplots(1, 4, figsize=(7.2, 2.2))
for ax, name in zip(axes, MODELS):
    s = R["test"][name]
    cm = np.array([[s["tn"], s["fp"]], [s["fn"], s["tp"]]])
    ax.imshow(cm, cmap=blues, vmin=0, vmax=cm.sum() / 2)
    for (i, j), v in np.ndenumerate(cm):
        ax.text(j, i, f"{v:,}", ha="center", va="center", fontsize=8.5,
                color="white" if v > cm.sum() / 4 else TEXT)
    ax.set_xticks([0, 1], ["Legit", "Phish"], fontsize=8)
    ax.set_yticks([0, 1], ["Legit", "Phish"], fontsize=8)
    ax.set_title(name, fontsize=9)
    ax.grid(False)
    for sp in ax.spines.values():
        sp.set_visible(False)
axes[0].set_ylabel("Actual", fontsize=8.5)
for ax in axes:
    ax.set_xlabel("Predicted", fontsize=8.5)
fig.tight_layout(w_pad=0.6)
save(fig, "fig_r3_confusion.png")

# Fig R4 - feature importance: permutation (XGB) - single measure, single colour, sorted
top = imp.sort_values("perm_acc_drop")
fig, ax = plt.subplots(figsize=(6.2, 4.0))
ax.barh(top["feature"], top["perm_acc_drop"] * 100, xerr=top["perm_std"] * 100, color="#257de0",
        height=0.66, error_kw={"ecolor": TEXT2, "lw": 0.8, "capsize": 2})
for yv, (v, e) in enumerate(zip(top["perm_acc_drop"] * 100, top["perm_std"] * 100)):
    ax.text(max(v, 0) + e + 0.25, yv, f"{v:.2f}", va="center", fontsize=8, color=TEXT)
ax.set_xlabel("Drop in XGBoost test accuracy when feature is shuffled (percentage points)")
ax.grid(axis="y", visible=False)
ax.tick_params(axis="y", labelsize=8.5)
save(fig, "fig_r4_importance.png")

# Fig R5 - robustness: accuracy under four evaluation settings (dot plot)
settings = [("Random split (all features)", lambda n: R["test"][n]["accuracy"]),
            ("Without tld", lambda n: R["ablation"]["no_tld"][n]["accuracy"]),
            ("Without https_flag", lambda n: R["ablation"]["no_https"][n]["accuracy"]),
            ("Domain-grouped split", lambda n: R["grouped"]["models"][n]["accuracy"])]
dotplot(settings, lambda n, r: r[1](n), "Test accuracy", "fig_r5_robustness.png")

json.dump(R, open(OUT / "results.json", "w"), indent=1, default=float)
log("done")
