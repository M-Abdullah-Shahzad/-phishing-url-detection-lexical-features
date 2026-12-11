# Phishing URL Detection Using Lexical Features

**A reproducible comparison of machine-learning and deep-learning classifiers for phishing URL detection.**

[![Python 3.13](https://img.shields.io/badge/Python-3.13-blue.svg)](https://www.python.org/)
[![Dataset](https://img.shields.io/badge/Dataset-242%2C056%20URLs-4472C4.svg)](https://www.kaggle.com/datasets/prakashpugazhandhi/phishing-url-detection-dataset)
[![License: CC0 dataset](https://img.shields.io/badge/Dataset%20license-CC0-green.svg)](https://creativecommons.org/publicdomain/zero/1.0/)

This study compares Logistic Regression, Random Forest, XGBoost, and a multilayer perceptron using lexical features computed from URLs. It evaluates a stratified random holdout and a domain-grouped holdout, and includes feature-importance, ablation, and robustness analyses.

> **Academic project** · Information Security · BS Data Science, University of Central Punjab  
> **Authors:** Rana Muhammad Zain Zahid · Muhammad Usman Butt · Muhammad Abdullah Shahzad

## Results at a glance

The dataset contains 242,056 URLs, evenly divided between phishing and legitimate examples. On the untouched, stratified 20% test set (48,411 URLs), XGBoost achieved the highest F1-score among the four tested models.

| Model | Accuracy | Precision | Recall | F1-score | ROC-AUC |
|---|---:|---:|---:|---:|---:|
| Logistic Regression | 88.11% | 89.99% | 85.76% | 87.82% | 0.9451 |
| Random Forest | 95.68% | 96.51% | 94.78% | 95.64% | 0.9915 |
| **XGBoost** | **96.05%** | **96.75%** | **95.31%** | **96.02%** | **0.9931** |
| Multilayer perceptron | 94.86% | 96.07% | 93.54% | 94.79% | 0.9888 |

With domains kept entirely separate between training and test sets, XGBoost achieved 96.12% accuracy, a 96.10% F1-score, and a 0.9927 ROC-AUC. This split provides a stronger check against a model recognizing sites it has already seen.

These are results on one benchmark dataset, not a guarantee of performance on current or unseen phishing campaigns. Cross-dataset validation and deployment are outside this study.

## Project architecture

```mermaid
flowchart LR
    subgraph INPUT["Input"]
        CSV["balanced_dataset.csv"]
    end
    subgraph PREP["Preparation"]
        QC["Quality checks<br/>and cleaning"]
        FE["14 numeric features<br/>+ training-only TLD frequency"]
    end
    subgraph EXP["Experiments"]
        SPLIT["Stratified and<br/>domain-grouped splits"]
        LR["Logistic Regression"]
        RF["Random Forest"]
        XGB["XGBoost"]
        MLP["Multilayer perceptron"]
    end
    subgraph OUTPUT["Analysis and artifacts"]
        EVAL["Holdout metrics<br/>and cross-validation"]
        CHECKS["Feature importance<br/>and ablation checks"]
        ART["JSON · CSV · PNG<br/>IEEE report"]
    end
    CSV --> QC --> FE --> SPLIT
    SPLIT --> LR
    SPLIT --> RF
    SPLIT --> XGB
    SPLIT --> MLP
    LR --> EVAL
    RF --> EVAL
    XGB --> EVAL
    MLP --> EVAL
    EVAL --> CHECKS --> ART
    style INPUT fill:#ffffff,stroke:#8b99a8,stroke-width:1px
    style PREP fill:#f7f9fc,stroke:#8b99a8,stroke-width:1px
    style EXP fill:#ffffff,stroke:#8b99a8,stroke-width:1px
    style OUTPUT fill:#f7f9fc,stroke:#8b99a8,stroke-width:1px
```

The diagram is authored in Mermaid; its editable source is [`diagrams/project_architecture.mmd`](diagrams/project_architecture.mmd). The detailed experimental methodology is shown below, with its source in [`diagrams/methodology.mmd`](diagrams/methodology.mmd).

![Study methodology: data preparation, splits, model training, evaluation and analysis](diagrams/methodology.png)

## Figures

All five experiment figures are included with the project results.

### Test-set metrics

![Accuracy, precision, recall, F1-score and ROC-AUC by model](results/figures/fig_r1_metrics.png)

### ROC curves

![ROC curves for the four classifiers](results/figures/fig_r2_roc.png)

### Confusion matrices

![Test-set confusion matrices for all four classifiers](results/figures/fig_r3_confusion.png)

### Feature importance

![XGBoost permutation feature importance](results/figures/fig_r4_importance.png)

### Robustness checks

![Accuracy under the random split, feature ablations and domain-grouped split](results/figures/fig_r5_robustness.png)

## Dataset and features

The source is Prakash Pugazhandhi's [Phishing URL Detection Dataset on Kaggle](https://www.kaggle.com/datasets/prakashpugazhandhi/phishing-url-detection-dataset), published under CC0. The repository includes both `data/balanced_dataset.csv` and its source archive, `data/dataset.zip`.

The model uses 14 numeric URL and domain features, including URL length and entropy, digit and punctuation counts, HTTPS/IP/address indicators, and keyword presence. The `tld` field is frequency-encoded using training data only. URL and domain text are not supplied directly to the classifiers.

## Reproduce the experiments

The experiments were run with Python 3.13. Install the pinned dependencies in a virtual environment:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Run the complete experiment pipeline from the repository root:

```powershell
python scripts/phishing_ml.py
```

The pipeline writes metrics, feature-importance data, timing information, and figures under `results/`. To rebuild the IEEE-format Word report from the saved results:

```powershell
python scripts/build_report.py
```

By default, the report builder writes `phase 1.docx` in the repository root. Running it will replace that file.

## Repository contents

```text
data/        Dataset CSV and source archive
diagrams/    Editable methodology diagram and rendered image
results/     Experiment metrics, validation data, logs and figures
scripts/     Training, evaluation, report and reference-verification scripts
phase 1.docx IEEE-format study report
```

## Method and limitations

- Hyperparameter tuning and TLD frequency encoding use training data only.
- Model selection uses cross-validation on training data; final random-split scores use an untouched test set.
- A second domain-grouped split tests performance on websites withheld from training.
- Feature ablations remove `tld` and `https_flag` in separate experiments.
- Dataset labels are assumed to be correct. No independent relabeling or cross-dataset validation was performed.
- The detector uses URL-derived features only; it does not inspect page content, DNS, WHOIS, certificates, or network traffic.

## Citation

P. Pugazhandhi, “[Phishing URL Detection Dataset: 242K URLs with Engineered Features for Phishing Detection](https://www.kaggle.com/datasets/prakashpugazhandhi/phishing-url-detection-dataset),” Kaggle, version 1, 2026. Dataset licensed under CC0.

For the study methods, model settings, and complete discussion, see [`phase 1.docx`](<phase 1.docx>).
