import json, re, sys
repo = sys.argv[1]
doc = open(f"{repo}/docs/PROJECT_EXPLAINED_FA.md").read()
B = re.findall(r"```python\n(.*?)```", doc, re.S)
assert len(B) == 11   # 0-5 data, 6 modeling, 7 ambiguity, 8 Phase 4b, 9 Round 2 settings, 10 Phase 7 (built from eval_nb.py)
old = lambda f: json.load(open(f"{repo}/notebooks/archive/{f}.ipynb"))
def oldmd(f, i): return "".join(old(f)["cells"][i]["source"])

def split(block, markers):
    """Split a code block into cells before each line that starts with one of the markers."""
    cells, cur = [], []
    for line in block.rstrip("\n").split("\n"):
        if cur and any(line.startswith(m) for m in markers) and any(l.strip() for l in cur):
            cells.append("\n".join(cur).rstrip()); cur = []
        cur.append(line)
    cells.append("\n".join(cur).rstrip())
    return [c for c in cells if c.strip()]

def md(s): return {"cell_type": "markdown", "metadata": {}, "source": s}
def code(s):
    s = re.sub(r"^# === (?:Step|Phase) [^\n]*===\n", "", s)   # notebook markdown headings replace the doc headers
    return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": s}
def badge(name):
    return md(f'<a href="https://colab.research.google.com/github/IMMAN99/ml-nids/blob/main/notebooks/{name}.ipynb" target="_parent">'
              '<img src="https://colab.research.google.com/assets/colab-badge.svg" alt="Open In Colab"/></a>')
SETUP_MD = md("## Step 0: Shared setup\nThe same cell starts every notebook: install, mount Drive, size Spark to the runtime, and define helpers and the 42 domain features once.")

def save(name, cells):
    nb = {"cells": [badge(name)] + cells,
          "metadata": {"colab": {"provenance": [], "machine_shape": "hm", "include_colab_link": True},
                       "kernelspec": {"display_name": "Python 3", "name": "python3"}, "language_info": {"name": "python"}},
          "nbformat": 4, "nbformat_minor": 0}
    json.dump(nb, open(f"{repo}/notebooks/{name}.ipynb", "w"), indent=1)

# ---- 00_setup
save("00_setup", [
    md("# Phase 0–1: Setup and data check\nSmoke test for a new runtime: Spark starts, the raw data downloads from Hugging Face, and all 12 files have the expected row counts."),
    SETUP_MD, code(B[0]),
    md("## Step 1: Download and verify\nEach parquet file stores its row count in its footer, so the check takes about 1 second. A truncated copy once lost 6.7M rows without any error, so **do not continue if any line says WRONG**."),
    *[code(c) for c in split(B[1], ["spark, CORES"])],
    code('print(raw.count(), "rows,", len(raw.columns), "columns")   # 48182782 rows, 323 columns'),
])

# ---- 01_eda
eda = split(B[2], ["# 2a", "# 2b", "# 2c", "# 2d"])
save("01_eda", [
    md("# Phase 2: Exploratory data analysis\nThree questions before cleaning: how imbalanced are the classes, what is broken in the data, and where do the classes differ? Runtime: CPU High-RAM."),
    SETUP_MD, code(B[0]),
    md("## Step 1: Download and verify"), *[code(c) for c in split(B[1], ["spark, CORES"])],
    md("## Step 2a: Class distribution\nLog scale, because Benign is about 1000× the smallest classes."), code(eda[0] + "\n" + eda[1]),
    md("## Step 2b: Data quality\nNumbers stored as text, NaN, inf and null per column, in one pass over the data."), code(eda[2]),
    md("## Step 2c: Incomplete handshakes per class"), code(eda[3]),
    md("## Step 2d: Key feature medians and box plots\nAbout 2000 flows per class, so every class is visible in the plots."), code(eda[4]),
    md(oldmd("01_eda", 10) + "\n\n> **Later decision (Dec 9):** the three web attacks and Infiltration were **excluded** (not merged), as in Shafi et al. 2025, leaving 10 classes. Missing values were replaced by the sentinel `-1e9` instead of dropping columns or using -1 (see `02_clean`)."),
])

