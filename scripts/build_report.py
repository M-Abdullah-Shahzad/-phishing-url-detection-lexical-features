"""Build the IEEE-format Word report from the experiment results.

Run:  .venv/Scripts/python.exe scripts/build_report.py
"""
import json
import os
from pathlib import Path

from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt

import references
from docx_ieee import Paper, _font
from report_results import results_sections

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / os.environ.get("RESULTS", "results")
FIG = RES / "figures"
R = json.load(open(RES / "results.json"))
REFS, URLS, INFO = references.load()

# IEEE numbering = order of first citation in the text (asserted at the end).
INTRO = ["li", "kailas", "kustiawanA", "zhou", "wei", "skula", "dataset"]
REST = ["almomani", "asiri", "chaudhuri", "chen", "dam", "ghalechyan", "gobinath", "goenka", "jain",
        "kehkashan", "kibriya", "kustiawanB", "lee", "misiek", "naseeb", "rafsanjani", "remya", "setu", "zan"]
ORDER = INTRO + REST
P = Paper(ORDER, REFS)
N = P.num
S = references.SHORT
FULLW = 7.25  # text width (in) of a single-column span
COLW = 3.5    # IEEE column width (in)

# ====================================================================== title block (one column)
p = P.doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_after = Pt(10)
r = p.add_run("Phishing URL Detection Using Lexical Features: A Machine Learning and Deep Learning "
              "Study on a Balanced Dataset of 242,056 URLs")
_font(r, 22)

authors = [("Rana Muhammad Zain Zahid", "L1F23BSDS0013"),
           ("Muhammad Usman Butt", "L1F23BSDS0006"),
           ("Muhammad Abdullah Shahzad", "L1F23BSDS0083")]
t = P.doc.add_table(rows=1, cols=3)
for c, (name, reg) in zip(t.rows[0].cells, authors):
    c.width = Inches(FULLW / 3)
    q = c.paragraphs[0]; q.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _font(q.add_run(name), 11)
    for line in (f"Reg. No. {reg}", "BS Data Science, Section DG-1"):
        q2 = c.add_paragraph(); q2.alignment = WD_ALIGN_PARAGRAPH.CENTER
        _font(q2.add_run(line), 9, italic=True)
p = P.doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before, p.paragraph_format.space_after = Pt(8), Pt(14)
_font(p.add_run("Course: Information Security • Assignment No. 1"), 9)

P.two_columns()

# ====================================================================== abstract
best = max(R["test"], key=lambda m: R["test"][m]["f1"])
bt = R["test"][best]
gb = R["grouped"]["models"][best]
p = P.doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
_font(p.add_run("Abstract"), 9, bold=True, italic=True)
_font(p.add_run("—"), 9, bold=True)
P._rich(p, (
    "Phishing links are the entry point of most credential-theft attacks, and blacklists cannot recognise URLs "
    "they have never seen. This study detects phishing URLs from lexical features alone, i.e., features computed "
    "from the URL text without page content, WHOIS records or network traffic. The Kaggle *Phishing URL Detection "
    "Dataset* (242,056 URLs, exactly 50% phishing) was cleaned, encoded and split into training and test sets, "
    "and four classifiers were trained and tuned: Logistic Regression, Random Forest, XGBoost and a deep neural "
    f"network. On the untouched test set, {best} performed best with an accuracy of {bt['accuracy']*100:.2f}%, "
    f"an F1-score of {bt['f1']:.4f} and a ROC-AUC of {bt['roc_auc']:.4f}. When every website was kept out of "
    f"training (a domain-grouped split), its accuracy was {gb['accuracy']*100:.2f}%. Feature analysis and "
    "ablation experiments show which lexical features drive the decisions and how strongly the models depend "
    "on the HTTPS indicator."), size=9)
p.paragraph_format.space_after = Pt(6)
p = P.doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
_font(p.add_run("Index Terms"), 9, bold=True, italic=True)
_font(p.add_run("—Phishing detection, malicious URL, lexical features, machine learning, deep learning, "
                "XGBoost, random forest, information security."), 9, bold=True)
p.paragraph_format.space_after = Pt(6)

