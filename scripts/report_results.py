"""Methodology, Results, Discussion, Decision and Conclusion sections of the IEEE report."""
from pathlib import Path

from docx.enum.text import WD_TAB_ALIGNMENT
from docx.shared import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
MODELS = ["Logistic Regression", "Random Forest", "XGBoost", "DNN"]


def pct(x):
    return f"{x * 100:.2f}%"


def results_sections(P, R, FIG, FULLW, COLW, ORDER):
    import json
    tf = ROOT / "results" / "timing.json"
    if tf.exists() and FIG.parent.name == "results":
        for m, t in json.load(open(tf)).items():
            R["test"][m]["train_seconds"] = t["train_seconds"]
            R["test"][m]["predict_ms_per_1k"] = t["predict_ms_per_1k"]
    T, CV, IMP = R["test"], R["cv"], R["importance"]
    AB, GR, TU = R["ablation"], R["grouped"], R["tuning"]
    best = max(MODELS, key=lambda m: T[m]["f1"])
    second = sorted(MODELS, key=lambda m: T[m]["f1"])[-2]
    worst = min(MODELS, key=lambda m: T[m]["f1"])
    drop_https = {m: T[m]["accuracy"] - AB["no_https"][m]["accuracy"] for m in MODELS}
    drop_tld = {m: T[m]["accuracy"] - AB["no_tld"][m]["accuracy"] for m in MODELS}
    drop_grp = {m: T[m]["accuracy"] - GR["models"][m]["accuracy"] for m in MODELS}
    top = IMP[:5]
    dnn_layers = "–".join(str(x) for x in TU["DNN"]["best"]["hidden_layers"])

    # ================================================================== XI. Methodology
    P.h1_("Methodology")
    P.h2_("Overview")
    P.para("Fig. 1 shows the complete methodology. The dataset was downloaded, checked and cleaned; the text "
           "identifiers were removed and the top-level domain was encoded; the data were split in two ways (a "
           "stratified random split and a domain-grouped split); four models were tuned and trained on the "
           "training data only; and the models were evaluated, analysed for feature importance and tested for "
           "robustness before the final model was chosen. The diagram was written in Mermaid and rendered to an "
           "image.")
    P.one_column()
    P.figure(ROOT / "diagrams" / "methodology.png",
             "Methodology of the study: from dataset acquisition through pre-processing, two splitting strategies, "
             "tuning and training of four models, evaluation, feature analysis, robustness checks and the final "
             "decision.", width=4.7)
    P.two_columns()

    P.h2_("Techniques Used")
    P.para("Supervised binary classification was applied to the lexical features. Table VI lists the four models, "
           "their role in the comparison and the hyperparameters selected by tuning.")
    P.one_column()
    hp = {
        "Logistic Regression": f"C = {TU['Logistic Regression']['best']['C']}, L2 penalty, standardised inputs",
        "Random Forest": "300 trees, " + ", ".join(f"{k} = {v}" for k, v in TU["Random Forest"]["best"].items()),
        "XGBoost": "400 trees, " + ", ".join(f"{k} = {v}" for k, v in TU["XGBoost"]["best"].items()),
        "DNN": f"hidden layers {dnn_layers} (ReLU), Adam, batch 512, L2 = 1e-4, early stopping (patience 5)",
    }
    P.table("Models, Their Role and Selected Hyperparameters",
            ["Model", "Type", "Role in this study", "Selected hyperparameters"],
            [["Logistic Regression", "Linear classical model", "Baseline for comparison", hp["Logistic Regression"]],
             ["Random Forest", "Bagging tree ensemble", "Strong tabular model with feature importance", hp["Random Forest"]],
             ["XGBoost", "Gradient-boosting tree ensemble", "High-performance model for structured data", hp["XGBoost"]],
             ["Deep Neural Network (MLP)", "Deep learning", "Learns non-linear feature interactions", hp["DNN"]]],
            [1.45, 1.4, 1.85, 2.55], size=7.5)
    P.two_columns()

    P.h2_("Why These Techniques Were Used")
    P.items([
        "The task is to predict one of two classes (phishing or legitimate) from a URL, which is a binary "
        "classification problem.",
        "The data are structured tabular data: every feature is computed from the URL text.",
        "Tree ensembles such as Random Forest and XGBoost handle mixed numeric and binary features, need no "
        "scaling and give feature-importance scores. XGBoost has been used for URL phishing detection with "
        "cross-dataset validation [@misiek], and tuned ensembles have been used in other studies [@jain].",
        "Neural networks have been studied for phishing URLs [@ghalechyan; @remya], so a deep model was included "
        "for comparison.",
        "Logistic Regression gives a simple baseline, so that the gain from more complex models can be measured.",
        "Because the classes are exactly balanced, accuracy is a fair metric and no resampling is required.",
        "Lexical features need no page content, WHOIS records or network traffic, so the detector stays light "
        "and fast.",
    ], style="bullet")

    P.h2_("Pre-processing and Training Procedure")
    cl = R["clean"]
    P.items([
        f"**Data loading:** `balanced_dataset.csv` was loaded and its shape ({R['raw']['rows']:,} × "
        f"{R['raw']['cols']}), data types and class counts were checked against the dataset description. No "
        "duplicate URLs or duplicate rows were found.",
        "**Cleaning:** the four rows with a missing `domain` (all phishing) were removed, leaving "
        f"{cl['rows']:,} URLs ({cl['label_counts']['1']:,} phishing and {cl['label_counts']['0']:,} legitimate). "
        "Missing `tld` values were filled with the category “unknown”. Because all of them are phishing "
        "URLs, the models were also evaluated without `tld` to make sure missingness was not used as a shortcut.",
        "**Feature preparation:** the text columns `url` and `domain` were removed from the model input. `tld` was "
        "frequency-encoded, with the frequencies computed on the training data only, giving 15 input features "
        "(14 numeric features plus `tld_freq`).",
        "**Scaling:** features were standardised (zero mean, unit variance) for Logistic Regression and the "
        "neural network, with the scaler fitted inside each training fold. Tree models used the raw values.",
        f"**Splitting:** a stratified 80/20 split gave {R['split']['train']:,} training and "
        f"{R['split']['test']:,} test URLs with the 50/50 class ratio preserved. A second, domain-grouped split was "
        "made with `StratifiedGroupKFold`, using the website (the domain without a leading “www.”) as the "
        f"group: {cl['sites']:,} websites were assigned so that no website appears in both training "
        f"({GR['train']:,} URLs) and testing ({GR['test']:,} URLs).",
        "**Tuning:** hyperparameters were selected with `GridSearchCV` (3-fold stratified cross-validation, "
        "F1-score) on a 60,000-URL random subsample of the training set only. The grids were C ∈ {0.01, 0.1, "
        "1, 10} for Logistic Regression; max_depth ∈ {None, 20}, min_samples_leaf ∈ {1, 3} and "
        "max_features ∈ {sqrt, 0.5} for Random Forest; max_depth ∈ {6, 10}, learning_rate ∈ "
        "{0.05, 0.1} and subsample ∈ {0.8, 1.0} for XGBoost; and two network depths (64–32 and "
        "128–64–32) for the neural network.",
        "**Validation:** each tuned model was evaluated with stratified 5-fold cross-validation on the training "
        "set to check that the results are stable.",
        "**Testing:** each model was retrained on the full training set and evaluated once on the untouched test "
        "set.",
        "**Interpretation and robustness:** feature importance was measured with Random Forest impurity "
        "importance, XGBoost gain and permutation importance on 20,000 test URLs. The models were then retrained "
        "without `tld` and without `https_flag`, and on the domain-grouped split.",
    ])

    P.h2_("Evaluation Metrics")
    P.para("The models were compared using accuracy, precision, recall, F1-score, ROC-AUC and the confusion "
           "matrix. TP, TN, FP and FN denote true positives, true negatives, false positives and false negatives, "
           "with phishing as the positive class:", after=3)
    for f, n in [("Accuracy = (TP + TN) / (TP + TN + FP + FN)", 1), ("Precision = TP / (TP + FP)", 2),
                 ("Recall = TP / (TP + FN)", 3), ("F1 = 2 × Precision × Recall / (Precision + Recall)", 4)]:
        p = P.doc.add_paragraph()
        p.paragraph_format.tab_stops.add_tab_stop(Inches(COLW * 0.5), WD_TAB_ALIGNMENT.CENTER)
        p.paragraph_format.tab_stops.add_tab_stop(Inches(COLW * 0.99), WD_TAB_ALIGNMENT.RIGHT)
        p.paragraph_format.space_after = Pt(2)
        P._rich(p, f"\t*{f}*\t({n})", size=9.5)
    P.para("ROC-AUC is the area under the receiver operating characteristic curve, which plots the true positive "
           "rate against the false positive rate as the decision threshold moves from 0 to 1. It equals the "
           "probability that a randomly chosen phishing URL receives a higher score than a randomly chosen "
           "legitimate URL; 0.5 is random guessing and 1.0 is perfect separation.", before=3)

    P.h2_("Tools and Environment")
    P.para("All experiments were implemented in Python 3.13 with pandas and NumPy for data handling, "
           "scikit-learn 1.9 for pre-processing, Logistic Regression, Random Forest, the neural network "
           "(`MLPClassifier`) and evaluation, XGBoost 3.4 for gradient boosting, and Matplotlib for the figures. "
           "TensorFlow/Keras was planned for the neural network, but Windows Application Control on the experiment "
           "machine blocked its native library; the equivalent multi-layer perceptron was therefore built with "
           "scikit-learn. A fixed random seed (42) was used throughout so that the results can be reproduced. The "
           "experiments ran on a 6-core CPU without a GPU.")

    P.h2_("Project Phases")
    P.para("The work was carried out in six phases, all of which are completed in this report:", after=1)
    P.items([
        "**Literature review and reference verification:** verified references, related work and comparison "
        "tables (Sections VI–IX).",
        "**Dataset exploration:** statistics of the features and classes (Section V).",
        "**Pre-processing:** a clean, encoded and scaled feature matrix with random and domain-grouped splits.",
        "**Model training and tuning:** four trained and tuned models (Table VI).",
        "**Evaluation and comparison:** metric tables, confusion matrices and ROC curves (Section XII).",
        "**Feature analysis and reporting:** feature-importance ranking, https_flag and tld ablations, "
        "domain-grouped evaluation and this report.",
    ])

    # ================================================================== XII. Results
    P.h1_("Results")
    P.h2_("Overall Test Performance (RQ2, RQ3)")
    bt = T[best]
    P.para(f"Table VII and Fig. 2 report the performance of the four models on the untouched test set of "
           f"{R['split']['test']:,} URLs. {best} achieved the best result on every threshold-based metric, with an "
           f"accuracy of {pct(bt['accuracy'])}, a precision of {bt['precision']:.4f}, a recall of "
           f"{bt['recall']:.4f}, an F1-score of {bt['f1']:.4f} and a ROC-AUC of {bt['roc_auc']:.4f}. "
           f"{second} was a close second (accuracy {pct(T[second]['accuracy'])}), and the neural network reached "
           f"{pct(T['DNN']['accuracy'])}. The linear baseline was clearly weaker at {pct(T[worst]['accuracy'])}, "
           f"which shows that the relationship between lexical features and the label is strongly non-linear. "
           f"Even so, all four models detect phishing from the URL text alone with an accuracy above "
           f"{int(min(T[m]['accuracy'] for m in MODELS) * 100)}%.")
    P.one_column()
    rows = []
    for m in MODELS:
        s = T[m]
        rows.append([m, f"{s['accuracy']:.4f}", f"{s['precision']:.4f}", f"{s['recall']:.4f}", f"{s['f1']:.4f}",
                     f"{s['roc_auc']:.4f}", f"{s['train_seconds']:.1f}", f"{s['predict_ms_per_1k']:.1f}"])
    P.table("Performance of the Four Models on the Test Set (Stratified Random Split)",
            ["Model", "Accuracy", "Precision", "Recall", "F1-score", "ROC-AUC", "Training time (s)",
             "Prediction time (ms / 1,000 URLs)"],
            rows, [1.5, 0.75, 0.75, 0.75, 0.75, 0.75, 0.9, 1.1], align=["l"] + ["c"] * 7,
            note=f"Best value in each metric: {best}. Times measured on a 6-core CPU; the DNN time includes "
                 "early-stopping validation.")
    P.figure(FIG / "fig_r1_metrics.png",
             "Test-set scores of the four models for each metric. Each marker is one model; the horizontal axis "
             "starts above zero so that the small differences between the tree models are visible (exact values "
             "in Table VII).", width=5.6)
    P.two_columns()

    P.h2_("Cross-Validation Stability")
    P.para("Table VIII gives the mean and standard deviation of each metric over stratified 5-fold "
           "cross-validation on the training set. The standard deviations are very small (at most "
           f"{max(CV[m][k]['std'] for m in MODELS for k in CV[m]) * 100:.2f} percentage points), so the "
           "results do not depend on a lucky split, and the cross-validated means agree closely with the test-set "
           "scores in Table VII, which indicates that the models did not overfit the training data.")
    P.one_column()
    rows = [[m] + [f"{CV[m][k]['mean']:.4f} ± {CV[m][k]['std']:.4f}" for k in
                   ["accuracy", "precision", "recall", "f1", "roc_auc"]] for m in MODELS]
    P.table("Stratified 5-Fold Cross-Validation Results on the Training Set (Mean ± Standard Deviation)",
            ["Model", "Accuracy", "Precision", "Recall", "F1-score", "ROC-AUC"],
            rows, [1.5, 1.15, 1.15, 1.15, 1.15, 1.15], align=["l"] + ["c"] * 5)
    P.two_columns()

    P.h2_("Error Analysis: Confusion Matrices and ROC Curves")
    P.para(f"Table IX and Fig. 3 break the test predictions down into the four outcomes. For {best}, "
           f"{T[best]['fp']:,} legitimate URLs were wrongly flagged (false positive rate {pct(T[best]['fpr'])}) and "
           f"{T[best]['fn']:,} phishing URLs were missed (false negative rate {pct(T[best]['fnr'])}). All models "
           "make more false negatives than false positives, so the main remaining risk is phishing URLs that look "
           "lexically normal. The ROC curves in Fig. 4 confirm the ranking: the curves of the three non-linear "
           "models rise steeply towards the top-left corner, and the zoomed panel shows that "
           f"{best} keeps the highest true positive rate at low false positive rates.")
    P.one_column()
    rows = [[m, f"{T[m]['tn']:,}", f"{T[m]['fp']:,}", f"{T[m]['fn']:,}", f"{T[m]['tp']:,}",
             pct(T[m]["fpr"]), pct(T[m]["fnr"])] for m in MODELS]
    P.table("Confusion-Matrix Counts and Error Rates on the Test Set",
            ["Model", "TN", "FP", "FN", "TP", "False positive rate", "False negative rate"],
            rows, [1.6, 0.85, 0.85, 0.85, 0.85, 1.1, 1.1], align=["l"] + ["c"] * 6,
            note="TN/TP: legitimate/phishing URLs classified correctly; FP: legitimate URL flagged as phishing; "
                 "FN: phishing URL missed.")
    P.figure(FIG / "fig_r3_confusion.png",
             "Confusion matrices of the four models on the test set (rows: actual class, columns: predicted "
             "class). Darker cells hold more URLs.", width=6.6)
    P.figure(FIG / "fig_r2_roc.png",
             "ROC curves of the four models on the test set: (a) the full curve with the AUC of each model; "
             "(b) zoom on false positive rates up to 0.15, where the models differ most.", width=6.4)
    P.two_columns()

    P.h2_("Feature Importance (RQ1)")
    names = ", ".join(f"`{r['feature']}`" for r in top)
    P.para(f"Table X ranks the features by permutation importance, i.e., the drop in XGBoost test "
           f"accuracy when the values of one feature are randomly shuffled, alongside Random Forest impurity "
           f"importance and XGBoost gain. The five most important features are {names}. Shuffling `{top[0]['feature']}` "
           f"alone lowers accuracy by {top[0]['perm_acc_drop'] * 100:.2f} percentage points, and "
           f"`{top[1]['feature']}` by {top[1]['perm_acc_drop'] * 100:.2f} points. At the other end, "
           f"`{IMP[-1]['feature']}` and `{IMP[-2]['feature']}` contribute almost nothing, because these patterns are "
           "rare in the dataset. The three importance measures agree on the two leading features, which makes the "
           "ranking reliable.")
    P.one_column()
    rows = [[str(i + 1), r["feature"], f"{r['perm_acc_drop'] * 100:.2f} ± {r['perm_std'] * 100:.2f}",
             f"{r['rf_impurity']:.4f}", f"{r['xgb_gain']:.4f}"] for i, r in enumerate(IMP)]
    P.table("Feature Importance Ranking (Sorted by Permutation Importance)",
            ["Rank", "Feature", "Permutation importance (accuracy drop, pp)", "RF impurity importance",
             "XGBoost gain (normalised)"],
            rows, [0.55, 1.6, 2.1, 1.4, 1.6], align=["c", "l", "c", "c", "c"],
            note="pp = percentage points; permutation importance computed for XGBoost on 20,000 test URLs with 5 "
                 "repeats (mean ± standard deviation).")
    P.figure(FIG / "fig_r4_importance.png",
             "Permutation importance of each lexical feature for XGBoost: the drop in test accuracy when the "
             "feature is shuffled (error bars: standard deviation over 5 repeats).", width=5.4)
    P.two_columns()

    P.h2_("Robustness: Ablation and Domain-Grouped Evaluation (RQ4, RQ5)")
    P.para(f"Table XI and Fig. 6 show how accuracy changes under three harder settings. Removing `tld` reduced "
           f"accuracy by at most {max(abs(v) for v in drop_tld.values()) * 100:.2f} percentage points. This small "
           "loss reflects the genuine information in the top-level domain (it ranks fifth in Table X), not the "
           "missing-value shortcut, which affects only 236 URLs (0.1%) and cannot explain more than a few hundredths "
           "of a percentage point. Removing `https_flag` had the largest effect: accuracy fell "
           f"by {min(drop_https.values()) * 100:.2f} to {max(drop_https.values()) * 100:.2f} percentage points, "
           f"and {best} still reached {pct(AB['no_https'][best]['accuracy'])}. On the domain-grouped split, where "
           "no website in the test set was seen during training, the accuracy of every model changed by less than "
           f"{max(abs(v) for v in drop_grp.values()) * 100 + 0.005:.2f} percentage points "
           f"({best}: {pct(GR['models'][best]['accuracy'])}).")
    P.one_column()
    rows = []
    for m in MODELS:
        rows.append([m, f"{T[m]['accuracy']:.4f} / {T[m]['f1']:.4f}",
                     f"{AB['no_tld'][m]['accuracy']:.4f} / {AB['no_tld'][m]['f1']:.4f}",
                     f"{AB['no_https'][m]['accuracy']:.4f} / {AB['no_https'][m]['f1']:.4f}",
                     f"{GR['models'][m]['accuracy']:.4f} / {GR['models'][m]['f1']:.4f}"])
    P.table("Robustness of the Models: Accuracy / F1-Score Under Different Settings",
            ["Model", "Random split (all features)", "Without tld", "Without https_flag", "Domain-grouped split"],
            rows, [1.5, 1.45, 1.4, 1.45, 1.45], align=["l", "c", "c", "c", "c"],
            note=f"In the random split, {GR['test_rows_with_seen_site_random_split']:,} of the "
                 f"{R['split']['test']:,} test URLs ({GR['test_rows_with_seen_site_random_split'] / R['split']['test'] * 100:.1f}%) "
                 "come from a website that also appears in training; in the domain-grouped split this number is zero.")
    P.figure(FIG / "fig_r5_robustness.png",
             "Test accuracy of each model under the four evaluation settings. Removing https_flag causes the "
             "largest drop; removing tld and holding out whole websites have little effect (exact values in "
             "Table XI).", width=5.6)
    P.two_columns()

    # ================================================================== XIII. Discussion
    P.h1_("Discussion")
    P.para(f"**RQ1 – Most useful features.** The HTTPS indicator and the number of subdomains dominate the "
           f"decision, followed by {', '.join('`' + r['feature'] + '`' for r in top[2:5])}. This matches the class "
           f"statistics in Section V: phishing URLs use HTTPS much less often, are longer and contain more digits "
           "and slightly more random-looking domain names, which are typical signs of throw-away hosting and "
           "automatically generated links, whereas legitimate URLs more often carry an extra subdomain level, such "
           "as the “www” prefix. The direction of a feature therefore matters as much as its size: a low subdomain "
           "count is a phishing signal in this dataset, not a high one. Binary indicators such as `ip_flag` and `at_flag` are rare in "
           "this dataset and therefore add little, although they remain useful for the few URLs that contain them. "
           "This supports the view in the literature that careful feature engineering and selection matter as "
           "much as the classifier [@almomani; @kustiawanB; @rafsanjani].")
    P.para(f"**RQ2 – Lexical features alone.** An accuracy of {pct(bt['accuracy'])} and a ROC-AUC of "
           f"{bt['roc_auc']:.4f} show that the URL string alone carries most of the information needed to detect "
           "phishing, without fetching the page, querying WHOIS or inspecting traffic. This makes a lexical "
           "detector cheap enough to run before a link is opened, for example in a mail gateway or browser.")
    P.para(f"**RQ3 – Model comparison.** The two tree ensembles were the strongest models, with {best} "
           f"slightly ahead of {second}. The neural network was competitive but did not beat the boosted trees, "
           "which agrees with the common finding that gradient-boosted trees are hard to beat on small sets of "
           "engineered tabular features; deep and transformer models gain their advantage when they read the raw "
           "URL characters instead [@zhou; @wei; @lee]. The linear baseline was about "
           f"{(bt['accuracy'] - T[worst]['accuracy']) * 100:.0f} percentage points behind, showing that "
           "interactions between features (for example HTTPS combined with the number of subdomains and digits) matter.")
    P.para(f"**RQ4 – Dependence on https_flag.** Every model loses accuracy without `https_flag` "
           f"({min(drop_https.values()) * 100:.1f}–{max(drop_https.values()) * 100:.1f} points), so the "
           "HTTPS indicator is the single most informative feature in this dataset. This is also a weakness: "
           "obtaining a free TLS certificate is easy, and attackers increasingly serve phishing pages over HTTPS. "
           f"The fact that {best} still reaches {pct(AB['no_https'][best]['accuracy'])} without it shows that the "
           "other lexical features provide a solid second line of evidence, but a deployed detector should not "
           "treat HTTPS as a sign of safety.")
    P.para("**RQ5 – Unseen websites.** Holding every website out of training did not reduce performance in a "
           "meaningful way, so the models learned general lexical patterns rather than memorising particular "
           "domains. This is notable because, in the random split, "
           f"{GR['test_rows_with_seen_site_random_split'] / R['split']['test'] * 100:.1f}% of the test URLs come from "
           "a website that also appears in training. Together with the `tld` ablation, this indicates that the "
           "reported scores are not inflated by data leakage.")
    P.para(f"**Comparison with related work.** The results are in the same range as recent lexical and "
           f"ensemble-based detectors [@jain; @misiek; @naseeb] while using a single, simple model on only 15 "
           "features. Studies that tested generalisation across datasets report clear drops, for example 77.8% "
           "accuracy on independent data for an XGBoost detector [@misiek]. Our domain-grouped check covers unseen "
           "websites within one dataset only, so a cross-dataset test remains necessary before the model can be "
           "trusted on traffic from another source.")
    P.para("**Expected outcomes.** All outcomes planned in Phase 1 were achieved: a comparison of a baseline, two "
           "tree ensembles and a neural network on the same balanced lexical dataset (Tables VII and VIII); a "
           "ranking of the lexical features, including the dependence on `https_flag` (Tables X and XI); evidence "
           "of how well lexical features alone detect phishing under both random and domain-grouped evaluation "
           "(Table XI); and a repeatable pipeline with a fixed random seed that other students can reuse.")
    P.para("**Limitations.** The labels are taken as given; the features are fixed by the dataset author, so "
           "character-level patterns (such as brand names misspelled inside the URL) cannot be learned; adversarial "
           "evasion was not tested [@chaudhuri]; and the neural network was implemented with scikit-learn rather "
           "than TensorFlow because of the operating system policy described in Section XI.")

    # ================================================================== XIV. Decision
    P.h1_("Decision")
    P.para(f"Based on the results, **{best} is selected as the final model** for lexical phishing URL detection on "
           "this dataset. The decision rests on five pieces of evidence:", after=1)
    P.items([
        f"**Highest accuracy:** the best accuracy ({pct(bt['accuracy'])}), F1-score ({bt['f1']:.4f}) and ROC-AUC "
        f"({bt['roc_auc']:.4f}) on the untouched test set (Table VII).",
        f"**Stable:** a cross-validation standard deviation of only {CV[best]['accuracy']['std'] * 100:.2f} percentage "
        "points (Table VIII).",
        f"**Robust:** the highest accuracy without `https_flag` ({pct(AB['no_https'][best]['accuracy'])}) and on unseen "
        f"websites ({pct(GR['models'][best]['accuracy'])}) (Table XI).",
        f"**Fast:** about {T[best]['predict_ms_per_1k']:.0f} ms to score 1,000 URLs on a CPU (Table VII), fast "
        "enough for real-time use.",
        "**Interpretable:** gain and permutation importance show which lexical features drive each decision "
        "(Table X).",
    ])
    P.para(f"{second} is a close alternative when a simpler, more parallel model is preferred, and Logistic Regression "
           "remains useful only as a transparent baseline. Because the costs of the two errors differ (a missed "
           "phishing link is usually worse than a false alarm), the decision threshold of the selected model can be "
           "lowered below 0.5 in deployment to trade a few more false positives for fewer missed attacks.",
           before=3)

    # ================================================================== XV. Conclusion
    P.h1_("Conclusion")
    P.para("This study detected phishing URLs using only lexical features computed from the URL text. The Kaggle "
           "Phishing URL Detection Dataset of 242,056 exactly balanced URLs was downloaded, checked, cleaned and "
           "encoded, and Logistic Regression, Random Forest, XGBoost and a deep neural network were tuned on the "
           "training data and compared on an untouched test set. Twenty-five recent references from IEEE Access "
           "and Scientific Reports were verified through their DOIs and reviewed.")
    P.para(f"{best} gave the best performance, with {pct(bt['accuracy'])} accuracy, an F1-score of {bt['f1']:.4f} "
           f"and a ROC-AUC of {bt['roc_auc']:.4f}, and it was selected as the final model. The HTTPS indicator and "
           "the number of subdomains were the most important features, and removing `https_flag` reduced accuracy "
           "by several percentage points, which shows both its value and the risk of relying on it. Removing `tld` "
           "changed accuracy by about one percentage point and holding whole websites out of training did not "
           "change it at all within noise, which confirms that the models "
           "learned general patterns and were not helped by leakage.")
    P.para("Future work will test the model on independent phishing datasets, evaluate it against adversarial URL "
           "manipulation, add character-level features or sequence models that read the raw URL, and package the "
           "selected model as a lightweight service for real-time link checking.")
