# ML-NIDS: Machine Learning-Based Network Intrusion Detection System

**طراحی و پیاده‌سازی سیستم تشخیص نفوذ شبکه مبتنی بر یادگیری ماشین بر روی کلان‌داده‌های ترافیک شبکه**

| | |
|---|---|
| **Course** | Big Data Analytics (Master's), Fall 2026 / پاییز ۱۴۰۵ |
| **University** | Islamic Azad University, Central Tehran Branch |
| **Instructor** | Dr. Reza Ravanmehr |
| **Teaching Assistant** | Ms. Mina Mashayekhi |
| **Team** | Iman Nazer Masouleh, Taha Afshari |
| **Final deadline** | Tuesday, December 22, 2026: report, repo and presentation |

> **Status: project completed.** Submitted on December 22, 2026 (commit `231837f`). Final model: XGBoost on the leak-safe 46 features. Final numbers: [`docs/RESULTS_FACT_SHEET.md`](docs/RESULTS_FACT_SHEET.md).
>
> This file is kept as the working plan and run log. It was closed on December 23, 2026: each box that was still open now says what happened. Of those 41 boxes, 17 were done and are ticked; 24 stay open with a note ("not done", "partly done" or "replaced by").
>
> - **Saved outputs:** `notebooks/03_features` and seven notebooks in `notebooks/archive/` have them. The v2 notebooks have none; their results are the CSV files in `reports_v2/`.
> - **Planned but never created:** `src/`, `models/README.md`, `data/README.md`, `05_models.ipynb`, `06_evaluation.ipynb`, `07_interpretation.ipynb`, `model_comparison.csv`, `training_times.csv`, `dt_rules.txt`, `importance_rf.png` and `importance_xgb.png`. The real file tree is in the [README](README.md).

## 1. Abstract

This project builds a scalable PySpark pipeline that analyzes the BCCC-CSE-CIC-IDS2018 network-flow dataset (48,182,782 flows, 323 columns, 14 labels) and trains tree-based machine-learning models to detect malicious traffic. We solve two tasks: binary detection (Benign vs. Attack) and multi-class attack classification. The pipeline runs on Google Colab with PySpark MLlib. It covers leakage-free preprocessing, feature selection that ranks and marks the most useful flow features, and imbalance-aware training of Decision Tree, Random Forest and XGBoost models. Models are compared on per-class Recall, macro-F1 and False Positive Rate rather than accuracy.

---

## 2. Objectives and Success Metrics

### 2.1 Objectives

| ID | Objective |
|---|---|
| O1 | **Binary detection:** classify each flow as `Benign` (0) or `Attack` (1). |
| O2 | **Multi-class classification:** identify the attack family of each flow. |
| O3 | **Feature selection:** produce a marked list of the features most useful for detecting attacks, overall and per attack. |
| O4 | **Scalability:** process the full 48M-row dataset with Spark and record runtimes for each pipeline stage. |
| O5 | **Interpretability:** extract If-Then rules (Decision Tree) and feature importances (RF, XGBoost). |

### 2.2 Label Distribution (measured)

| Label | Flows | Share |
|---|---:|---:|
| Benign | 43,092,133 | 89.43% |
| DDoS_HOIC | 2,164,586 | 4.49% |
| DoS_HULK | 1,824,450 | 3.79% |
| DDoS_LOIC_HTTP | 289,527 | 0.60% |
| Bot | 286,099 | 0.59% |
| Brute_Force_FTP | 193,360 | 0.40% |
| Brute_Force_SSH | 188,444 | 0.39% |
| DoS_SlowHTTP | 105,550 | 0.22% |
| DoS_Golden_Eye | 29,485 | 0.06% |
| DoS_Slowloris | 8,269 | 0.02% |
| Brute_Force_Web | 536 | <0.01% |
| Brute_Force_XSS | 232 | <0.01% |
| SQL_Injection | 106 | <0.01% |
| Infiltration | 5 | <0.01% |

**Class decisions for multi-class:**
- Exclude `Brute_Force_Web`, `Brute_Force_XSS`, `SQL_Injection` and `Infiltration` (879 flows in total), exactly as the dataset authors did: these classes are kept in the files but excluded from analysis because they have too few flows (Shafi et al. 2025, Sect. 3.1).
- Result: **10 classes** (Benign + 9 attacks), the same set as the paper's Table 6, so our results can be compared directly with the published model.
- Note: the paper's Table 2 lists SlowHTTP = 289,527 and DDoS LOIC = 105,550; our data has the reverse. Our EDA behavior (SlowHTTP: 100% incomplete handshakes) fits the data labels, so we treat the paper table as a likely typo and mention it in the report.

### 2.3 Metrics

| Metric | Task | Why we use it |
|---|---|---|
| Precision (per class) | Both | Shows how many of the alerts raised for a class are correct. |
| Recall (per class) | Both | Shows how many of the real attacks were caught. This is the main security metric. |
| F1 (per class) | Both | Balances Precision and Recall for each class. |
| **Macro-F1** | Both | Weights every class equally, so rare attacks count as much as Benign. **Primary model-selection metric.** |
| False Positive Rate (Benign) | Both | Benign flows flagged as attacks, i.e. false alarms. Must be measured on the natural-distribution test set. |
| ROC-AUC | Binary | Ranking quality across all thresholds. |
| PR-AUC | Binary | More informative than ROC-AUC when positives are rare. |

### 2.4 Why Accuracy Misleads

A model that predicts `Benign` for every flow scores **89.4% accuracy** and detects zero attacks. Accuracy is dominated by the majority class, so it hides failure on exactly the classes that matter. We report accuracy only for completeness. Model selection uses macro-F1, and we also report per-class Recall and FPR.

### 2.5 Success Targets

| Target | Binary | Multi-class |
|---|---|---|
| Macro-F1 on balanced test set | ≥ 0.95 | ≥ 0.85 |
| Recall per class on balanced test set | ≥ 0.95 | ≥ 0.80 for classes with ≥ 1,000 test flows |
| FPR on natural-distribution test set | ≤ 1% | ≤ 1% |

---

## 3. Tech Stack

| Tool | Purpose | Version note |
|---|---|---|
| Google Colab | Compute. CPU runtime (2 vCPU, ~12 GB RAM) for writing code on samples; **L4 GPU runtime** (more RAM and cores) for heavy runs | L4 uses paid compute units every connected minute. Sessions are temporary. |
| Java (OpenJDK) | Runtime for Spark | Colab ships OpenJDK 21. |
| PySpark (MLlib, Spark SQL) | Distributed processing and ML | `pyspark==4.0.*`. Spark 4 officially supports Java 21. Do **not** use 3.5 on Java 21. |
| xgboost (`xgboost.spark`) | XGBoost estimator inside Spark | Latest; `SparkXGBClassifier`. On L4: `device="cuda"`, `num_workers=1`. The only part of the pipeline that uses the GPU (MLlib is CPU-only). |
| pandas, matplotlib, seaborn | Small result tables and charts | Use only on aggregated or sampled data. |
| Google Drive | Persistent storage: processed data, models, reports (**not** the raw chunks) | Path: `MyDrive/Big Data/Project/ML-NIDS`. |
| GitHub (repo `ml-nids`) | Version control for notebooks, code, result tables and figures | Notebooks committed with outputs. Edit `.md` files on GitHub, not in Drive. |
| Hugging Face Hub (`huggingface_hub`) | **Main source** of the 12 parquet chunks, downloaded each session | `hf download` CLI; verify row counts after download. |

---

## 4. Repository Structure

> Planned structure. The real one is in the [README](README.md).

```text
ml-nids/
├── README.md                  # project summary + how to run
├── PROJECT_PLAN.md            # this file
├── .gitignore                 # ignores data/, models/*, *.parquet
├── notebooks/
│   ├── 00_setup.ipynb          # Phases 0–1
│   ├── 01_eda.ipynb            # Phase 2
│   ├── 02_clean.ipynb          # Phase 3
│   ├── 03_features.ipynb       # Phase 4b (Phase 5 splits are in 02_clean)
│   ├── 04_models.ipynb         # Phase 6, Rounds 1-2, both tasks
│   ├── 04b_ambiguity_check.ipynb # Round 1 ceiling check
│   ├── 05_evaluate.ipynb       # Phase 7: test sets, confusion matrices, paper comparison
│   ├── archive/                # earlier versions with their run outputs
│   ├── 05_models.ipynb         # Phase 6
│   ├── 06_evaluation.ipynb     # Phase 7
│   └── 07_interpretation.ipynb # Phase 8
├── src/
│   ├── config.py              # paths, seed, label maps, column lists
│   ├── spark_session.py       # get_spark()
│   ├── data_io.py             # verified copy from Drive, read/write helpers
│   ├── cleaning.py
│   ├── features.py
│   └── evaluate.py
├── data/                      # NOT committed (raw + processed live on Drive)
│   └── README.md              # where the data comes from and how to fetch it
├── reports/                   # CSV summaries: quality, feature report, metrics
├── figures/                   # PNG charts for report and slides
└── models/                    # NOT committed (saved to Drive); README only
```

`.gitignore` additions:

```text
data/
*.parquet
models/*
!models/README.md
```

**Branching:**
- `main` must always be runnable.
- Do each phase on a branch named `phase-N-<name>` (e.g. `phase-3-clean`).
- Merge to `main` through a Pull Request reviewed by the other teammate.
- In Colab, use *File → Save a copy in GitHub* and pick the branch.

---

## 5. Phases

> Week numbering: W1 = Nov 22–28, 2026. Status as of Dec 8 is marked with [x]. Dates revised on Dec 8 (Phase 3 started 5 days late).

> **Scope for the Dec 22 deadline**
> - Tuning: `TrainValidationSplit` only, ≤ 6 parameter combinations per model. No `CrossValidator`.
> - MLlib `GBTClassifier` baseline: dropped.
> - Experiment B (domain 42 vs. data-driven vs. all features): keep. Experiment A (`dst_port`): only if time allows.
> - Feature selection runs on the train split (~2.5M rows), not the full data.
> - Each owner writes their report section the same week they finish the phase.
> - Code freeze Dec 19 (end of day): after that, only fixes, no new experiments.

### Phase 0: Setup
**Goal:** a working, reproducible Colab + Spark environment and a shared workspace.
**Owner:** Iman | **Weeks:** W1 (done)

- [x] Create private GitHub repo `ml-nids`, add folders and `.gitignore`
- [x] Add Taha as a collaborator and confirm his access
- [x] Create the Drive folder `ML-NIDS/` with `dataset/`, `processed/`, `models/`, `reports/`; share it with Taha as Editor
- [x] Taha: add a shortcut to the shared folder in his own My Drive; set `BASE = "/content/drive/MyDrive/ML-NIDS"`
- [x] Verify the runtime (`nproc`, `free -h`, `df -h`, `java -version`)
- [x] Install `pyspark==4.0.*`, `xgboost`, `huggingface_hub`
- [ ] Move setup code into `src/spark_session.py` and `src/data_io.py` → **Replaced by** a shared setup cell in every notebook and the helpers in `notebooks_v2/_shared/`.
- [ ] Create branch protection on `main` (PR required) → **Not done.**

```python
from pyspark.sql import SparkSession

import os
ram_gb = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") // 2**30
cores = os.cpu_count()
spark = (SparkSession.builder
         .appName("ML-NIDS")
         .master("local[*]")
         .config("spark.driver.memory", f"{int(ram_gb * 0.75)}g")   # fits CPU and L4 runtimes
         .config("spark.sql.shuffle.partitions", str(cores * 4))
         .config("spark.driver.maxResultSize", "2g")
         .getOrCreate())
```

**Deliverables:** `00_setup.ipynb`, working repo, shared Drive folder.

### Phase 1: Data Acquisition and Loading
**Goal:** load all 12 parquet chunks into Spark reliably every session.
**Owner:** Iman | **Weeks:** W1 (done)

- [x] Upload the 12 chunks (~16.8 GB) to `ML-NIDS/dataset/` on Drive
- [x] Copy the chunks to local disk `/content/data` at session start; never read from the Drive mount directly
- [x] Verify each copy: size must match the Drive file and the file must end with the `PAR1` footer; re-copy on mismatch
- [x] Read with Spark; confirm 48,182,782 rows and 323 columns
- [x] Save `label_counts.csv` to `reports/`
- [x] Switch the data source to Hugging Face (`hf download init5iv3/BCCC-CSE-CIC-IDS2018 --repo-type dataset --local-dir /content/data --include "*.parquet"`) and verify the 12 row counts
- [x] After verification: delete `dataset/` from Drive and empty the trash (Drive was full; result files stopped syncing)

```python
import glob, os
import pyarrow.parquet as pq
EXPECTED = {"chunk_01": 8431079, "chunk_02": 1245697, "chunk_03": 1230805, "chunk_04": 460,
            "chunk_05": 8141319, "chunk_06": 3691496, "chunk_07": 414, "chunk_08": 9301040,
            "chunk_09": 4227353, "chunk_10": 4340698, "chunk_11": 2167183, "chunk_12": 5405238}
files = {os.path.basename(p)[:-8]: p
         for p in glob.glob("/content/data/**/chunk_*.parquet", recursive=True)}
for name, n in EXPECTED.items():
    assert name in files and pq.ParquetFile(files[name]).metadata.num_rows == n, name
df = spark.read.parquet(*sorted(files.values()))   # 48,182,782 rows
```

**Deliverables:** `00_setup.ipynb`, `reports/label_counts.csv`.

### Phase 2: Exploratory Data Analysis
**Goal:** understand data quality and class structure before transforming anything.
**Owner:** Taha (Iman ran the first pass) | **Weeks:** W1–W2, finish by **Dec 2**

- [x] Class distribution bar chart (log scale) and Benign-vs-Attack pie chart
- [x] Single-pass quality scan: non-numeric strings, NaN, ±inf and nulls per column → `quality_report.csv`
- [x] Incomplete-handshake share per label → `handshake_by_label.csv`
- [x] Medians of key features per label and box plots from a stratified sample (~2,000 per class)
- [x] Review all charts and tables; write 5–8 findings in the notebook
- [x] ~~Count exact duplicate rows~~ → moved to Phase 3 (deduplication step records rows before/after)
- [x] ~~Correlation heatmap~~ → moved to Phase 4 (correlation filter)
- [x] ~~Constant / near-constant columns~~ → moved to Phase 4 (variance filter)
- [x] Result tables in `reports/`, charts in `figures/` on GitHub

**Deliverables:** `01_eda.ipynb`, `reports/*.csv`, `figures/*.png`, written findings.

### Phase 3: Cleaning and Preprocessing
**Goal:** a clean, numeric, leakage-free dataset with binary and multi-class labels.
**Owner:** Iman | **Weeks:** W3, cleaned parquet on Drive by **Dec 10**

- [x] Drop leakage/ID columns: `flow_id`, `timestamp`, `src_ip`, `dst_ip`, `src_port`
- [x] Decide on `dst_port`: drop it by default; run the with/without experiment in Phase 7 if time allows
- [x] Add a flag `incomplete_handshake` = 1 where `handshake_duration == "not a complete handshake"`
- [x] Convert the 18 string-typed numeric columns to double with `try_cast` (non-numeric text becomes null)
- [x] Replace ±inf, NaN and null with one sentinel (`-1e9`) that is lower than every real value; `-1` is not safe because skewness and `delta_start` can be negative
- [x] **Do not drop columns for having many missing values.** The paper (Sect. 5.6) shows the new NTLFlowLyzer features (skewness, CoV, delta) dominate the most informative features; Phase 4 decides which columns stay
- [x] Check `protocol`: 100% TCP on the 1% sample → dropped
- [x] Exclude the 4 small classes (`Brute_Force_Web`, `Brute_Force_XSS`, `SQL_Injection`, `Infiltration`) → 10 classes
- [x] Create `is_attack` (binary) and `label_idx` (multi-class, via `StringIndexer`)
- [x] Remove exact duplicates; record rows before and after; count rows with identical features but different labels (label noise)
- [x] Write the cleaned data to parquet; save a row-count summary to `reports/cleaning_summary.csv`

```python
from pyspark.sql import functions as F
IDS = ["flow_id", "timestamp", "src_ip", "dst_ip", "src_port", "dst_port"]
EXCLUDED = ["Brute_Force_Web", "Brute_Force_XSS", "SQL_Injection", "Infiltration"]  # Shafi et al. 2025, Sect. 3.1
df = (df.drop(*IDS)
        .filter(~F.col("label").isin(EXCLUDED))
        .withColumn("is_attack", (F.col("label") != "Benign").cast("int"))
        .withColumn("incomplete_handshake",
                    (F.col("handshake_duration") == "not a complete handshake").cast("int")))
```

**Results (Dec 9):** 48,182,782 → 44,302,493 rows, 318 columns. 879 rows of the 4 small classes excluded; 3,879,410 exact duplicates removed (3,879,172 of them Benign, about 9% of Benign); 0 rows with identical features but different labels; lowest real value −33,264,237, so the `-1e9` sentinel is safe; `protocol` 100% TCP → dropped. Full cleaned data checkpointed to Drive `processed/clean` (20 GB).

**Deliverables:** `02_clean.ipynb`, `src/cleaning.py`, `reports/cleaning_summary.csv`.

### Phase 4: Feature Selection
**Goal:** choose the features the models use, first from domain knowledge (4a), then from the data (4b), and mark which features detect which attacks.
**Owner:** Taha | **Weeks:** 4a done Dec 10; 4b after Round 1 of Phase 6, by **Dec 16**

**Order agreed on Dec 10:** Round 1 of the models uses Taha's 42 domain features. Phase 4b then selects features from the data, Round 2 uses that set, and Phase 7 compares the sets.

**Phase 4a: domain selection (done)**
- [x] 42 features chosen from attack behavior, grouped in 14 feature families, with a per-class description → `docs/PHASE_4A_FEATURE_SELECTION.md` (Word copy: `docs/Phase_4a_Feature_Selection_domain.docx`)
- [x] Reviewed Dec 10: 25 names corrected to the real columns, class descriptions corrected to match the EDA, invented examples replaced by measured medians, unverified paper claims marked (section 5 of the document)
- [x] Frozen list → `reports/features_domain42.csv` (`fwd_init_win_bytes` flagged as a lab artifact)

**Phase 4b: data-driven selection (`notebooks/03_features.ipynb`, CPU High-RAM)**

**Run Dec 15** (with the full re-run of Phases 0–5 and Round 1, all results identical to the first run): 316 columns → **58 kept** (8 data + domain, 32 data only, 18 domain with low importance), 258 dropped. 16 of the domain 42 dropped (11 low importance, 5 correlated). `fwd_init_win_bytes` ranks 7th. Output: `reports/feature_report.csv`, `figures/feature_importance.png`, `figures/feature_attack_heatmap.png`. Still to do: write-down, and re-run `04b` with the kept list.
- [x] Variance filter: drop constant columns (`stddev == 0`) → Done in `03_features` (step 1).
- [x] Correlation filter on a stratified sample (~20k rows per class, sentinel `-1e9` treated as missing): for each pair with |r| > 0.95, drop one (a domain feature is kept over a non-domain one) → Done in `03_features` (step 2).
- [x] Rank the remaining features with Random Forest `featureImportances` (10 classes), cross-checked with an ANOVA F-test → Done in `03_features` (step 3).
- [x] Per-attack relevance: one-vs-Benign RFs, top 10 features per attack → Done in `03_features` (step 4).
- [x] Compare with the domain 42: chosen by both = keep; data only = add; domain only with no importance = drop or keep with a reason → Done in `03_features` (step 5).
- [x] `reports/feature_report.csv` with columns `column | status | reason | in_domain_42 | importance_rank | anova_rank | top_attacks`
- [x] Charts: `feature_importance.png` (top 20, domain features highlighted) and `feature_attack_heatmap.png`
- [ ] Update sections 2 and 4 of the Phase 4a document with the measured top features per class → **Not done.** The document still marks some values as "to do in Phase 4b".

**Deliverables:** `docs/PHASE_4A_FEATURE_SELECTION.md` (readable on GitHub), `docs/Phase_4a_Feature_Selection_domain.docx`, `reports/features_domain42.csv`, `notebooks/03_features.ipynb`, `reports/feature_report.csv`, the two figures.

### Phase 5: Handling Imbalance and Splitting
**Goal:** training data that fits in Colab memory and does not let Benign dominate, plus honest test sets.
**Owner:** Iman | **Weeks:** W3, splits on Drive by **Dec 12**

- [x] Note for the report: the paper used 6M Benign + all attack flows with a 70/30 split; we use less Benign because of Colab memory, and 70/15/15 because we need a validation set for tuning
- [x] Hold out a natural-distribution test set first (2–5M rows, ~89/11 mix) and never touch it before Phase 7
- [x] Build the working set with `sampleBy("label", fractions, seed=42)`:
  - keep all rows of the small classes
  - cap `DDoS_HOIC` and `DoS_HULK` at ~300k each
  - Benign ~1–1.5M
- [x] Split the working set 70/15/15 within each class → `train`, `val`, `test_balanced`
- [ ] Class-weight column (`weightCol`) computed from `train` at the start of Phase 6: `total / (k × count_c)`; also test a square-root-softened version → **Partly done.** Weights from `train` are used in every model; the square-root version was coded (`SQRT_WEIGHTS`) but never run.
- [x] Save all splits to `ML-NIDS/processed/splits` on Drive as one parquet partitioned by `split` (runs in `02_clean.ipynb`, same session as cleaning, because the full cleaned data only exists on Colab's local disk)
- [x] Record class counts for every split in `reports/split_summary.csv`
- [x] SMOTE is **not used**:
  - Spark has no native implementation
  - synthetic flows in a ~40-dimensional space built from a few hundred real samples are unreliable
  - the dataset is large enough that undersampling plus class weights covers the need

```python
counts = {r["label"]: r["count"] for r in train.groupBy("label").count().collect()}
total, k = sum(counts.values()), len(counts)
w = {c: total / (k * n) for c, n in counts.items()}
mapping = F.create_map([F.lit(x) for kv in w.items() for x in kv])
train = train.withColumn("weight", mapping[F.col("label")])
```

**Results (Dec 9):** train 2,200,939 / val 471,219 / test_balanced 471,686 rows (working set), test_natural 2,213,358 rows (5% of all cleaned flows, 11.5% attacks). Smallest class in train: DoS_Slowloris 5,542.

**Deliverables:** Step 7 of `02_clean.ipynb`, parquet splits on Drive, `reports/split_summary.csv`.

### Phase 6: Modeling
**Goal:** train and tune DT → RF → XGBoost for both tasks.
**Owner:** Both (Iman: binary, Taha: multi-class) | **Weeks:** W4, all models saved by **Dec 20**

- [x] **Round 1 (by Dec 15):** train DT, RF and XGBoost on the domain 42 (`reports/features_domain42.csv`), binary and multi-class. Done Dec 12:
  - with `fwd_init_win_bytes`: best binary XGB macro-F1 0.9575 (Benign FPR 8.7%); best multi XGB 0.8452 (FPR ~9.5%) → `reports/val_results_domain42_{binary,multi}.csv`
  - without it (RF only, 41 features): binary 0.9560, multi 0.8240 (GoldenEye F1 1.0 → 0.873) → `reports/val_results_domain42_nowin_{binary,multi}.csv`
  - all models hit the same ceiling (HOIC and SSH recall ~0.50). Cause found Dec 12 (`notebooks/04b_ambiguity_check.ipynb`, `reports/ambiguity_by_class.csv`): on the domain 42, about half of DDoS_HOIC (0.499), Brute_Force_SSH (0.499) and Bot (0.501) train rows, plus 9.4% of Benign, have exactly the same feature values as rows of other classes (one shared group across Benign, Bot, SSH, HOIC and HULK). Removing `fwd_init_win_bytes` changes nothing. On all 316 cleaned features no row is ambiguous.
  - consequence for Phase 4b / Round 2: the data-driven set must keep the features that separate these rows, otherwise Round 2 hits the same ceiling; check that they are not leaky (time or ID-like)
- [x] **Round 2 (by Dec 20):** retrain on the Phase 4b data-driven set (`status = kept` in `reports/feature_report.csv`). Done Dec 16 (val, `reports/val_results_data*.csv`):
  - 58 features: binary XGB macro-F1 0.9997 (Benign FPR 0.04%), DT 0.9995, RF 0.9987; multi-class XGB 0.9988 (FPR 0.05%, every class F1 >= 0.989), DT 0.9862, RF 0.9696
  - without both window columns (56 features, RF): binary 0.9918 (FPR 1.6%, up from 0.17%), multi-class 0.9692 (same as with them, 0.9696); DoS_Slowloris F1 drops to 0.77, DDoS_HOIC 0.96, Bot 0.975
  - the Round 1 ceiling is gone; the window columns help mainly for Benign vs attack. Still to check on test sets (Phase 7), and why the header-byte features separate the classes (TCP options can also be OS-specific)
- [ ] Assemble the features of each round with `VectorAssembler` inside a `Pipeline` → **Replaced by** using `VectorAssembler` directly, without a `Pipeline`.
- [x] **Decision Tree** (`DecisionTreeClassifier`, `weightCol`): baseline; tune `maxDepth` and `minInstancesPerNode` → 4 settings: `reports*/val_results_*.csv`.
- [ ] **Random Forest** (`RandomForestClassifier`, `weightCol`): tune `numTrees`, `maxDepth` and `featureSubsetStrategy` → **Partly done.** `numTrees` and `maxDepth` were tuned (4 settings); `featureSubsetStrategy` stayed at `sqrt`.
- [x] **XGBoost** (`SparkXGBClassifier`): → 4 settings. Both tasks use `weight_col`; `scale_pos_weight` was replaced by it.
  - binary: use `scale_pos_weight = n_benign / n_attack`
  - multi-class: use `weight_col="weight"` (`scale_pos_weight` applies to binary only)
- [ ] Tune with `TrainValidationSplit` on `val`, ≤ 6 combinations per model → **Replaced by** a manual grid of 4 settings per model, chosen by macro-F1 on `val`.
- [ ] Run training on the L4 runtime; start long runs overnight; save each model to Drive in the same cell → **Partly done.** XGBoost ran on the L4 GPU. Only the best setting of each model was saved, and overnight runs are not recorded.
- [x] Log the training time of every model → Column `train_minutes` in `reports*/val_results_*.csv`.
- [ ] Save the fitted pipelines to `ML-NIDS/models/` on Drive → **Replaced by** saving the best models and the label indexer. They are no longer on Drive.

```python
from xgboost.spark import SparkXGBClassifier
xgb = SparkXGBClassifier(features_col="features", label_col="label_idx",
                         weight_col="weight", num_workers=1,
                         device="cuda",   # L4 GPU; remove on a CPU runtime
                         tree_method="hist", max_depth=8, n_estimators=300)
model = xgb.fit(train_vec)
model.write().overwrite().save(f"{BASE}/models/xgb_multiclass")
```

**Deliverables:** `05_models.ipynb`, saved models on Drive, `reports/training_times.csv`.

### Phase 7: Evaluation and Comparison
**Goal:** compare all models fairly and measure realistic false-alarm rates.
**Owner:** Iman | **Weeks:** W5, done by **Dec 24**

- [x] Score every model on `test_balanced` and on `test_natural` → `reports/test_results.csv`, `reports_v2/test_results.csv`. The failed `domain50_timefix` run was scored on `val` only.
- [x] Report per class: Precision, Recall, F1; overall: macro-F1, weighted-F1, FPR (Benign); binary only: ROC-AUC, PR-AUC → Same two files.
- [x] Confusion-matrix heatmaps (normalized by row) for the best binary and the best multi-class model → v1 rounds: `figures/cm_*.png`. Final model: Figures 1 and 2 of the report, counts in `reports_v2/confusion_matrices.csv`.
- [ ] Build the comparison table: model × task × macro-F1 × min class Recall × FPR × train time → **Replaced by** `test_results.csv` (scores) and `train_minutes` in `val_results_*.csv` (times).
- [ ] Experiment B: compare three feature sets on the same models (metrics and runtime): domain 42 (Round 1), data-driven (Round 2), all ~316 cleaned features → **Partly done.** Domain 42, the data-driven 58, domain 50 and the leak-safe 46 were compared. No model was trained on all 316 features.
- [ ] Experiment A (if time allows): with vs. without `dst_port` → **Not done.**
- [ ] Scalability notes: runtime of each pipeline stage; how it would change on a cluster (only `master` and resource configs change) → **Not done.** Only training and scoring times were saved.
- [x] Error analysis: which classes get confused, and why → `docs/RESULTS_FACT_SHEET.md`, sections 6 and 7.
- [x] Compare our per-class F1 with the paper's Table 6 (Benign 0.94, Bot 0.99, HULK 0.84, GoldenEye 0.93, LOIC-HTTP 0.90, SlowHTTP 0.92, Slowloris 0.97, HOIC 0.93, FTP 0.99, SSH 0.98) → `docs/RESULTS_FACT_SHEET.md`, section 10.

```python
from pyspark.ml.evaluation import MulticlassClassificationEvaluator as MCE
ev = MCE(labelCol="label_idx", predictionCol="prediction")
f1_per_class = [ev.setMetricName("fMeasureByLabel").setMetricLabel(float(i))
                  .evaluate(pred) for i in range(10)]
macro_f1 = sum(f1_per_class) / len(f1_per_class)
recall_per_class = [ev.setMetricName("recallByLabel").setMetricLabel(float(i))
                      .evaluate(pred) for i in range(10)]
benign_fpr = ev.setMetricName("falsePositiveRateByLabel") \
               .setMetricLabel(0.0).evaluate(pred)
```

> Note: MLlib's `"f1"` metric is weighted, not macro. Use the mean of `fMeasureByLabel` as above. Check which index `StringIndexer` gave to `Benign` before using `setMetricLabel(0.0)`.

**Deliverables:** `06_evaluation.ipynb`, `src/evaluate.py`, `reports/model_comparison.csv`, confusion-matrix figures.


**Run Dec 16 (`notebooks/05_evaluate.ipynb`, outputs in `reports/test_results.csv`, `confusion_matrices.csv`, `paper_comparison.csv`, `figures/cm_*.png`):**
- Test scores match val for every model (no overfitting to val).
- Binary, data-driven XGB: macro-F1 0.9997 (test_balanced) / 0.9991 (test_natural), PR-AUC 1.000; on test_natural 795 of 1,958,923 Benign flows flagged (FPR 0.04%) and 15 of 254,435 attacks missed. Domain 42 XGB: 0.9577 / 0.8514, FPR 8.7%, PR-AUC 0.945.
- Multi-class, data-driven XGB: 0.9989 (test_balanced) / 0.9756 (test_natural). The drop on test_natural is DoS_Slowloris precision 0.63 (393 Slowloris flows vs ~2M Benign: a few hundred Benign flows labelled Slowloris); all other classes F1 >= 0.988. Domain 42 XGB: 0.8437 / 0.7442, with half of HOIC and SSH predicted as Bot.
- Without window columns (RF): binary 0.9918 / 0.9666 (FPR 1.6%), multi 0.9683 / 0.8602.
- Paper Table 6: data-driven XGB per-class F1 is at or above the paper for all 10 classes on test_balanced; domain 42 is below for Bot, Slowloris, HOIC and SSH.

**Round 3, Dec 19 (domain50 = domain 42 + 8 columns, `DROP_WIN = False`; main feature set from now on):**
- Ambiguity check: 0 ambiguous train rows (domain 42: 16.5%).
- Val: binary XGBoost 0.9995 (DT 0.9979, RF 0.9991); multi XGBoost 0.9920 (DT 0.9787, RF 0.9708).
- Test, XGBoost: binary 0.9995 / 0.9992 (balanced / natural), Benign FPR 0.03% (663 false alarms), 81 missed attacks, PR-AUC 1.000; multi 0.9926 / 0.9315.
- Multi on real traffic is lower than the 58 (0.9756): Benign flows labelled DoS_HULK (2,280), DoS_Slowloris (1,472) and Bot (460); Slowloris precision 0.21 on 393 flows.
- Paper Table 6: 9 of 10 classes at or above the paper; DoS_Slowloris 0.931 vs 0.97.
- `reports/val_results_domain50_multi.csv` was rebuilt from the printed log (save cell did not run before the runtime was deleted).
- Train/test overlap (`reports/train_test_overlap.csv`): test rows whose 50 feature values also appear in train: 4 of 471,686 (test_balanced), 39 of 2,213,358 (test_natural). Data-driven 58: 0.08% / 0.04%; domain 42: 17.7% / 13.7%.
### Phase 8: Interpretation
**Goal:** explain why the models make their decisions.
**Owner:** Taha | started Dec 18, done by **Dec 19**

> Dec 19: interpret the **domain50** models (main feature set). Raw inputs already on Drive: `reports/dt_rules_domain50_{binary,multi}.txt`, `reports/rf_importance_domain50_{binary,multi}.csv`. Also explain the multi-class test_natural errors (Benign → DoS_HULK 2,280, DoS_Slowloris 1,472, Bot 460).

- [x] Export the Decision Tree rules (`toDebugString`) and turn the top branches into readable If-Then rules → `reports_v2/dt_rules_v2_domain_*_top.txt`.
- [ ] Feature importance plots for RF and XGBoost; compare them with the Phase 4 ranking → **Partly done.** Random Forest plots exist (`figures/importance_v2_domain_*.png`); there is no XGBoost plot and no comparison with the Phase 4 ranking.
- [ ] Link the important features to attack behavior (e.g. SYN/IAT features for DoS, payload features for Brute Force) → **Partly done.** The Phase 4a document links the 42 chosen features to attacks; the final top features are listed but not explained per attack.
- [ ] Summarize interpretability vs. performance trade-offs across the three models → **Not done.**

**Deliverables:** `07_interpretation.ipynb`, `reports/dt_rules.txt`, `figures/importance_rf.png`, `figures/importance_xgb.png`.

### Phase 9: Final Report, Presentation and Repo Cleanup
**Goal:** submit a complete, reproducible project.
**Owner:** Both | report draft Dec 20, report final + slides + rehearsal Dec 21, submit and present **Dec 22**

- [x] Each owner writes their report section in the same week they finish the phase
- [x] Final report sections (English and Persian report drafts, Dec 21):
  - introduction
  - dataset and data challenges
  - architecture diagram
  - preprocessing
  - feature selection
  - imbalance handling
  - models
  - results
  - interpretation
  - limitations
  - future work
- [x] Slides (Dec 22): 35-slide deck (30 plus 5 backup) as an animated web page and a PDF in `presentation/`
- [ ] Rehearse twice (Dec 21); split speaking time evenly; prepare answers to likely questions (accuracy, leakage, sampling validity, single-node Spark) → **Not done.**
- [x] Repo cleanup (Dec 21):
  - `README.md` with results, repo map and run order; `docs/RESULTS_FACT_SHEET.md` with every number
  - notebooks committed, most of them without saved outputs (corrected Dec 23)
  - shared code lives in `notebooks_v2/_shared/` (no separate `src/`)
  - no data or model files in Git
- [ ] Tag the final commit `v1.0` → **Not done yet.** Planned with the `v1.0` release.

**Deliverables:** final report (PDF), slides, tagged repo.

---

## 6. Timeline

| Week | Dates | Iman | Taha | Milestone |
|---|---|---|---|---|
| W1 | Nov 22–28 | Phases 0, 1, 2 (first pass) | Repo/Drive access | Data loaded, EDA outputs saved ✅ |
| W2 | Nov 29–Dec 5 | EDA re-run on complete data, findings written | — | EDA done ✅ (cleaning slipped) |
| W3 | Dec 6–12 | Dec 8: switch to Hugging Face, free Drive. Phase 3 cleaning + Phase 5 splits **done Dec 9** ✅; write report: Data + Cleaning | Phase 4 code on 1% dev sample, then on `train` | **Dec 10: cleaned dataset; Dec 12: splits** (both done Dec 9) |
| W4 | Dec 13–20 | Round 1 binary on domain 42 (by Dec 15), then Round 2 binary on data-driven set | Round 1 multi-class on domain 42 (by Dec 15); Phase 4b `03_features.ipynb` (by **Dec 16**); Round 2 multi-class | **Dec 10: domain 42 frozen ✅; Dec 15: Round 1; Dec 16: data-driven set; Dec 20: all models saved** |
| W4 | Dec 16 | Phase 7 evaluation of all 16 models ✅ | — | Test results ✅ |
| W5 | Fri Dec 18 | Add domain50 (50-feature set) to the notebooks; ambiguity check | Phase 8: DT rules, importance plots | Option B or C decided (`domain50` proposal doc) |
| W5 | Sat Dec 19 | domain50 train + evaluate if the check passes; train/test overlap count | Finish Phase 8 | **Code freeze** |
| W5 | Sun Dec 20 | Report: data, cleaning, splits, models, results, limitations | Report: features, interpretation; start slides | Full report draft |
| W5 | Mon Dec 21 | Final report edit (PDF); README, tag `v1.0`; review slides | Slides 12–15 + backup set; review report | Report final; rehearse twice |
| — | **Tue Dec 22** | — | — | **Submit report + repo, present** |

**Critical path:** cleaning (Dec 10) → splits (Dec 12) → Round 1 models on domain 42 (Dec 15) → data-driven feature set (Dec 16) → Round 2 models (done Dec 16) → evaluation (done Dec 16) → code freeze (Dec 19) → report draft (Dec 20) → report + slides final (Dec 21) → submit and present (Dec 22). A delay in any of these moves every later date.

---

## 7. Task Split

| Area | Iman | Taha |
|---|---|---|
| Environment and data loading (Phases 0–1) | Lead | Review, reproduce on own account |
| EDA (Phase 2) | First pass | Lead: findings, duplicates, correlations |
| Cleaning (Phase 3) | Lead | Review PR |
| Feature selection (Phase 4) | Review PR | Lead |
| Sampling and splits (Phase 5) | Lead | Review PR |
| Modeling (Phase 6) | Binary task | Multi-class task |
| Evaluation (Phase 7) | Lead | Error analysis |
| Interpretation (Phase 8) | Review | Lead |
| Report (Phase 9) | Data, preprocessing, evaluation, results sections | Intro, features, interpretation sections |
| Slides (Phase 9) | Review | Build slides 1–15 |

---

## 8. Risks and Mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Tight schedule (5 days already lost by Dec 8) | Unfinished phases | Parallel tracks, fixed milestones (Dec 10 / 12 / 14 / 20 / 24), scope cuts in Section 5 |
| Drive storage full | Results written from Colab silently fail to sync (happened Dec 1) | Raw data from Hugging Face, not Drive; keep only small results on Drive; commit result files to GitHub |
| L4 compute units run out | No GPU/high-RAM runtime for training | Write code on CPU runtime with 1% sample; use L4 only for full runs; disconnect immediately after |
| Colab RAM (~12 GB on CPU runtime) | Out-of-memory crashes | Spark memory sized to 75% of RAM automatically; sample the data; select columns early; never call `toPandas()` on large data |
| Colab session limits and disconnects | Lost work mid-run | Save results to Drive after each step; split work into short notebooks; keep processed splits on Drive |
| Data size (16.8 GB parquet) | Slow scans | Compute many aggregates in one pass; rely on column pruning; use a 1% dev sample while writing code |
| Corrupted or incomplete data files | Read errors or silently missing rows (e.g. truncated `chunk_05`) | Check all 12 row counts (parquet footer) and total 48,182,782 before any analysis |
| Severe class imbalance | Model ignores rare attacks | Exclude the 4 micro-classes (as the paper does), undersample Benign, use class weights, select models by macro-F1 |
| Data leakage (IPs, ports, IDs, timestamps) | Inflated, fake results | Drop ID columns; deduplicate before splitting; `dst_port` ablation if time allows |
| Label noise in simulated data | Wrong labels limit max performance | Inspect confused classes in error analysis; report it as a limitation |
| Spark/Java version mismatch | Hard-to-debug failures | Pin `pyspark==4.0.*` on Colab's Java 21 |

---

## 9. Colab Practical Tips

- **Start every notebook the same way:** install, download from Hugging Face, check 12 row counts, mount Drive, start Spark.
- **Runtime choice:** CPU runtime for writing code on the 1% sample; L4 runtime only for full-data runs and training. *Runtime → Disconnect and delete runtime* right after.
- **Dev sample first:** build and debug code on `df.sample(0.01, seed=42)`, then run once on the full data.
- **Cache only what you reuse and what fits:** `train.cache()` after sampling is fine; caching the full 48M × 323 table is not.
- **Checkpoint to Drive:** after each expensive step, `write.mode("overwrite").parquet(f"{BASE}/processed/...")`, then read it back in the next notebook.
- **Save models:** `model.write().overwrite().save(f"{BASE}/models/<name>")`; load them with the matching `*Model.load()`.
- **Keep outputs:** turn off *Edit → Notebook settings → Omit code cell output*; commit notebooks with outputs.
- **Reproducibility:** use `seed=42` in every `sample`, `sampleBy`, `randomSplit` and every model.
- **Overnight runs:** start long training before sleeping, with saving to Drive in the same cell.
- **Free resources:** call `spark.stop()` at the end, then *Runtime → Disconnect and delete runtime*.
- **Approximate statistics:** use `percentile_approx` instead of exact medians at this scale.

---

## 10. Final Deliverables Checklist

- [x] `PROJECT_PLAN.md` and `README.md` (run instructions, notebook order)
- [ ] Notebooks `00`–`08`, committed with outputs → **Replaced by** `notebooks/00`–`05` and `notebooks_v2/v2_00`–`v2_05`. Most have no saved outputs: see the status at the top.
- [ ] `src/` modules used by the notebooks → **Replaced by** `notebooks_v2/_shared/`.
- [ ] `reports/`: → **Partly done.** `model_comparison.csv` was replaced by `test_results.csv`, `training_times.csv` by `train_minutes` in `val_results_*.csv`, and `dt_rules.txt` by `dt_rules_*.txt`.
  - `label_counts.csv`
  - `quality_report.csv`
  - `cleaning_summary.csv`
  - `feature_report.csv`
  - `split_summary.csv`
  - `model_comparison.csv`
  - `training_times.csv`
  - `dt_rules.txt`
- [ ] `figures/`: → **Partly done.** All exist except the comparison chart.
  - class distribution
  - feature importance
  - feature × attack heatmap
  - confusion matrices
  - comparison chart
- [ ] Saved models on Drive (DT, RF, XGBoost; binary and multi-class) → **No longer available.** The models were trained, saved and evaluated, but are not on Drive any more.
- [x] Final report (PDF) → `docs/report/`, English and Persian.
- [x] Presentation slides: HTML and PDF (`presentation/`)
- [ ] Repo tagged `v1.0` → **Not done yet.** Planned with the `v1.0` release.

**Future work** (out of scope): run on a multi-node Spark cluster; test deep-learning models; real-time scoring on streaming flows.

---

## 11. References

1. Shafi, M., Lashkari, A. H., & Roudsari, A. H. (2025). *Toward Generating a Large Scale Intrusion Detection Dataset and Intruders Behavioral Profiling Using Network and Transportation Layers Traffic Flow Analyzer (NTLFlowLyzer).* Journal of Network and Systems Management, 33, 44.
2. BCCC-CSE-CIC-IDS2018 dataset, Behaviour-Centric Cybersecurity Center (BCCC), York University: https://www.yorku.ca/research/bccc/ucs-technical/cybersecurity-datasets-cds/large-scale-intrusion-detection-dataset-bccc-cse-cic-ids2018/
3. Hugging Face mirror (parquet chunks): https://huggingface.co/datasets/init5iv3/BCCC-CSE-CIC-IDS2018
4. Sharafaldin, I., Lashkari, A. H., & Ghorbani, A. A. (2018). *Toward Generating a New Intrusion Detection Dataset and Intrusion Traffic Characterization.* Proc. 4th International Conference on Information Systems Security and Privacy (ICISSP), 108–116. This is the methodology paper cited for CSE-CIC-IDS2018 [verify page numbers].
5. CSE-CIC-IDS2018 original dataset page (Canadian Institute for Cybersecurity, UNB): https://www.unb.ca/cic/datasets/ids-2018.html
6. NTLFlowLyzer (feature extractor): https://github.com/ahlashkari/NTLFlowLyzer
7. Apache Spark MLlib Guide: https://spark.apache.org/docs/latest/ml-guide.html
8. XGBoost PySpark estimator documentation: https://xgboost.readthedocs.io/en/stable/tutorials/spark_estimator.html

---

## v2: leak-safe re-run (started Dec 20)

Why: Phase 8 found Unix dates (Feb 14 – Mar 2, 2018) inside 21 time-gap columns; which rows are broken depends on the class (capture day = source file), so the columns leak the label. The `-1e9` fix still leaks (the marker flags the broken rows). Prompt: `docs/V2_PROMPT.md`. Notebooks: `notebooks_v2/` (built by `notebooks_v2/build_v2.py`); outputs only in Drive `v2/`; v1 files are read, never written.

| Phase | Notebook | Runtime | Status |
|---|---|---|---|
| 0 | `v2_00_leak_audit` (raw data: dates/negatives per class and day, shift check, verdicts) | CPU High-RAM | done Dec 20: 18 IAT columns hold the row's own capture time (shift match 1.0); Benign broken share 0.29–0.41 on every day |
| 1 | `v2_01_features_and_gate` (v2_domain = domain50 minus DROP; leak gate; ambiguity; overlap) | CPU High-RAM | done: v2_domain = 46 columns. Broken-row gate FAILED (accuracy 1.0 per class, always from one structural column such as `bwd_packets_count`, `duration`): broken = flow shape, not day. Team decision: option B (train, test the day in parallel) |
| 0b | `v2_00b_day_gate` (can the features predict the capture day of Benign flows?) | CPU High-RAM | done: day accuracy domain50 0.346, v2_domain 0.204, chance 0.102. Timestamp signal gone (domain50 used `fwd_packets_IAT_max` at 0.71); v2 keeps a spread-out residual (top `handshake_duration` 0.21), read as real day-to-day Benign variation. Fix applied: 14 Benign rows with no timestamp dropped |
| 2 | `v2_02_train` (DT, RF, XGBoost; binary then multi) | L4 | done: val macro-F1 binary XGB 0.9993; multi XGB 0.8271, DT 0.8237, RF 0.7921 |
| 3 | `v2_03_evaluate` (both test sets; v1 vs v2 table) | L4 | done (table below) |
| 1b | ambiguity / overlap on `v2_domain` (from v2_01, checked Dec 20) | — | ambiguous train rows: DoS_SlowHTTP 99.98%, Brute_Force_FTP 99.99%, Bot / HOIC / SSH ~50%, Benign 4% (the multi-class ceiling). Test rows whose feature vector is in train: 36% balanced, 32% natural |
| 4 | `v2_04_interpretation` (importance, DT rules, errors) | local (reads saved CSVs) | done: no date thresholds left in the tree rules; figures `figures/importance_v2_domain_*.png` |
| 5 | `v2_05_full_test` (final XGBoost on every flow not in train/val, ~41.6M; also on unseen feature vectors only) | L4 High-RAM, 39 min | done Dec 20: held out = 44,302,493 - 2,200,939 - 471,219 = 41,630,335 (check passed). Binary macro-F1 0.9985 (16,929 false alarms of 37.9M Benign, FPR 0.04%; 3,517 of 3.69M attacks missed), PR-AUC 0.9996. Multi 0.8071 (= test_natural 0.8068). Unseen vectors only (28.4M): binary 0.9995, multi 0.9478 over the 8 classes present (FTP and SlowHTTP have no unseen flows). All multi errors sit in flows whose vector also appears in train with another label; 667,162 Benign called Slowloris |

### v1 vs v2 (XGBoost, macro-F1 on test_balanced / test_natural; `reports_v2/v1_vs_v2.csv`)

| Task | v1 domain42 | v1 domain50 (leaky) | v2_domain (46, leak-safe) |
|---|---|---|---|
| binary | 0.9577 / 0.8514 | 0.9995 / 0.9992 | 0.9993 / 0.9987 |
| multi | 0.8437 / 0.7442 | 0.9926 / 0.9315 | 0.8263 / 0.8068 |

Reading: the timestamp leak barely helped binary (attack vs Benign is still separable without it), but it carried multi-class. Without it, classes whose flows look the same collide (test_natural, XGBoost): Bot is split half Bot / half DDoS_HOIC (F1 0.98 to 0.67), DoS_SlowHTTP vs Brute_Force_FTP (F1 1.00 to 0.60 and 0.82). 34,720 Benign flows are called DoS_Slowloris (Slowloris F1 0.02, Benign FPR 1.8%). The v2 numbers are the honest ones to report.