# ====================================================================== I. Introduction
P.h1_("Introduction")
P.para("Phishing is one of the most common attacks against information security. An attacker builds a URL that "
       "imitates a trusted website and persuades a user to open it, so that passwords, banking details and other "
       "private data are given away. Because a malicious link is the first step in most phishing attacks, detecting "
       "a harmful URL before the user visits it is a central task in cyber defence. Traditional protection relies on "
       "blacklists of known bad addresses, but blacklists cannot recognise new URLs and can themselves be attacked "
       "and bypassed with machine learning [@li]. Systematic reviews of the field confirm that detection has moved "
       "towards learning-based methods and that the choice of features strongly affects results [@kailas; @kustiawanA].")
P.para("Machine learning treats URL detection as a classification problem. A model is trained on URLs labelled as "
       "phishing or legitimate and then predicts the label of unseen URLs. Researchers have used feature-based "
       "classical models, ensemble learning, deep neural networks, sequence models such as BiLSTM [@zhou] and "
       "transformer models such as BERT [@wei]. Lexical features are especially attractive because they are "
       "computed only from the text of the URL, such as its length, the number of digits, hyphens and slashes, the "
       "entropy of the domain and the use of HTTPS. They need no page content, WHOIS records or network traffic, so "
       "detection can be fast and can run in real time.")
P.para("The quality of the training data is equally important. A dataset that is small, unbalanced or poorly "
       "prepared produces models that do not generalise, which is why dedicated frameworks for building balanced "
       "and comprehensive phishing datasets have been proposed [@skula].")
P.para("This study uses the *Phishing URL Detection Dataset* published on Kaggle by P. Pugazhandhi [@dataset], "
       "which contains 242,056 URLs split exactly evenly between phishing and legitimate classes and described by "
       "engineered lexical features. Logistic Regression, Random Forest, XGBoost and a deep neural network were "
       "trained and compared on this dataset. The paper defines the problem, describes the dataset, reviews and "
       "compares twenty recent studies from *IEEE Access* and *Scientific Reports* (2024–2026), identifies the "
       "research gap, presents the methodology and reports the experimental results, followed by a discussion, the "
       "final model decision and the conclusion.")

# ====================================================================== II. Objectives
P.h1_("Objectives")
P.para("**Main objective:** to detect phishing URLs with a lexical feature-based approach using machine learning "
       "and deep learning on a balanced dataset of 242,056 URLs.", indent=False, after=2)
P.para("**Specific objectives:**", indent=False, after=1)
P.items([
    "To review recent research (2024–2026) on phishing and malicious URL detection and verify the sources used.",
    "To describe and understand the structure, features and quality of the selected dataset.",
    "To compare the strengths and weaknesses of existing studies and identify what has and has not been done.",
    "To select suitable machine learning and deep learning techniques for the dataset and justify the choice.",
    "To pre-process the data, train and tune the models, and evaluate them with appropriate metrics, including "
    "checks against data leakage.",
    "To identify the URL features that separate phishing URLs from legitimate ones most strongly.",
])

# ====================================================================== III. Research questions
P.h1_("Research Questions")
P.items([
    "**RQ1:** Which lexical URL features are most useful for separating phishing URLs from legitimate URLs?",
    "**RQ2:** How accurately can a classifier detect phishing URLs using lexical features alone, without page "
    "content, WHOIS records or network traffic?",
    "**RQ3:** How do a classical model (Logistic Regression), tree-based ensembles (Random Forest, XGBoost) and a "
    "deep neural network differ in performance on the same balanced dataset?",
    "**RQ4:** How much does each model depend on `https_flag`, a highly discriminative feature in exploratory "
    "analysis, and how does performance change when it is removed?",
    "**RQ5:** Does model performance hold when all URLs from the same website are kept out of training "
    "(domain-grouped evaluation)?",
], style="plain" if False else "num")

