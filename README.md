# ML-NIDS: leak-safe network intrusion detection at 44-million-flow scale

Big Data Analytics course project, IAUCTB, Fall 2026.
Instructor: Dr. Reza Ravanmehr · TA: Ms. Mina Mashayekhi · Team: Iman Nazer Masouleh, Taha Afshari.

We train Decision Tree, Random Forest and XGBoost models with PySpark 4.0 on **BCCC-CSE-CIC-IDS2018** (48.2M flows) for two tasks: attack or benign (binary), and which of 10 classes (multi-class). Along the way we found that 18 timing columns secretly store each flow's capture time, which let the models read the attack from the date. The final results are on a leak-safe set of 46 features.

## Results (XGBoost, leak-safe 46 features)

| Test | Binary macro-F1 | Multi-class macro-F1 | Benign false alarms (binary) |
|---|---|---|---|
| test_balanced (471,686 flows) | 0.9993 | 0.8263 | 0.04% |
| test_natural (2,213,358 flows, real mix) | 0.9987 | 0.8068 | 0.05% |
| All held-out flows (41,630,335) | 0.9985 | 0.8071 | 0.04% |

- The leak inflated multi-class macro-F1 on natural traffic from 0.81 to 0.93. Binary detection did not need it.
- Multi-class errors sit in flows whose feature vector is identical to another class (Bot ↔ HOIC, SlowHTTP ↔ FTP, Benign → Slowloris). On held-out flows with never-seen vectors, multi-class reaches 0.948.

Every number, with its source file: [`docs/RESULTS_FACT_SHEET.md`](docs/RESULTS_FACT_SHEET.md).

## The story in four rounds

1. **Domain 42** – 42 features chosen by networking knowledge. 16.5% of train rows collide with another class; binary 0.9577, multi 0.8437.
2. **Domain 50** – 8 more columns; scores jump to 0.9995 / 0.9926. Too good.
3. **Leak found** – decision-tree thresholds such as `fwd_packets_IAT_max <= 1518812571.91` are dates (Fri 16 Feb 2018, 20:22 UTC). Short flows have no packet gap, so the IAT columns hold the capture time, and each attack was recorded on a single day.
4. **Leak-safe 46** – the 4 timestamp columns are removed; a day test confirms the clock is gone (day accuracy 0.346 → 0.204, chance 0.102).

![Pipeline](figures/pipeline.png)

## Repository

```
├── README.md
├── PROJECT_PLAN.md            phases, decisions and run log
├── requirements.txt
├── notebooks/                 v1 pipeline (Round 1 and Round 2), run in order 00 → 05
│   └── archive/               original run notebooks with outputs; input to notebooks_v2/_shared/build.py
├── notebooks_v2/              v2 leak-safe re-run, run in order v2_00 → v2_05
│   ├── build_v2.py            generates the v2 notebooks
│   └── _shared/               notebook builders and evaluation helpers
├── reports/                   v1 result tables (CSV) and decision-tree rules
├── reports_v2/                v2 result tables: leak audit, day test, final results, full test
├── figures/                   EDA plots, confusion matrices, importance plots, pipeline diagram
├── docs/
│   ├── RESULTS_FACT_SHEET.md  all numbers in one page
│   ├── report/                final report in English and Persian (PDF, Markdown and Word)
│   ├── PROJECT_EXPLAINED_FA.md  the whole project explained in Persian
│   ├── PHASE_4A_FEATURE_SELECTION.md (+ .docx)  the Domain 42 feature choice
│   └── V2_PROMPT.md           the work brief for the v2 re-run
└── presentation/              slide deck (35 slides) as an animated web page and a PDF
```

`reports_v2/v1_vs_v2.csv` is the before-and-after table. `reports/*data*` files belong to an earlier 58-feature experiment that was dropped from the final story; they are kept for the record.

## How to run

1. Open a notebook in Google Colab (each has an "Open in Colab" badge) with an L4 GPU runtime.
2. The first cell installs `pyspark==4.0.*`, `xgboost` and `huggingface_hub`, mounts Google Drive and uses `MyDrive/Big Data/Project/ML-NIDS` as the project folder.
3. `notebooks/00_setup` downloads the dataset from Hugging Face (`init5iv3/BCCC-CSE-CIC-IDS2018`) and checks the row counts; `02_clean` writes the cleaned parquet cache to Drive.
4. For the final results run `notebooks_v2/` in order. Each notebook writes its CSVs to the Drive `v2/reports` folder; the copies here are those outputs.

Data and parquet files are not stored in this repository (`.gitignore`).

## Report

Final report: [English](docs/report/REPORT_EN.md) · [فارسی](docs/report/REPORT_FA.md) (Word copies alongside).

Full report with every model, setting and confusion matrix (PDF): [English](docs/report/ML-NIDS%20Report%20EN.pdf) · [فارسی](docs/report/ML-NIDS%20Report%20FA.pdf).

## Presentation

35 slides (30 plus 5 backup), in [`presentation/`](presentation/):

- [ML-NIDS Presentation.pdf](presentation/ML-NIDS%20Presentation.pdf): opens directly on GitHub.
- [ML-NIDS Presentation.html](presentation/ML-NIDS%20Presentation.html): animated version. Download it and open it in a browser; it works offline and by touch.

## Reference

Shafi, M., Lashkari, A. H., & Roudsari, A. H. (2025). *Toward Generating a Large Scale Intrusion Detection Dataset and Intruders Behavioral Profiling Using Network and Transportation Layers Traffic Flow Analyzer (NTLFlowLyzer).* Journal of Network and Systems Management, 33, 44.