# ---- 02_clean
cl = split(B[3], ["def drop_ids", "def text_to_numbers", "def lowest_real_value", "def fill_missing", "RUN_DEV_CHECKS"])
full = split(B[4], ["t0 = time.time()", "clean = spark.read.parquet", "# checkpoint"])
sp = split(B[5], ["test_natural.unionByName", "splits = spark.read"])
save("02_clean", [
    md("# Phase 3 + 5: Cleaning and splitting\nRuntime: CPU High-RAM for the 1% checks, **L4** (or CPU High-RAM) for the full run. Every step is a function: tested on a 1% sample first, then run on all 48M rows."),
    SETUP_MD, code(B[0]),
    md("## Step 1: Download and verify"), *[code(c) for c in split(B[1], ["spark, CORES"])],
    md("## Step 2: Drop ID columns, exclude the 4 small classes\n- IDs are dropped to prevent leakage: the dataset's labels were created from attacker IPs (Shafi et al. 2025, Sect. 3.1).\n- Brute_Force_Web, Brute_Force_XSS, SQL_Injection and Infiltration are excluded, as in the paper → 10 classes."),
    code(cl[0] + "\n\n" + cl[1]),
    md("## Step 3: Text columns to numbers, handshake flag\nThe flag is created **before** `try_cast`, because `try_cast` turns the text \"not a complete handshake\" into null."),
    code(cl[2]),
    md(oldmd("02_clean", 14).replace("## Step 4:", "## Step 4:")), code(cl[3] + "\n\n" + cl[4]),
    md("## Step 5: Checks on the 1% sample\nSentinel is safe, nothing bad is left, `protocol` is only TCP, and how many exact duplicates and conflicting labels exist."),
    code(cl[5]),
    md(oldmd("02_clean", 21)),
    md(oldmd("02_clean", 22)), *[code(c) for c in full],
    md("**Results (Dec 9, full data):** 48,182,782 → 44,302,493 rows, 318 columns; 879 rows of the 4 small classes excluded; 3,879,410 exact duplicates removed (3,879,172 Benign); lowest real value −33,264,237, so `-1e9` is safe. Checkpoint: Drive `processed/clean` (20 GB)."),
    md(oldmd("02_clean", 26)), *[code(c) for c in sp],
    md("**Result:** test_natural 2,213,358; train 2,200,939; val 471,219; test_balanced 471,686 rows (`reports/split_summary.csv`).\n\nOther notebooks read a split with `load_split(spark, \"train\")` from Step 0. Class weights are computed from `train` at the start of Phase 6."),
])

R2_R3_FINDINGS = """## Round 2 results (Dec 16, data-driven 58, on `val`)
| Task | DT | RF | XGBoost | Benign FPR (XGBoost) |
|---|---|---|---|---|
| Binary | 0.9995 | 0.9987 | **0.9997** | 0.04% |
| Multi | 0.9862 | 0.9696 | **0.9988** | 0.05% |

Without the two window columns (RF only, 56 columns): binary 0.9918 (FPR 1.6%), multi 0.9692.

## Round 3 results (Dec 19, domain50 = domain 42 + 8, `DROP_WIN = False`, on `val`)
1. **Best model and macro-F1:** XGBoost in both tasks. Binary **0.9995** (DT 0.9979, RF 0.9991); multi **0.9920** (DT 0.9787, RF 0.9708).
2. **Lowest recall:** binary: Attack 0.9994 (XGBoost); multi: DDoS_HOIC 0.976 for DT and RF, Benign 0.9977 for XGBoost.
3. **Benign FPR:** binary 0.03% (XGBoost), 0.08% (RF), 0.33% (DT); multi 0.23% (XGBoost), 0.48% (DT), 1.1% (RF).
4. **Training times on L4 (per combination):** DT 0.1–0.3 min, RF 1.6–5.6 min, XGBoost (GPU) 0.6–1.2 min.

Compared with Round 1 (domain 42), the 8 added columns remove the ceiling: binary 0.9575 → 0.9995, multi 0.8452 → 0.9920, and HOIC recall ~0.50 → 0.976 or higher. Compared with Round 2 (58), binary is the same and multi is 0.007 lower. The `val_results_domain50_multi.csv` rows were rebuilt from the printed log (the save cell did not run before the runtime was deleted); the per-class numbers are in `reports/test_results.csv`."""

FINDINGS_03 = """## Findings (Dec 15 run, on `train`)
1. **316 columns → 58 kept.** Dropped: 3 constant, 139 correlated (|r| > 0.95), 116 low importance. Kept: 8 chosen by data and domain, 32 by data only, 18 domain columns with low importance.
2. **Overlap with the domain 42:** only 8 of the 42 are in the data top 40; 26 of the 42 are kept in total, 16 are dropped (11 low importance, 5 correlated).
3. **Top features:** `bwd_packets_IAT_mode` (1), `fwd_packets_IAT_max` (2, domain), then header-byte features (`median_header_bytes`, `mode_header_bytes`, `bwd_mode_header_bytes`). Header-byte and IAT-mode features are not in the domain 42; they are candidates for separating the ambiguous HOIC/SSH/Bot rows.
   - DoS_SlowHTTP and Brute_Force_FTP share most of their top 10 (`fwd_init_win_bytes`, `median_header_bytes_delta_len`, `fwd_mode_header_bytes`, `rst_flag_percentage_in_total`).
   - DDoS_LOIC_HTTP vs Benign: `payload_bytes_cov`, `fwd_rst_flag_percentage_in_fwd_packets`, `mean_fwd_packets_delta_len`.
   - DDoS_HOIC: `bwd_packets_IAT_mode`, `fwd_packets_IAT_max`, `bwd_init_win_bytes`.
4. **`fwd_init_win_bytes` ranks 7th** and `bwd_init_win_bytes` 11th (ANOVA ranks 50 and 70): trees use them as lab-specific fingerprints. Round 2 should also be run without both window columns.
5. **Known issue:** the correlation filter can drop a column whose partner is later dropped for low importance (`idle_max` dropped for `idle_mean`, then `idle_mean` dropped), so no idle feature is left.
"""