# ====================================================================== IV. Scope
P.h1_("Scope of the Study")
P.h2_("In Scope")
P.items([
    "Binary classification of URLs as phishing (1) or legitimate (0).",
    "Use of the 14 numeric lexical features and the `tld` field of the Kaggle file `balanced_dataset.csv`.",
    "Comparison of Logistic Regression, Random Forest, XGBoost and a deep neural network.",
    "Evaluation with accuracy, precision, recall, F1-score, ROC-AUC and confusion matrices, stratified "
    "cross-validation, a domain-grouped split and ablations without `tld` and without `https_flag`.",
    "Review of 25 verified journal articles from *IEEE Access* and *Scientific Reports* (2024–2026), of which "
    "20 are analysed in the related work.",
], style="bullet")
P.h2_("Out of Scope")
P.items([
    "Web page content analysis, visual similarity and screenshot-based detection.",
    "WHOIS records, DNS data, certificate details and network traffic analysis.",
    "Real-time deployment, browser extensions and federated or cloud–edge systems.",
    "Large language models and transformer-based URL models (such as BERT), which are reviewed but not implemented.",
], style="bullet")
P.h2_("Assumptions and Limitations")
P.items([
    "The dataset labels are assumed to be correct.",
    "Results apply to the URLs and features in this dataset and may not generalise to every phishing campaign.",
    "Cross-dataset validation is not performed and is left as future work.",
], style="bullet")

# ====================================================================== V. Dataset
raw, cl = R["raw"], R["clean"]
P.h1_("Dataset Details")
P.h2_("Source and Description")
P.para(f"The complete name of the dataset is **“Phishing URL Detection Dataset: 242K URLs with Engineered "
       f"Features for Phishing Detection”** [@dataset]. It was published on Kaggle by Prakash Pugazhandhi "
       "(owner reference `prakashpugazhandhi`, version 1, last updated 17 April 2026) under the CC0: Public Domain "
       "license, and is distributed as a single file, `balanced_dataset.csv` (35.7 MB). Kaggle lists the tags Deep "
       "Learning, Cyber Security and DNN and a usability score of 7.65. The file was downloaded directly from the "
       "Kaggle API on 5 December 2026, and its size and row count were checked against the description on Kaggle.")
P.one_column()
P.table("Summary of the Dataset",
        ["Property", "Value"],
        [["Complete dataset name", "Phishing URL Detection Dataset: 242K URLs with Engineered Features for Phishing Detection"],
         ["Author / publisher", "Prakash Pugazhandhi / Kaggle (version 1, updated 17 Apr. 2026)"],
         ["License", "CC0: Public Domain"],
         ["Data file", "balanced_dataset.csv (35,706,086 bytes)"],
         ["Download link", references.DATASET_URL],
         ["Total URLs (rows)", f"{raw['rows']:,} ({raw['duplicate_urls']} duplicate URLs)"],
         ["Columns", f"{raw['cols']} (3 text columns, 14 numeric feature columns, 1 label column)"],
         ["Phishing URLs (label = 1)", f"{raw['label_counts']['1']:,}"],
         ["Legitimate URLs (label = 0)", f"{raw['label_counts']['0']:,}"],
         ["Class balance", "Exactly 50% / 50%"],
         ["Missing values", f"{sum(raw['missing'].values())} in total ({raw['missing'].get('tld', 0)} in tld, "
                            f"{raw['missing'].get('domain', 0)} in domain); all numeric columns are complete"],
         ["Distinct domains / top-level domains", f"{raw['distinct_domain']:,} / {raw['distinct_tld']:,}"],
         ["Feature type", "Lexical only (no page content, WHOIS records or network traffic)"]],
        [2.3, 4.6], link_cols=(1,))
P.table("Description of the Dataset Columns",
        ["Column", "Group", "Type", "Description"],
        [["url", "URL-based", "Text", "Full URL string"],
         ["url_length", "URL-based", "Numeric", "Length of the URL"],
         ["url_entropy", "URL-based", "Numeric", "Entropy (randomness) of the URL"],
         ["slash_count", "URL-based", "Numeric", "Number of '/' characters in the URL"],
         ["query_length", "URL-based", "Numeric", "Length of the query parameters"],
         ["domain", "Domain-based", "Text", "Domain name"],
         ["domain_length", "Domain-based", "Numeric", "Length of the domain"],
         ["domain_entropy", "Domain-based", "Numeric", "Entropy of the domain"],
         ["tld", "Domain-based", "Text", "Top-level domain (e.g., .com, .org)"],
         ["sub_domain", "Domain-based", "Numeric", "Number of subdomains"],
         ["digit_count", "Structural", "Numeric", "Count of numeric characters"],
         ["special_char_count", "Structural", "Numeric", "Count of special characters"],
         ["hyphen_count", "Structural", "Numeric", "Number of '-' characters"],
         ["https_flag", "Security indicator", "Binary", "1 if HTTPS is used, 0 otherwise"],
         ["ip_flag", "Security indicator", "Binary", "Presence of an IP address in the URL"],
         ["at_flag", "Security indicator", "Binary", "Presence of the '@' symbol"],
         ["keyword_flag", "Security indicator", "Binary", "Presence of suspicious keywords"],
         ["label", "Target", "Binary", "0 = legitimate, 1 = phishing"]],
        [1.45, 1.35, 0.8, 3.3])
