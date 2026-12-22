# ML-NIDS: leak-safe network intrusion detection at 44-million-flow scale

[خلاصه فارسی](docs/README_FA.md)

A Spark and XGBoost pipeline that processes 48.2 million network flows to detect attacks, rebuilt after we found that the dataset's timing columns were giving away the attack type.

## Key results

Final model: XGBoost on 46 leak-safe features. Two tasks: attack or benign (binary), and which of 10 classes (multi-class).

| Test | Binary macro-F1 | Multi-class macro-F1 | Benign false alarms (binary) |
|---|---|---|---|
| All held-out flows (41,630,335) | **0.9985** | **0.8071** | 0.04% |
| `test_natural` (2,213,358 flows, real mix) | 0.9987 | 0.8068 | 0.05% |
| `test_balanced` (471,686 flows) | 0.9993 | 0.8263 | 0.04% |

Detecting an attack is almost perfect. Naming the attack type is harder, because some attack types produce identical flows (see [Limitations](#limitations)).

Every number, with its source file: [`docs/RESULTS_FACT_SHEET.md`](docs/RESULTS_FACT_SHEET.md).

## The leak we found

Our second feature set scored 0.9926 on multi-class. That looked too good, so we read the rules of the Decision Tree and found this:

```
If (fwd_packets_IAT_max <= 1518812571.91)
```

The column should hold a gap between packets. The number is a date: Friday 16 February 2018, 20:22 UTC.

- **Cause:** when a flow is too short to have a gap, the feature extractor writes the capture time into 18 inter-arrival-time (IAT) columns.
- **Why it matters:** each attack was recorded on a single day, so the date gives away the attack type.
- **Fix:** replacing the dates with a marker failed, because the marker still showed which rows were affected. We removed the 4 affected columns from the feature set.
- **Check:** a tree that guesses the capture day of benign flows from the features fell from 0.346 to 0.204 accuracy (chance: 0.102).

Domain 42 is our first set, chosen by networking knowledge. Domain 50 adds 8 high-importance columns. Leak-safe 46 is Domain 50 without the 4 affected columns.

| XGBoost, macro-F1 on `test_natural` | Domain 42 | Domain 50 (leaky) | Leak-safe 46 |
|---|---|---|---|
| Binary | 0.8514 | 0.9992 | **0.9987** |
| Multi-class | 0.7442 | 0.9315 | **0.8068** |

The leak barely changed attack detection, but it raised the multi-class score by about 12 points.

## Pipeline

![Pipeline from raw data to the leak-safe model](figures/pipeline.png)

The Round 1 scores in the diagram (0.957 / 0.845) are validation scores. On `test_balanced` they are 0.9577 / 0.8437.

## Quick start

**To read the results**, you need nothing installed: open the [report](#report-and-presentation), or the tables in [`reports_v2/`](reports_v2/README.md).

**To run the pipeline**, use Google Colab with an L4 GPU. Each notebook has an "Open in Colab" badge and installs its own packages (listed in `requirements.txt`).

1. In your Google Drive, create the folder `MyDrive/Big Data/Project/ML-NIDS`, and copy this repository's `reports/` folder into it.
2. Run `notebooks/02_clean`. It downloads the dataset from Hugging Face, checks the row counts, cleans the data, and saves the splits to Drive.
3. Run the final pipeline in this order: `v2_00_leak_audit`, `v2_01_features_and_gate`, `v2_00b_day_gate`, `v2_02_train`, `v2_03_evaluate`, `v2_04_interpretation`, `v2_05_full_test`.
4. Run `v2_02_train` twice: once with `TASK = "binary"` and once with `TASK = "multi"`.

Results are written to `v2/reports` in the Drive folder. The dataset and the trained models are not in this repository.

## Repository

```
├── README.md
├── PROJECT_PLAN.md            working plan and run log (completed)
├── LICENSE
├── CITATION.cff
├── requirements.txt
├── notebooks/                 first pipeline (v1): setup, EDA, cleaning, features, models, evaluation
│   └── archive/               original v1 runs, most with outputs; needed by notebooks_v2/_shared/build.py
├── notebooks_v2/              final leak-safe pipeline (v2)
│   ├── build_v2.py            generates the v2 notebooks
│   └── _shared/               shared code; build.py regenerates the v1 notebooks and clears their outputs
├── reports/                   v1 result tables, with a guide to each file
├── reports_v2/                final result tables, with a guide to each file
├── figures/                   charts, confusion matrices, pipeline diagram
├── docs/
│   ├── README_FA.md           short summary in Persian
│   ├── RESULTS_FACT_SHEET.md  every number on one page
│   ├── report/                full report in English and Persian (PDF)
│   ├── PROJECT_EXPLAINED_FA.md  the whole project explained in Persian; the build scripts read its code
│   ├── PHASE_4A_FEATURE_SELECTION.md  how the first 42 features were chosen
│   ├── Phase_4a_Feature_Selection_domain.docx  Word copy of the same document
│   └── V2_PROMPT.md           work brief for the leak-safe re-run
└── presentation/              slide deck as a PDF and as an animated web page
```

Files with `data` in their name in `reports/`, and the two `figures/cm_data_*` charts, belong to a 58-feature experiment that was dropped. They are kept for the record.

## Report and presentation

- **Report (PDF, 18 pages):** [English](docs/report/ML-NIDS%20Report%20EN.pdf) · [فارسی](docs/report/ML-NIDS%20Report%20FA.pdf)
- **Slides (PDF, 35 slides):** [ML-NIDS Presentation.pdf](presentation/ML-NIDS%20Presentation.pdf)
- **Slides (animated):** [ML-NIDS Presentation.html](presentation/ML-NIDS%20Presentation.html). Download it and open it in a browser; it works offline.

The slides are kept as submitted. Three of them name `docs/report/REPORT_EN.md` as a source; the English PDF report replaces that file.

## Limitations

- **One lab network.** All data comes from a single simulated network in 2018. The model has not been tested on another one.
- **Look-alike attacks.** With 46 features, almost all SlowHTTP and FTP brute-force training flows, and about half of Bot, HOIC and SSH, are identical to a flow of another class. No model can separate them with these features. On held-out flows with a never-seen feature vector, multi-class macro-F1 is 0.948 (8 classes).
- **False Slowloris labels.** In the full test, the multi-class model called 667,162 benign flows Slowloris. Use it only on flows that the binary model already flags.
- **Capture day.** The day test is still above chance (0.204 against 0.102). We believe this is real day-to-day traffic change, but we have not proven it.
- **Batch only.** There is no real-time detection.
- **No saved outputs in the v2 notebooks.** Their results are the CSV files in `reports_v2/`.

## Team and course

Iman Nazer Masouleh and Taha Afshari. Big Data Analytics, Islamic Azad University, Central Tehran Branch (IAUCTB), Fall 2026. Instructor: Dr. Reza Ravanmehr. Teaching assistant: Ms. Mina Mashayekhi.

To cite this project, use [`CITATION.cff`](CITATION.cff).

## Dataset

BCCC-CSE-CIC-IDS2018, from the Behaviour-Centric Cybersecurity Center at York University: [dataset page](https://www.yorku.ca/research/bccc/ucs-technical/cybersecurity-datasets-cds/large-scale-intrusion-detection-dataset-bccc-cse-cic-ids2018/) · [Hugging Face copy used here](https://huggingface.co/datasets/init5iv3/BCCC-CSE-CIC-IDS2018).

> Shafi, M., Lashkari, A. H., & Roudsari, A. H. (2025). *Toward Generating a Large Scale Intrusion Detection Dataset and Intruders Behavioral Profiling Using Network and Transportation Layers Traffic Flow Analyzer (NTLFlowLyzer).* Journal of Network and Systems Management, 33, 44. https://doi.org/10.1007/s10922-025-09917-0

## License

The code is under the [MIT License](LICENSE). The license does not cover the dataset, which belongs to its authors and is not included here.