# ---- 03_features
fe = split(B[8], ["# 6a", "# 6b", "# 6c", "# 6d", "# 6e", "# 6f"])
titles = ["## Load train", "## Step 1: Constant columns\nA column with one value everywhere carries no information.",
          "## Step 2: Stratified sample and correlation filter\nAbout 20k rows per class. For each pair with |r| > 0.95 one column is dropped; a domain column is kept over a non-domain one.",
          "## Step 3: Random Forest importance (10 classes) + ANOVA cross-check",
          "## Step 4: Top 10 features per attack (attack vs Benign)",
          "## Step 5: Decide and save the marked list\n- **keep**: top 40 by RF, or in the domain 42 with some importance\n- **drop**: constant, correlated, or no importance",
          "## Step 6: Figures"]
save("03_features", [md(oldmd("03_features", 1)), SETUP_MD, code(B[0]),
                     *[x for t, c in zip(titles, fe) for x in (md(t), code(c))],
                     md(oldmd("03_features", 17) + "\n5. Do the kept features remove the ambiguous rows found in `04b_ambiguity_check`? Re-run `04b` with the kept list."),
                     md(FINDINGS_03)])

# ---- 04_models
mo = split(B[6], ["spark, CORES", "# 7a", "# 7b", "# 7c", "# 7d", "if \"rf\" in MODELS", "if \"xgb\" in MODELS", "# 7e"])
intro = oldmd("04_models_binary", 1)
findings = [oldmd("04_models_binary", 20).split("### Results")[1], oldmd("04_models_multi", 20).split("### Results")[1].split("\nNote: the diagnostic")[0],
            oldmd("04_models_binary_nowin", 20), oldmd("04_models_multi_nowin", 20).split("\n\nThen: **File")[0]]
save("04_models", [md(intro),
    SETUP_MD, code(B[0]),
    md("## Settings\nChange only this cell. Results go to `reports/val_results_<RUN>_<TASK>.csv`, models to `models/<RUN>/<TASK>/` on Drive."), code(mo[0]),
    md("## Load train and val\nThe test sets are not read here."), code(mo[1]),
    md("## Features"), code(mo[2]),
    md("## Label and class weights\n- Binary: `y = is_attack` (0 = Benign).\n- Multi: `y` = label index; `StringIndexer` orders by frequency, so Benign = 0.\n- Weight per class = total / (k × count), computed on `train` only, so every class counts equally in training."), code(mo[3]),
    md("## Evaluation on `val`\nMacro-F1 = mean of per-class F1 (MLlib's `\"f1\"` is weighted, so it is not used). Also: lowest class recall and Benign false-positive rate (false alarms)."), code(mo[4]),
    md("## Decision Tree (baseline, interpretable)\n4 combinations. The best tree's rules are saved for Phase 8."), code(mo[5]),
    md("## Random Forest\n4 combinations. Feature importances are saved for Phase 8."), code(mo[6]),
    md("## XGBoost\nOn L4 it uses the GPU (`device=\"cuda\"`, 1 worker); on CPU one worker per core. Class weights come from `w`; for the binary task this does the same job as `scale_pos_weight`."), code(mo[7]),
    md("## Save results\nOne CSV per run; earlier rows of the same run are kept (for example DT/RF on CPU, XGBoost later on L4)."), code(mo[8]),
    md("## Write down (text cell)\n1. Best model and its macro-F1 on `val`.\n2. Which class has the lowest recall?\n3. Benign false-positive rate.\n4. Training times (DT vs RF vs XGBoost).\n\nThen: **File → Save a copy in GitHub**, and **Runtime → Disconnect and delete runtime**."),
    md("## Round 1 results (Dec 10–12, on `val`)\nThe original run notebooks with their outputs are in `notebooks/archive/`.\n\n### Binary, domain42" + findings[0] + "\n\n### Multi-class, domain42" + findings[1]),
    md(findings[2].replace("## Findings", "### Findings")), md(findings[3].replace("## Findings", "### Findings")),
    md(R2_R3_FINDINGS),
])