P.two_columns()
P.h2_("Data Characteristics and Quality")
cm = R["class_means"]
https = R["https_by_label"]
P.para("The class labels are perfectly balanced, so no oversampling or undersampling is needed and accuracy remains "
       "a meaningful metric. Most URLs are short, with the large majority below about 100 characters, while a small "
       "number are very long (up to roughly 2,300 characters). The `.com` top-level domain accounts for about 57% of "
       "`tld` values and `.org` for about 7%, with a long tail of other domains. The `url` and `domain` columns are "
       "high-cardinality text identifiers and were excluded from the model input to avoid memorising individual "
       "websites.")
P.para(f"The class means already show strong lexical differences. {https['0']*100:.1f}% of legitimate URLs use HTTPS "
       f"compared with {https['1']*100:.1f}% of phishing URLs, and phishing URLs are on average longer "
       f"({cm['url_length']['phish_mean']:.1f} vs. {cm['url_length']['legit_mean']:.1f} characters), contain more "
       f"digits ({cm['digit_count']['phish_mean']:.2f} vs. {cm['digit_count']['legit_mean']:.2f}). In contrast, "
       f"legitimate URLs have more subdomain levels ({cm['sub_domain']['legit_mean']:.2f} vs. "
       f"{cm['sub_domain']['phish_mean']:.2f}, largely because of the “www.” prefix) and more hyphens "
       f"({cm['hyphen_count']['legit_mean']:.2f} vs. {cm['hyphen_count']['phish_mean']:.2f}).")
P.para(f"Two data-quality points need care. First, all {raw['missing'].get('tld', 0)} missing `tld` values occur in "
       "phishing URLs, so the missing value itself is a clue to the label. Second, many URLs share a domain "
       "(24,084 domains appear more than once and together cover 55.8% of all URLs), so a random split can place "
       "pages from the same website in both the training and the test set. Section XI explains how both issues "
       "were handled.")

# ====================================================================== VI. Verification of references
P.h1_("Verification of References")
P.para("Every reference was verified on 5 December 2026 in two independent ways. First, each DOI was resolved "
       "through the official DOI handle service (`doi.org/api/handles`); a response code of 1 means the DOI is "
       "registered and points to the publisher page. Second, the metadata of each DOI was retrieved from the "
       "Crossref API (HTTP 200), and the title, authors, journal, volume, pages or article number and year were "
       "compared with the citation. All 25 DOIs resolved to the publisher (IEEE Xplore or Nature) and all metadata "
       "matched; the reference list in IEEE format was generated directly from these records. The dataset link "
       "was checked separately (HTTP 200) and the file was downloaded from it.")
P.one_column()
rows = []
for k in ORDER:
    if k == "dataset":
        rows.append([f"[{N[k]}]", S[k], "Kaggle dataset", references.DATASET_URL, "kaggle.com", "Verified (HTTP 200)"])
        continue
    i = INFO[k]
    host = "IEEE Xplore" if "ieeexplore" in i["resolves_to"] else "Nature"
    ok = "Verified" if i["handle_code"] == 1 and i["crossref"] == 200 else "Check"
    rows.append([f"[{N[k]}]", S[k], f"{i['journal']}, vol. {i['volume']}, {i['year']}",
                 f"https://doi.org/{i['doi']}", host, ok])
P.table("Verification of All References (DOI Resolution and Crossref Metadata Check)",
        ["Ref.", "Reference", "Journal", "DOI / Link", "Resolves to", "Status"],
        rows, [0.45, 1.55, 1.35, 2.6, 0.75, 0.6], size=7.5, align=["c", "l", "l", "l", "l", "c"],
        link_cols=(3,))
P.two_columns()

# ====================================================================== VII. Related work
P.h1_("Related Work")
RW = [
    ("almomani", "Almomani *et al.* [@almomani] proposed a feature selection model based on the bat optimization "
     "algorithm for malicious URL attack detection. The metaheuristic searches for the most useful subset of URL "
     "features, which lowers dimensionality and complexity while keeping the classifier effective. The selected "
     "features were tested with both ensemble machine learning models and deep learning models. The work shows "
     "that selecting features carefully can matter as much as the choice of classifier."),
    ("asiri", "Asiri and Alasmari [@asiri] addressed the problem that short URLs give weak inputs to character-level "
     "models when they are padded to a fixed length. They used a character-level generator to complete short or "
     "partial URLs as extra training data, and classified whole webpages using the main URL together with the URLs "
     "embedded in the page. The study shows that how URLs are represented before classification can influence "
     "detection quality."),
    ("chaudhuri", "Chaudhuri and Mohankumar [@chaudhuri] developed a lightweight phishing URL detector that is "
     "resilient to adversarial attacks. They evaluated lexical and metadata features under evasion techniques, "
     "testing whether a detector still works when attackers deliberately alter URLs. This study is closely related "
     "to the present work because it also relies on lexical features."),
    ("chen", "Chen and Meng [@chen] presented metadata-driven malicious URL detection using the RoBERTa-large "
     "language model together with multi-source network threat intelligence. By combining URL text, metadata and "
     "external intelligence, the system uses richer evidence than the URL string alone. It reflects the trend of "
     "applying large transformer models to URL security."),
    ("dam", "Dam *et al.* [@dam] addressed real-time phishing URL detection through adaptive cloud–edge "
     "coordination. Their system uses distributed caching and ONNX-based inference so that decisions are fast and "
     "scalable across cloud and edge devices. The contribution is mainly about deployment and response time rather "
     "than new features."),
    ("ghalechyan", "Ghalechyan *et al.* [@ghalechyan] carried out an empirical study of phishing URL detection with "
     "neural networks. They compared deterministic and probabilistic neural network approaches on URLs drawn from "
     "public and private sources. The study gives a practical reference for choosing and evaluating neural models "
     "for this problem."),
    ("gobinath", "Gobinath and Manikandan [@gobinath] proposed a deep learning-based phishing classification "
     "framework that uses optimized URL intelligence. The framework prepares and optimizes URL information before "
     "it is passed to the deep learning model. It illustrates how feature optimization and deep learning can be "
     "combined for accurate detection."),
    ("goenka", "Goenka *et al.* [@goenka] introduced a layered model for phishing detection. The first layers "
     "identify domain squatting and URL obfuscation, and a later layer classifies the URL using lexical features. "
     "The layered design handles typical attacker tricks before the statistical classifier makes its decision."),
    ("jain", "Jain *et al.* [@jain] presented PhishNet 1.0, a stacking ensemble optimized with Optuna and combined "
     "with Boruta-based feature selection. Boruta keeps the important features, Optuna tunes the hyperparameters, "
     "and stacking merges the predictions of several models. The work demonstrates the value of automated tuning "
     "and ensemble learning for URL phishing detection."),
    ("kehkashan", "Kehkashan *et al.* [@kehkashan] worked on explainable phishing website detection for secure and "
     "sustainable cyber infrastructure. Using URL-focused features and SHAP, their goal is not only to detect "
     "phishing sites but also to explain why a site is flagged, which increases trust in the model. The study "
     "highlights the importance of interpretability in security tools."),
    ("kibriya", "Kibriya *et al.* [@kibriya] proposed lightweight malicious URL detection using deep learning and "
     "large language models. The design aims to keep the detector small and efficient while still using the "
     "language-understanding ability of modern models. It shows an effort to reduce the cost of advanced models "
     "for practical use."),
    ("kustiawanB", "Kustiawan and Ghauth [@kustiawanB] introduced PhishOFE, a machine learning framework for "
     "real-time phishing URL detection with optimized feature engineering. The framework focuses on building and "
     "optimizing features so that detection is both accurate and fast. It supports the view that good feature "
     "engineering is key to real-time phishing detection."),
    ("lee", "Lee and Kwon [@lee] proposed hybrid ensemble learning for malicious URL detection using BERT and "
     "boosting models. BERT provides a learned understanding of the URL text, and boosting models add strong "
     "classification on top. The hybrid combines deep language representations with ensemble methods."),
    ("misiek", "Misiek and Hyla [@misiek] developed an XGBoost-based URL phishing detection method with "
     "cross-dataset validation. Training on one dataset and testing on others checks whether the model works "
     "beyond the data it learned from, and the study also compares XGBoost with neural networks. This study is "
     "relevant because XGBoost is one of the models applied in the present work."),
    ("naseeb", "Naseeb *et al.* [@naseeb] presented website phishing attack detection using an innovative "
     "meta-learning-based ensemble approach. Meta-learning combines the outputs of several base models to make a "
     "final decision that is stronger than any single model. The work shows how ensemble design can improve "
     "detection of phishing websites."),
    ("rafsanjani", "Rafsanjani *et al.* [@rafsanjani] proposed a framework for enhancing malicious URL detection "
     "that uses a priority coefficient and feature evaluation. Features are evaluated and ranked so that the most "
     "informative ones receive priority in the detection process. The study stresses systematic feature assessment "
     "instead of using all features equally."),
    ("remya", "Remya *et al.* [@remya] described an effective phishing URL detection approach using ResMLP. ResMLP "
     "is a multilayer perceptron with residual connections, which helps deeper networks learn effectively. The work "
     "is relevant for the neural network model used on the numeric features in this study."),
    ("setu", "Setu *et al.* [@setu] proposed RSTHFS, a rough set theory-based hybrid feature selection method for "
     "phishing website classification. The method uses rough set theory together with other selection techniques "
     "to remove redundant and irrelevant features, and it is evaluated with several classifiers on three datasets. "
     "It contributes a theoretical way of reducing the feature set before classification."),
    ("wei", "Wei *et al.* [@wei] studied how to enhance generalization in phishing URL detection with a fine-tuned "
     "BERT-based multimodal approach. By using several types of information and fine-tuning BERT, the model aims to "
     "perform well on URLs that differ from the training data. Generalization to new URLs is the central concern "
     "of this work."),
    ("zan", "Zan *et al.* [@zan] introduced Fed-urlBERT, a client-split federated BERT model for malicious URL "
     "detection. Federated learning lets several clients train a shared model without sending their raw data to a "
     "central server. The study addresses privacy and distributed training in URL detection."),
]
for _, text in RW:
    P.para(text)