# ---- 04b
am = split(B[7], ["spark, CORES", "summary, pairs", "# Overlap check", "# Timestamp check", "# Leak check"])
save("04b_ambiguity_check", [
    md("# Round 1 check: identical features with different labels\nWhy do all models stop at HOIC/SSH recall ~0.50? Counts train rows whose exact feature values also appear with another label, for the domain 42, the domain 41 (no `fwd_init_win_bytes`) and all cleaned features. CPU High-RAM runtime is enough.\n\nOutputs on Drive: `reports/ambiguity_by_class.csv`, `reports/ambiguity_pairs.csv`."),
    SETUP_MD, code(B[0]),
    md("## Load train and define the feature sets"), code(am[0] + "\n" + am[1]),
    md("## Count ambiguous rows per class and feature set"), code(am[2]),
    code('pd.concat(summary).pivot(index="label", columns="feature_set", values="share").sort_values("domain41_nowin", ascending=False)'),
    md("## Train/test overlap\nShare of `test_balanced` and `test_natural` rows whose exact feature values also appear in `train`. Output: `reports/train_test_overlap.csv`."), code(am[3]),
    md("## Timestamp check\nTime-gap columns (IAT, delta time, idle, active) should hold seconds. Counts rows per class where a column holds a Unix date instead. Output: `reports/timestamp_values.csv`."), code(am[4]),
    md("## Leak check (domain46)\nTrains a small tree to predict the \"broken row\" flag (a date in any time-gap column) from the 46 columns. Per class, accuracy close to `majority_share` means the columns do not reveal the broken rows. Output: `reports/leak_check_domain46.csv`."), code(am[5]),
    md("## Findings (Dec 12)\n- **Domain 42:** about half of DDoS_HOIC (0.499), Brute_Force_SSH (0.499) and Bot (0.501) train rows, plus 9.4% of Benign, 3.3% of DoS_Slowloris and 0.4% of DoS_HULK, have exactly the same feature values as rows of other classes. Almost all of them are in one group shared by Benign, Bot, SSH, HOIC and HULK.\n- This matches Round 1: HOIC/SSH recall ~0.50 and Benign FPR ~9–10% in every model. The ceiling comes from the features, not from the models.\n- **Domain 41 (no `fwd_init_win_bytes`):** identical numbers, so the window column does not separate these rows.\n- **All 316 features:** no ambiguous rows. Some features outside the domain 42 separate these flows.\n- **For Phase 4b / Round 2:** keep the features that separate these rows, and check that they describe attack behavior, not capture time or IDs (possible leakage).\n\n## Findings (Dec 15, Phase 4b kept columns)\n- **58 kept columns (`data_kept`):** ambiguous rows drop to almost zero for every class (only 6 Bot and 3 HOIC rows still share values with Benign). Without the two window columns (`data_kept_nowin`, 56 columns) the result is the same.\n- So Round 2 can pass the Round 1 ceiling (HOIC/SSH recall ~0.50, Benign FPR ~9%), and not only because of the lab-specific window values.\n- Still to check: which kept columns separate these rows (header-byte and IAT-mode features rank highest in Phase 4b), and that they describe attack behavior, not capture time.\n\n## Findings (Dec 19, domain50)\n- **domain50 (domain 42 + 8 columns, 50 columns):** 0 ambiguous train rows for every class (domain 42: 362,656 rows, 16.5%).\n- The 8 added columns (`bwd_packets_IAT_mode`, `fwd_mode_header_bytes`, `max_header_bytes`, `bwd_min_header_bytes`, `bwd_packets_IAT_min`, `bwd_mean_header_bytes`, `bwd_init_win_bytes`, `bwd_packets_IAT_max`) separate the Benign/Bot/SSH/HOIC/HULK group completely.\n- Decision: Round 3 trains on domain50 with `DROP_WIN = False`, and domain50 replaces the 58 data-driven columns as the main feature set.\n\n## Findings (Dec 19, train/test overlap)\n- Test rows whose exact feature values also appear in `train` (`reports/train_test_overlap.csv`):\n\n| Feature set | test_balanced (471,686 rows) | test_natural (2,213,358 rows) |\n|---|---|---|\n| domain50 | 4 rows (0.00%) | 39 rows (0.00%) |\n| data-driven 58 | 359 (0.08%) | 815 (0.04%) |\n| domain42 | 83,262 (17.7%) | 302,507 (13.7%) |\n| all 316 | 0 | 0 |\n\n- The domain50 test scores do not come from rows the model saw in training. The domain42 overlap is the same Benign/Bot/SSH/HOIC group found ambiguous above."),
])
print("ok")
exec(open(f"{repo}/notebooks_v2/_shared/eval_nb.py").read())