# ====================================================================== VIII. Strengths / weaknesses
SW = [
    ("almomani", "Bat-optimization feature selection reduces the number of features and model complexity.",
     "Metaheuristic search is computationally costly and sensitive to its parameters."),
    ("asiri", "The improvement is confirmed with a statistical significance test.",
     "Small gain (AUC 0.9381 to 0.9425); needs all URLs found on a webpage."),
    ("chaudhuri", "Lightweight and tested against evasion techniques; closely related to lexical features.",
     "Uses metadata features that are not present in a lexical-only dataset."),
    ("chen", "Combines a strong language model with multi-source threat intelligence.",
     "RoBERTa-large is resource-heavy and depends on external intelligence feeds."),
    ("dam", "Real-time, scalable cloud–edge deployment with fast ONNX inference.",
     "Complex infrastructure; focuses on deployment rather than feature analysis."),
    ("ghalechyan", "Empirical comparison of neural networks for phishing URLs.",
     "Neural networks are harder to interpret than tree-based models."),
    ("gobinath", "Deep learning framework built on optimized URL intelligence.",
     "Needs heavy tuning and computing power; limited interpretability."),
    ("goenka", "Layered design detects domain squatting and obfuscation before classification.",
     "Multi-stage pipeline increases complexity."),
    ("jain", "Tuned stacking ensemble with Boruta feature selection.", "Stacked ensembles have a high training cost."),
    ("kailas", "Systematic review with a research roadmap covering the whole field.",
     "Review only; no new detection model is tested."),
    ("kehkashan", "Explainability makes detection decisions understandable.",
     "Small dataset (about 11,000 URLs); only classical models are tested."),
    ("kibriya", "Lightweight deep learning combined with large language models.",
     "The language-model part raises resource needs."),
    ("kustiawanA", "Consolidates feature engineering practices for phishing detection.",
     "Review only; no new experimental results."),
    ("kustiawanB", "Real-time framework with optimized feature engineering.",
     "Performance depends on the quality of the engineered features."),
    ("lee", "Combines BERT text understanding with boosting models.", "Heavy models and slower inference."),
    ("li", "Shows how machine learning can attack anti-phishing blacklists, exposing their weakness.",
     "Studies attacks on blacklists, not a detection model."),
    ("misiek", "XGBoost with cross-dataset validation tests generalization.",
     "No explainability analysis; accuracy falls to 77.8% on independent datasets."),
    ("naseeb", "Meta-learning ensemble combines the strengths of several models.", "Complex to build and tune."),
    ("rafsanjani", "Priority coefficient and feature evaluation highlight the most useful features.",
     "Small dataset of only 5,000 URLs."),
    ("remya", "ResMLP uses residual connections for deeper neural learning.",
     "Deep model needs tuning and is less interpretable."),
    ("setu", "Rough-set hybrid selection removes redundant features.",
     "Feature types are not described; adds pre-processing cost on large data."),
    ("skula", "Framework for building balanced, comprehensive phishing datasets.",
     "Concerns dataset preparation, not a detection technique."),
    ("wei", "Fine-tuned multimodal BERT improves generalization.", "Fine-tuning is expensive and resource-intensive."),
    ("zan", "Federated learning keeps client data private.", "Communication overhead and client-split complexity."),
    ("zhou", "BiLSTM captures sequential patterns in URLs.", "Sequence models cost more to train than tabular models."),
]
SW.sort(key=lambda x: N[x[0]])
P.h1_("Strengths and Weaknesses of the References")
P.para("Table IV summarises the main strength and the main weakness of each of the 25 verified references, in "
       "the order in which they are cited.")
P.one_column()
P.table("Strengths and Weaknesses of the Reviewed References",
        ["Ref.", "Reference", "Strength", "Weakness"],
        [[f"[{N[k]}]", S[k], a, b] for k, a, b in SW],
        [0.45, 1.5, 2.65, 2.65], size=7.5, align=["c", "l", "l", "l"])
P.two_columns()

# ====================================================================== IX. Comparison table
CMP = [
    ("almomani", "Bat optimization feature selection", "Selects a reduced feature subset and tests it with ensemble and deep learning models.", "No explainability analysis or adversarial testing."),
    ("asiri", "Character-level URL generation", "Completes short or partial URLs as extra training data and classifies whole webpages.", "Needs all URLs embedded in a page; does not analyse individual lexical features."),
    ("chaudhuri", "Lightweight model with lexical and metadata features", "Tests resilience against evasion techniques.", "Does not rely on lexical features alone; no balanced large-scale comparison."),
    ("chen", "RoBERTa-large with threat intelligence", "Uses URL metadata and multi-source intelligence.", "Needs external intelligence and heavy models; not a lightweight lexical approach."),
    ("dam", "Cloud–edge, caching, ONNX inference", "Delivers real-time, scalable detection.", "Focus is deployment; feature importance is not studied."),
    ("ghalechyan", "Neural networks", "Empirically evaluates deterministic and probabilistic neural networks for URLs.", "Does not compare against tree-based ensembles on the same data."),
    ("gobinath", "Deep learning with optimized URL intelligence", "Builds a deep learning classification framework.", "Limited interpretability of the features."),
    ("goenka", "Layered model with lexical classification", "Detects domain squatting and obfuscation, then classifies.", "Multi-stage pipeline; not a single-stage lexical comparison."),
    ("jain", "Optuna stacking ensemble, Boruta", "Tunes and stacks models with feature selection.", "High training cost; no deep neural network comparison."),
    ("kehkashan", "Explainable detection (SHAP)", "Explains why a URL is classified as phishing using URL-focused features.", "Small dataset (about 11,000 URLs); no deep learning models."),
    ("kibriya", "Deep learning with LLMs", "Lightweight malicious URL detection with language models.", "Language model component increases resource use."),
    ("kustiawanB", "Optimized feature engineering", "Real-time phishing URL detection.", "Does not examine deep learning alternatives."),
    ("lee", "BERT with boosting", "Hybrid ensemble of language model and boosting.", "Computationally heavy; not based on numeric lexical features."),
    ("misiek", "XGBoost", "Validates the model across datasets and compares it with neural networks.", "No explainability analysis; large accuracy drop on independent datasets."),
    ("naseeb", "Meta-learning ensemble", "Combines models for website phishing detection.", "Complex setup; no per-feature analysis."),
    ("rafsanjani", "Priority coefficient, feature evaluation", "Ranks and prioritizes URL features and compares several classifiers.", "Small dataset of only 5,000 URLs."),
    ("remya", "ResMLP", "Applies residual MLP to phishing URLs.", "Does not compare with ensemble tree models."),
    ("setu", "Rough set hybrid feature selection", "Removes redundant features and tests several classifiers on three datasets.", "Feature types are not described; no explainability analysis."),
    ("wei", "Fine-tuned BERT multimodal", "Improves generalization to new URLs.", "Resource-intensive fine-tuning."),
    ("zan", "Federated BERT", "Trains privately across clients.", "Communication overhead; not a lexical feature study."),
]
P.h1_("Comparison Table of Research Studies")
P.para("Table V compares the twenty studies analysed in Section VII by technique, by what each study does and by "
       "what it leaves undone; the last row positions the present study.")
P.one_column()
rows = [[f"[{N[k]}]", S[k], a, b, c] for k, a, b, c in CMP]
rows.append(["–", "**This study**", "LR, RF, XGBoost, DNN on lexical features",
             "Compares classical, ensemble and deep models on a balanced 242,056-URL dataset, analyses feature "
             "importance, tests dependence on https_flag and tld, and evaluates with a domain-grouped split.",
             "Does not use page content, WHOIS or network traffic."])
P.table("Comparison of the Reviewed Research Studies",
        ["Ref.", "Study", "Technique", "What Is Done", "What Is Not Done"],
        rows, [0.45, 1.3, 1.5, 2.1, 1.9], size=7.5, align=["c", "l", "l", "l", "l"], new_page=True)
P.two_columns()

# ====================================================================== X. Gap
P.h1_("Research Gap and Position of the Study")
P.para("The reviewed studies show three main directions: feature selection and optimization "
       "[@almomani; @jain; @rafsanjani; @setu], deep and transformer-based models [@lee; @remya; @wei], and "
       "deployment, privacy or explainability concerns [@dam; @kehkashan; @zan]. Many of these approaches depend on "
       "heavy models, extra metadata, external intelligence or complex multi-stage pipelines. Few of them compare "
       "classical, ensemble and deep learning models side by side on one large, exactly balanced, purely lexical "
       "dataset, report which individual lexical features matter most, and check whether results hold when the same "
       "websites are kept out of training.")
P.para("With respect to its title, “Phishing URL Detection Using Lexical Features: A Machine Learning and Deep "
       "Learning Study on a Balanced Dataset of 242,056 URLs,” this study:", after=1)
P.items([
    "**Phishing URL detection:** treats the task as binary classification of a URL as phishing (1) or legitimate (0).",
    "**Lexical features:** uses only features computed from the URL text (14 numeric features and the `tld` field), "
    "without page content, WHOIS records or network traffic.",
    "**Machine learning and deep learning:** trains and compares Logistic Regression, Random Forest, XGBoost and a "
    "deep neural network.",
    "**Balanced dataset of 242,056 URLs:** uses a dataset with exactly 121,028 phishing and 121,028 legitimate URLs, "
    "so results are not biased towards one class.",
    "**Feature analysis:** identifies which lexical features contribute most and measures how much the models depend "
    "on `https_flag`.",
    "**Reliable evaluation:** checks that results hold under a domain-grouped split, so that the models are not "
    "simply recognising websites they have already seen.",
], style="bullet")

# ====================================================================== XI. Methodology
results_sections(P, R, FIG, FULLW, COLW, ORDER)

# ====================================================================== References
P.h1_unnumbered("References")
P.references(URLS)

missing = [k for k in ORDER if k not in P.seen]
assert not missing, f"never cited: {missing}"
assert P.seen == ORDER, f"IEEE order broken:\n{P.seen}\n{ORDER}"
out = ROOT / os.environ.get("OUTNAME", "phase 1.docx")
P.save(out)
print("saved", out, "| tables:", P.tables, "| figures:", P.figs)
