"""Build the v2 (leak-safe) notebooks from the v1 code in docs/PROJECT_EXPLAINED_FA.md plus the v2 cells below.
Run from the repo root: python notebooks_v2/build_v2.py  (needs notebooks_v2/_shared/eval_nb.py and p8.py for the shared code)."""
import json, re

doc = open("docs/PROJECT_EXPLAINED_FA.md").read()
B = re.findall(r"```python\n(.*?)```", doc, re.S)
assert len(B) == 11


def split(block, markers):
    cells, cur = [], []
    for line in block.rstrip("\n").split("\n"):
        if cur and any(line.startswith(m) for m in markers) and any(l.strip() for l in cur):
            cells.append("\n".join(cur).rstrip()); cur = []
        cur.append(line)
    cells.append("\n".join(cur).rstrip())
    return [c for c in cells if c.strip()]


def md(s): return {"cell_type": "markdown", "metadata": {}, "source": s}
def code(s):
    s = re.sub(r"^# === (?:Step|Phase) [^\n]*===\n", "", s)
    return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": s}


def save(name, cells):
    badge = md(f'<a href="https://colab.research.google.com/github/IMMAN99/ml-nids/blob/main/notebooks_v2/{name}.ipynb" target="_parent">'
               '<img src="https://colab.research.google.com/assets/colab-badge.svg" alt="Open In Colab"/></a>')
    nb = {"cells": [badge] + cells,
          "metadata": {"colab": {"provenance": [], "machine_shape": "hm", "include_colab_link": True},
                       "kernelspec": {"display_name": "Python 3", "name": "python3"}, "language_info": {"name": "python"}},
          "nbformat": 4, "nbformat_minor": 0}
    json.dump(nb, open(f"notebooks_v2/{name}.ipynb", "w"), indent=1)


V2_SETUP = '''# v2: all outputs go to a separate Drive folder; v1 files are only read, never written
V2 = f"{BASE}/v2"
for sub in ["reports", "models", "figures"]:
    os.makedirs(f"{V2}/{sub}", exist_ok=True)'''
SETUP = [md("## Shared setup\nSame setup as v1 (install, Drive, Spark, helpers, domain feature lists), plus the `v2/` output folder."),
         code(B[0]), code(V2_SETUP)]
to_v2 = lambda s: s.replace("{BASE}/reports/", "{V2}/reports/").replace("{BASE}/models", "{V2}/models").replace("{BASE}/figures", "{V2}/figures")

# ---------------- v2_00_leak_audit ----------------
AUDIT_LOAD = '''# Raw data, before any cleaning: keep timestamp to know the capture day of each row
SMALL_CLASSES = ["Brute_Force_Web", "Brute_Force_XSS", "SQL_Injection", "Infiltration"]   # excluded as in v1
ID_COLS = ["flow_id", "timestamp", "src_ip", "dst_ip", "src_port", "dst_port"]
raw.select("timestamp").show(3, truncate=False)                     # check the timestamp format
ts = F.col("timestamp").cast("timestamp")
base = (raw.filter(~F.col("label").isin(SMALL_CLASSES))
           .withColumn("day", F.date_format(ts, "yyyy-MM-dd"))
           .withColumn("ts_unix", F.unix_timestamp(ts).cast("double")))
text_cols = [c for c, t in base.dtypes if t == "string" and c not in ID_COLS + ["protocol", "label", "day"]]
base = base.select(*[F.expr(f"try_cast(`{c}` as double)").alias(c) if c in text_cols else F.col(c) for c in base.columns])
NUM = ("double", "float", "bigint", "int", "smallint", "tinyint")
FEAT_COLS = [c for c, t in base.dtypes if t in NUM and c not in ID_COLS + ["ts_unix"]]
print(len(FEAT_COLS), "numeric feature columns;", "rows without a day:", base.filter(F.col("day").isNull()).count())'''

AUDIT_COUNT = '''# One pass: per class and day, count values in the Unix-time range and impossible negatives
def is_date(c):   # 1.4e9-1.6e9 s = 2014-2020; 1.4e12-1.6e12 = the same in milliseconds
    return ((F.col(c) >= 1.4e9) & (F.col(c) <= 1.6e9)) | ((F.col(c) >= 1.4e12) & (F.col(c) <= 1.6e12))
NONNEG_WORDS = ["count", "duration", "rate", "IAT", "percentage", "total", "win_bytes", "bulk"]
def must_be_nonneg(c):   # counts, durations, rates and time gaps cannot be negative; *_delta_* and skewness columns can
    return any(w in c for w in NONNEG_WORDS) and "delta" not in c and "skewness" not in c

aggs = [F.count("*").alias("rows"),
        F.sum(F.greatest(*[is_date(c).cast("int") for c in FEAT_COLS])).alias("date__ANY")]
for c in FEAT_COLS:
    aggs.append(F.sum(is_date(c).cast("int")).alias(f"date__{c}"))
    if must_be_nonneg(c):
        aggs.append(F.sum((F.col(c) < 0).cast("int")).alias(f"neg__{c}"))
by = base.groupBy("label", "day").agg(*aggs).toPandas()
by.to_csv(f"{V2}/reports/audit_by_class_day.csv", index=False)
print(by.shape)'''

AUDIT_SUMMARY = '''# Per column: overall bad rate, rate per class, spread between classes
long = by.melt(id_vars=["label", "day", "rows"], var_name="key", value_name="bad")
long[["kind", "column"]] = long["key"].str.split("__", n=1, expand=True)
per_class = long.groupby(["kind", "column", "label"])[["bad", "rows"]].sum()
per_class["rate"] = per_class["bad"] / per_class["rows"]
wide = per_class["rate"].unstack("label").fillna(0)
overall = long.groupby(["kind", "column"])[["bad", "rows"]].sum()
wide.insert(0, "bad_rate_overall", overall["bad"] / overall["rows"])
wide.insert(1, "class_spread", wide.drop(columns="bad_rate_overall").max(axis=1) - wide.drop(columns="bad_rate_overall").min(axis=1))
flagged = wide[wide["bad_rate_overall"] > 0]
print(len(flagged), "column/kind pairs with bad values")
flagged.round(4).sort_values("bad_rate_overall", ascending=False).head(40)'''

AUDIT_SHIFT = '''# Shift check: does a date value equal the row's own capture time (within 1 day)? Then the column holds the timestamp.
date_cols = [c for (k, c) in flagged.index if k == "date" and c != "ANY"]
agg2 = []
for c in date_cols:
    near = (F.abs(F.col(c) - F.col("ts_unix")) < 86400) | (F.abs(F.col(c) / 1000 - F.col("ts_unix")) < 86400)
    agg2 += [F.sum(is_date(c).cast("int")).alias(f"bad__{c}"), F.sum((is_date(c) & near).cast("int")).alias(f"near__{c}")]
s = base.agg(*agg2).first().asDict() if agg2 else {}
shift = pd.Series({c: s[f"near__{c}"] / s[f"bad__{c}"] for c in date_cols if s[f"bad__{c}"]}, name="shift_match")
shift.round(4).sort_values(ascending=False)'''

AUDIT_VERDICT = '''# Verdict rule (fixed Dec 20 after the first audit run):
# - date values: DROP if they equal the row's own capture time (shift_match > 0.5) or their rate differs by class (> 1 point).
#   Rates such as bytes_rate can reach 1.5e9 by chance (shift_match 0, no class difference): KEEP.
# - negatives: DROP if their rate differs by class (> 1 point). Skewness can be negative, so it is not checked.
def verdict(r):
    if "skewness" in r["column"] and r["kind"] == "neg":
        return "KEEP"
    if r["kind"] == "date" and r["shift_match"] > 0.5:
        return "DROP"
    return "DROP" if r["class_spread"] > 0.01 else "KEEP"
rep = flagged.reset_index()
rep["shift_match"] = rep["column"].map(shift).fillna(0)
rep["verdict"] = rep.apply(verdict, axis=1)
rep = rep[rep["column"] != "ANY"].sort_values(["verdict", "bad_rate_overall"], ascending=[True, False])
rep.round(5).to_csv(f"{V2}/reports/audit_report.csv", index=False)
DROP = sorted(set(rep.loc[rep["verdict"] == "DROP", "column"]))
print(len(DROP), "columns to DROP:", DROP)
print("domain50 columns hit:", [c for c in DOMAIN50 if c in DROP])
rep[["kind", "column", "bad_rate_overall", "class_spread", "shift_match", "verdict"]].round(4)'''

AUDIT_DAY = '''# Per capture day: share of rows with a date in any column. If the share jumps between days (or source files)
# for the same class, the broken columns come from how each day's file was written, not from the traffic.
day = by.groupby(["day", "label"])[["date__ANY", "rows"]].sum()
day["share"] = (day["date__ANY"] / day["rows"]).round(4)
day.reset_index().pivot_table(index="day", columns="label", values="share")'''

save("v2_00_leak_audit", [
    md("# v2 Phase 0: Leak audit on the raw data\nWhy: Phase 8 found Unix dates inside time-gap (IAT) columns. Before any cleaning, check **every** column for impossible values, per class and per capture day, and decide which columns must be dropped.\n\nRuntime: CPU High-RAM (one pass over 48M rows). Outputs in Drive `v2/reports/`: `audit_by_class_day.csv`, `audit_report.csv`."),
    *SETUP,
    md("## Download and verify (same row-count check as v1)"), *[code(c) for c in split(B[1], ["spark, CORES"])],
    md("## Keep the capture day, turn text columns into numbers"), code(AUDIT_LOAD),
    md("## Count bad values per class and day"), code(AUDIT_COUNT),
    md("## Summary per column"), code(AUDIT_SUMMARY),
    md("## Shift check"), code(AUDIT_SHIFT),
    md("## Per-day check"), code(AUDIT_DAY),
    md("## Verdicts\nA column whose date values equal the row's own capture time holds the timestamp, not a time gap: DROP (the dataset has no raw packets, so it cannot be recomputed). Any bad value whose rate differs between classes by more than 1 percentage point: DROP. No fill value or marker is used for dropped columns."),
    code(AUDIT_VERDICT),
])

# ---------------- v2_01_features_and_gate ----------------
F_LOAD = '''# v2 feature set: domain50 minus every column the audit marked DROP. Rows are unchanged, so the v1 splits are reused.
# Verdict rule (fixed Dec 20 after the first audit run):
# - date values: DROP if they equal the row's own capture time (shift_match > 0.5) or their rate differs by class (> 1 point).
#   Rates such as bytes_rate can reach 1.5e9 by chance (shift_match 0, no class difference): KEEP.
# - negatives: DROP if their rate differs by class (> 1 point). Skewness can be negative, so it is not checked.
def verdict(r):
    if "skewness" in r["column"] and r["kind"] == "neg":
        return "KEEP"
    if r["kind"] == "date" and r["shift_match"] > 0.5:
        return "DROP"
    return "DROP" if r["class_spread"] > 0.01 else "KEEP"
audit = pd.read_csv(f"{V2}/reports/audit_report.csv")
audit["verdict"] = audit.apply(verdict, axis=1)   # re-applied here: the first audit run used a stricter rule
audit.to_csv(f"{V2}/reports/audit_verdicts.csv", index=False)
DROP = sorted(set(audit.loc[audit["verdict"] == "DROP", "column"]))
V2_DOMAIN = [c for c in DOMAIN50 if c not in DROP]
print(len(DROP), "columns dropped; removed from domain50:", [c for c in DOMAIN50 if c in DROP])
print(len(V2_DOMAIN), "columns in v2_domain")
pd.DataFrame({"column": V2_DOMAIN}).to_csv(f"{V2}/reports/feature_set_v2_domain.csv", index=False)
spark, CORES = start_spark()
train = load_split(spark, "train").cache()
print(train.count(), "train rows")   # v1: 2,200,939'''

F_GATE = '''# Leak gate: inside each class, can the v2_domain columns predict the "broken row" flag (a date in any DROP column)?
# Pass: accuracy <= majority share + 2 points. Classes where all or no rows are broken are skipped (nothing to predict).
from pyspark.ml.feature import VectorAssembler
from pyspark.ml.classification import DecisionTreeClassifier
date_cols = [c for c in DROP if c in train.columns]
broken = F.greatest(*[(((F.col(c) >= 1.4e9) & (F.col(c) <= 1.6e9)) | ((F.col(c) >= 1.4e12) & (F.col(c) <= 1.6e12))).cast("int")
                      for c in date_cols]).cast("double")
assembler = VectorAssembler(inputCols=V2_DOMAIN, outputCol="features")
rows = []
for lab in sorted(r["label"] for r in train.select("label").distinct().collect()):
    d = train.filter(F.col("label") == lab).withColumn("broken", broken)
    n, share = d.count(), d.agg(F.avg("broken")).first()[0]
    row = {"label": lab, "rows": n, "broken_share": round(share, 4), "majority_share": round(max(share, 1 - share), 4)}
    if share in (0.0, 1.0):
        rows.append({**row, "accuracy": None, "pass": None}); continue
    d = assembler.transform(d.sample(fraction=min(1.0, 200000 / n), seed=42)).select("features", "broken")
    fit_part, check_part = d.randomSplit([0.7, 0.3], seed=42)
    tree = DecisionTreeClassifier(labelCol="broken", maxDepth=10, seed=42).fit(fit_part)
    acc = tree.transform(check_part).select(F.avg((F.col("prediction") == F.col("broken")).cast("int"))).first()[0]
    top = pd.Series(tree.featureImportances.toArray(), index=V2_DOMAIN).sort_values(ascending=False).head(3)
    rows.append({**row, "accuracy": round(acc, 4), "pass": acc <= max(share, 1 - share) + 0.02,
                 "top_columns": ", ".join(f"{k} ({v:.2f})" for k, v in top.items())})
gate = pd.DataFrame(rows)
gate.to_csv(f"{V2}/reports/leak_gate.csv", index=False)
GATE_PASSED = bool(gate["pass"].dropna().all())
print("LEAK GATE:", "PASSED" if GATE_PASSED else "FAILED  (stop: do not train; report the top_columns)")
gate'''

F_AMB = '''# Ambiguity: train rows whose v2_domain values also appear with another label (ceiling on recall)
hashed = train.withColumn("h", F.xxhash64(*V2_DOMAIN))
groups = hashed.groupBy("h").agg(F.collect_set("label").alias("labels")).filter(F.size("labels") > 1)
amb = (hashed.join(groups, "h").groupBy("label").count()
             .join(train.groupBy("label").count().withColumnRenamed("count", "total"), "label", "right").fillna(0)
             .withColumn("share", F.round(F.col("count") / F.col("total"), 4)).toPandas())
amb.to_csv(f"{V2}/reports/ambiguity_v2_domain.csv", index=False)
print("ambiguous train rows:", int(amb["count"].sum()), "of", int(amb["total"].sum()))
amb.sort_values("share", ascending=False)'''

F_OVERLAP = '''# Overlap: test rows whose exact v2_domain values also appear in train
train_h = train.select(F.xxhash64(*V2_DOMAIN).alias("h")).distinct()
ov = []
for name in ["test_balanced", "test_natural"]:
    t = load_split(spark, name)
    seen = t.select(F.xxhash64(*V2_DOMAIN).alias("h")).join(train_h, "h", "left_semi").count()
    ov.append({"test_set": name, "rows": t.count(), "seen_in_train": seen})
ov = pd.DataFrame(ov); ov["share"] = (ov["seen_in_train"] / ov["rows"]).round(4)
ov.to_csv(f"{V2}/reports/overlap_v2_domain.csv", index=False)
ov'''

save("v2_01_features_and_gate", [
    md("# v2 Phase 1: Feature set, leak gate, ambiguity\n1. `v2_domain` = domain50 minus every column the audit marked DROP. No re-cleaning is needed: v1 cleaning only filled missing values, so rows and the four splits are unchanged.\n2. **Leak gate:** if the remaining columns can still tell the broken rows apart inside a class, they still carry the source-file artifact, and training must stop.\n3. Ambiguity and train/test overlap on `v2_domain`.\n\nRuntime: CPU High-RAM. Needs `v2/reports/audit_report.csv` from v2_00."),
    *SETUP,
    md("## Feature set and train split"), code(F_LOAD),
    md("## Leak gate"), code(F_GATE),
    md("## Ambiguity check"), code(F_AMB),
    md("## Train/test overlap"), code(F_OVERLAP),
])

# ---------------- v2_02_train ----------------
mo = split(B[6], ["spark, CORES", "# 7a", "# 7b", "# 7c", "# 7d", "if \"rf\" in MODELS", "if \"xgb\" in MODELS", "# 7e"])
T_SETTINGS = '''TASK = "binary"                # "binary" first, then "multi"
MODELS = ["dt", "rf", "xgb"]   # CPU runtime: ["dt", "rf"]; L4 GPU: all three
SQRT_WEIGHTS = False
FIX_TIME = False               # v2 drops the broken columns instead (no fill value, no marker)
# Leak gate (v2_01) failed, but each class's "broken" flag is predicted by ONE ordinary traffic column
# (bwd_packets_count, duration, ...): broken rows are flows with no gap to measure, a structural property.
# Team decision (Dec 20, option B): train now; v2_00b_day_gate tests for capture-day traces in parallel.
# If the day gate fails, these results are discarded.
print(pd.read_csv(f"{V2}/reports/leak_gate.csv")[["label", "broken_share", "accuracy", "top_columns"]])'''
T_FEATS = '''# 7a: v2 feature list (from v2_01) and output paths
FEATS = pd.read_csv(f"{V2}/reports/feature_set_v2_domain.csv")["column"].tolist()
assert not [c for c in FEATS if c not in train.columns]
RUN = "v2_domain"
OUT = f"{V2}/models/{RUN}/{TASK}"'''
save("v2_02_train", [
    md("# v2 Phase 2: Train DT, RF, XGBoost on `v2_domain`\nSame code as v1 `04_models` (train only for weights, model chosen by macro-F1 on `val`), with the v2 feature list and outputs in `v2/`. Run binary first, then set `TASK = \"multi\"` and run again. Runtime: L4."),
    *SETUP,
    md("## Settings"), code(T_SETTINGS),
    md("## Load train and val"), code(mo[1]),
    md("## Features"), code(T_FEATS),
    md("## Label and class weights"), code(to_v2(mo[3])),
    md("## Evaluation on val"), code(to_v2(mo[4])),
    md("## Decision Tree"), code(to_v2(mo[5])),
    md("## Random Forest"), code(to_v2(mo[6])),
    md("## XGBoost"), code(to_v2(mo[7])),
    md("## Save results"), code(to_v2(mo[8])),
])

# ---------------- v2_03_evaluate ----------------
ns = {"md": md, "code": code, "save": lambda *a: None}
exec(open("notebooks_v2/_shared/eval_nb.py").read().split("EV_CELLS = [")[0], ns)
EV = ns["EV"]
ev_settings = re.sub(r"RUNS = \[[^\]]*\][^\n]*", 'RUNS = ["v2_domain"]', EV["settings"])
ev_load = re.sub(r"def features_for\(run\):.*?\n\n", 'def features_for(run):\n    """v2 feature list from v2_01."""\n    return pd.read_csv(f"{V2}/reports/feature_set_v2_domain.csv")["column"].tolist()\n\n', EV["load"], flags=re.S)
ev_load = ev_load.replace('kept = pd.read_csv(f"{BASE}/reports/feature_report.csv").query("status == \'kept\'")["column"].tolist()\n', "")
ev_run = to_v2(EV["run"].replace('                test_df = fix_time_columns(tests[test], time_columns()) if run.endswith("_timefix") else tests[test]\n', "                test_df = tests[test]\n"))
ev_cm = to_v2(EV["cm"].replace('["domain42", "domain50", "domain46"]', '["v2_domain"]'))
COMPARE = '''# v1 vs v2: best model per feature set and task (XGBoost was best in every v1 run)
v1 = pd.read_csv(f"{BASE}/reports/test_results.csv").query("run in ['domain42', 'domain50']")
both = pd.concat([v1.assign(version="v1"), results.assign(version="v2")])
both = both[both["model"] == "xgb"]
table = both.pivot_table(index=["task", "version", "run"], columns="test_set", values=["macro_f1", "benign_fpr"]).round(4)
table.to_csv(f"{V2}/reports/v1_vs_v2.csv")
f1_cols = [c for c in both.columns if c.startswith("f1_")]
per_class = both.query("test_set == 'test_natural' and task == 'multi'").set_index(["version", "run"])[f1_cols].round(3).T
per_class.to_csv(f"{V2}/reports/v1_vs_v2_per_class_multi.csv")
display(table); display(per_class)'''
save("v2_03_evaluate", [
    md("# v2 Phase 3: Evaluate on both test sets, compare with v1\nSame metrics as v1 `05_evaluate`. Leaving whole capture days out is not used: most attacks were recorded on one day, so leaving out a day removes the class from training. Runtime: L4."),
    *SETUP,
    md("## Settings"), code(ev_settings),
    md("## Load the test sets"), code(ev_load),
    md("## Metrics"), code(EV["evaluate"]),
    md("## Evaluate"), code(ev_run),
    md("## Tables"), code(EV["tables"]),
    md("## Confusion matrices (`test_natural`)"), code(ev_cm),
    md("## Comparison with the paper (Table 6)"), code(to_v2(EV["paper"])),
    md("## v1 vs v2"), code(COMPARE),
])


# ---------------- v2_00b_day_gate ----------------
cl = split(B[3], ["def drop_ids", "def text_to_numbers", "def lowest_real_value", "def fill_missing", "RUN_DEV_CHECKS"])
DG_LOAD = """# Benign flows only (Benign was captured on all 10 days); same cleaning as v1 so the columns match the splits
ts = F.col("timestamp").cast("timestamp")
benign = (raw.filter(F.col("label") == "Benign")
             .withColumn("day", F.dayofyear(ts))          # integer, so text_to_numbers leaves it alone
             .filter(F.col("day").isNotNull())            # 14 Benign rows have no timestamp
             .drop("flow_id", "timestamp", "src_ip", "dst_ip", "src_port", "dst_port"))
counts = benign.groupBy("day").count().toPandas().set_index("day")["count"].sort_index()
print(counts)
sample = benign.sampleBy("day", {int(d): min(1.0, 30000 / n) for d, n in counts.items()}, seed=42)   # ~30k flows per day
sample = fill_missing(text_to_numbers(sample)).cache()
print(sample.count(), "sampled Benign flows")"""
DG_TEST = """# Can a tree tell the capture day of a Benign flow from the features? domain50 (with the timestamp columns) vs v2_domain.
from pyspark.ml.feature import VectorAssembler
from pyspark.ml.classification import DecisionTreeClassifier
V2_DOMAIN = pd.read_csv(f"{V2}/reports/feature_set_v2_domain.csv")["column"].tolist()
d = sample.withColumn("y", F.col("day").cast("double"))
majority = d.groupBy("y").count().agg(F.max("count")).first()[0] / d.count()
rows = []
for name, cols in [("domain50", DOMAIN50), ("v2_domain", V2_DOMAIN)]:
    data = VectorAssembler(inputCols=cols, outputCol="features").transform(d).select("features", "y")
    fit_part, check_part = data.randomSplit([0.7, 0.3], seed=42)
    tree = DecisionTreeClassifier(labelCol="y", maxDepth=10, maxBins=64, seed=42).fit(fit_part)
    acc = tree.transform(check_part).select(F.avg((F.col("prediction") == F.col("y")).cast("int"))).first()[0]
    top = pd.Series(tree.featureImportances.toArray(), index=cols).sort_values(ascending=False).head(3)
    rows.append({"feature_set": name, "day_accuracy": round(acc, 4), "majority_day_share": round(majority, 4),
                 "top_columns": ", ".join(f"{k} ({v:.2f})" for k, v in top.items())})
gate = pd.DataFrame(rows)
gate.to_csv(f"{V2}/reports/day_gate.csv", index=False)
gate"""
save("v2_00b_day_gate", [
    md("# v2 Phase 0b: Capture-day gate\nThe broken-row gate (v2_01) failed because broken rows are a flow shape (no packets back, zero duration), which ordinary columns legitimately show. The real question is whether the features still carry the **capture day**: Benign traffic exists on all 10 days, so a tree that predicts the day of a Benign flow far above chance means day-specific traces are left. domain50 (with the timestamp columns) is the positive control.\n\nNote: Benign traffic can differ a little between days for real reasons (different user activity), so v2_domain may sit somewhat above chance; it should be far below domain50.\n\nRuntime: CPU High-RAM. Output: `v2/reports/day_gate.csv`."),
    *SETUP,
    md("## Download and verify"), *[code(c) for c in split(B[1], ["spark, CORES"])],
    md("## v1 cleaning functions"), code("\n\n".join([cl[0], cl[2], cl[4]])),
    md("## Benign sample per day"), code(DG_LOAD),
    md("## Day gate"), code(DG_TEST),
])


# ---------------- v2_05_full_test ----------------
FT_PREP = """# Held-out data = every cleaned flow that is not in train or val (test sets included), ~41.6M flows
from pyspark.ml.feature import StringIndexerModel, VectorAssembler
from pyspark.ml.evaluation import BinaryClassificationEvaluator as BCE
from xgboost.spark import SparkXGBClassifierModel

spark, CORES = start_spark()
GPU = shutil.which("nvidia-smi") is not None and subprocess.run(["nvidia-smi"], capture_output=True).returncode == 0
if not os.path.exists("/content/clean"):
    shutil.copytree(f"{BASE}/processed/clean", "/content/clean")      # 44.3M rows, 318 columns
clean = spark.read.parquet("/content/clean")
train, val = load_split(spark, "train"), load_split(spark, "val")
COLS = sorted(clean.columns)
assert set(COLS) <= set(train.columns), set(COLS) - set(train.columns)
FEATS = pd.read_csv(f"{V2}/reports/feature_set_v2_domain.csv")["column"].tolist()

row_hash = F.xxhash64(*COLS)    # duplicates were removed on all columns, so this identifies one flow
vec_hash = F.xxhash64(*FEATS)   # the model's input: equal hash = the model sees the same flow
seen_rows = train.select(row_hash.alias("h")).unionByName(val.select(row_hash.alias("h"))).distinct()
train_vecs = train.select(vec_hash.alias("v")).distinct().withColumn("seen_vec", F.lit(1))
(clean.withColumn("h", row_hash).join(seen_rows, "h", "left_anti")
      .withColumn("v", vec_hash).join(train_vecs, "v", "left")
      .select("label", "is_attack", F.coalesce("seen_vec", F.lit(0)).alias("seen_vec"), *FEATS)
      .write.mode("overwrite").parquet("/content/held"))
held = spark.read.parquet("/content/held")
n_clean, n_train, n_val, n_held = clean.count(), train.count(), val.count(), held.count()
print(f"clean {n_clean:,}  train {n_train:,}  val {n_val:,}  held out {n_held:,}")
assert n_held == n_clean - n_train - n_val, "row counts do not match: stop and check"
counts = (held.groupBy("label").agg(F.count("*").alias("rows"), F.avg("seen_vec").alias("share_seen_in_train"))
              .toPandas().sort_values("rows", ascending=False))
counts.to_csv(f"{V2}/reports/full_test_counts.csv", index=False)
counts"""
FT_METRICS = """# Metrics from the confusion counts: one Spark pass instead of ~30 evaluator passes over 40M rows
def metrics_from_cm(cm, labels):
    n = len(labels)
    M = np.zeros((n, n))
    for y, p, c in cm[["y", "prediction", "count"]].itertuples(index=False):
        M[int(y), int(p)] += c
    tp, col, row = np.diag(M), M.sum(0), M.sum(1)
    prec = np.divide(tp, col, out=np.zeros(n), where=col > 0)
    rec = np.divide(tp, row, out=np.zeros(n), where=row > 0)
    f1 = np.divide(2 * prec * rec, prec + rec, out=np.zeros(n), where=prec + rec > 0)
    m = {}
    for i, l in enumerate(labels):
        m[f"precision_{l}"], m[f"recall_{l}"], m[f"f1_{l}"] = prec[i], rec[i], f1[i]
    m["macro_f1"] = f1.mean()
    m["macro_f1_present"] = f1[row > 0].mean()       # classes with no true rows in this subset left out
    m["weighted_f1"] = (f1 * row).sum() / row.sum()
    m["accuracy"] = tp.sum() / M.sum()
    m["min_recall"], m["min_recall_class"] = rec.min(), labels[int(rec.argmin())]
    m["benign_fpr"] = 1 - rec[0]                     # class 0 is Benign in both tasks
    return m

# self-check on a tiny matrix (2 classes, 8 flows)
_t = metrics_from_cm(pd.DataFrame({"y": [0, 0, 1, 1], "prediction": [0, 1, 0, 1], "count": [5, 1, 0, 2]}), ["Benign", "Attack"])
assert abs(_t["precision_Attack"] - 2 / 3) < 1e-9 and abs(_t["recall_Benign"] - 5 / 6) < 1e-9 and _t["accuracy"] == 7 / 8"""
FT_EVAL = """# Final model (XGBoost, v2_domain) on all held-out flows, and on those whose feature vector never appears in train
rows, cms = [], []
assembler = VectorAssembler(inputCols=FEATS, outputCol="features")
SUBSETS = {"all_held_out": None, "unseen_vectors": F.col("seen_vec") == 0}
for task in ["binary", "multi"]:
    out = f"{V2}/models/v2_domain/{task}"
    if task == "binary":
        labels = ["Benign", "Attack"]
        add_y = lambda d: d.withColumn("y", F.col("is_attack").cast("double"))
    else:
        indexer = StringIndexerModel.load(f"{out}/label_indexer")   # same label order as in training
        labels = list(indexer.labels)
        add_y = indexer.transform
    assert labels[0] == "Benign"
    model = SparkXGBClassifierModel.load(f"{out}/xgb")
    if not GPU:
        model.set(model.getParam("device"), "cpu")
    for subset, cond in SUBSETS.items():
        t0 = time.time()
        d = held if cond is None else held.filter(cond)
        pred = (model.transform(assembler.transform(add_y(d)).select("features", "y"))
                     .select("y", "prediction", *(["probability"] if task == "binary" else [])).cache())
        cm = pred.groupBy("y", "prediction").count().toPandas()
        m = metrics_from_cm(cm, labels)
        if task == "binary":
            b = BCE(labelCol="y", rawPredictionCol="probability")
            m["roc_auc"] = b.evaluate(pred, {b.metricName: "areaUnderROC"})
            m["pr_auc"] = b.evaluate(pred, {b.metricName: "areaUnderPR"})
        pred.unpersist()
        rows.append({"task": task, "subset": subset, "n_rows": int(cm["count"].sum()),
                     "minutes": round((time.time() - t0) / 60, 1), **m})
        names = dict(enumerate(labels))
        cms.append(cm.assign(true=cm["y"].astype(int).map(names), pred=cm["prediction"].astype(int).map(names),
                             task=task, subset=subset)[["task", "subset", "true", "pred", "count"]])
        print(f"{task:6s} {subset:15s} rows {rows[-1]['n_rows']:>11,}  macro-F1 {m['macro_f1']:.4f}  "
              f"Benign FPR {m['benign_fpr']:.4f}  min recall {m['min_recall']:.4f} ({m['min_recall_class']})")
results = pd.DataFrame(rows)
results.to_csv(f"{V2}/reports/full_test_results.csv", index=False)
pd.concat(cms).to_csv(f"{V2}/reports/full_test_confusion.csv", index=False)"""
FT_COMPARE = """# Same model: test_natural (2.2M sample) next to the full held-out data
tn = pd.read_csv(f"{V2}/reports/test_results.csv").query("model == 'xgb' and test_set == 'test_natural'")
tn = tn.assign(subset="test_natural")[["task", "subset", "n_rows", "macro_f1", "benign_fpr", "min_recall", "min_recall_class"]]
display(pd.concat([tn, results[tn.columns]]).sort_values(["task", "subset"]).round(4))
f1 = [c for c in results.columns if c.startswith("f1_") and c not in ("f1_Attack",)]
display(results.query("task == 'multi'").set_index("subset")[f1].T.round(3))"""
save("v2_05_full_test", [
    md("# v2 Phase 5: Final model on the full data\nThe final model (XGBoost on `v2_domain`, binary and multi) on **every cleaned flow that was not used for training or validation**, about 41.6M flows with the real class mix. A second score uses only flows whose 46 feature values never appear in train, because about a third of test rows share their feature vector with a training row (`overlap_v2_domain.csv`).\n\nStops if held-out = clean - train - val does not hold. Runtime: L4 High-RAM (about 45-60 min). Outputs: `v2/reports/full_test_*.csv`."),
    *SETUP,
    md("## Held-out data"), code(FT_PREP),
    md("## Metrics"), code(FT_METRICS),
    md("## Evaluate"), code(FT_EVAL),
    md("## Compare with test_natural"), code(FT_COMPARE),
])

# ---------------- v2_04_interpretation ----------------
ns = {}
exec(open("notebooks_v2/_shared/p8.py").read(), ns)
P8 = ns["P8"]
p8_setup = (P8["setup"].replace('RUN = "domain50_timefix"   # main model (timestamp leak fixed)', 'RUN = "v2_domain"')
            + '\nV2 = f"{BASE}/v2"')
p8 = {k: to_v2(v) for k, v in P8.items() if k != "setup"}
p8["errors"] = p8["errors"].replace('for run in ["domain50", RUN]:', "for run in [RUN]:")
save("v2_04_interpretation", [
    md("# v2 Phase 4: Interpretation\nRandom Forest importance, the first levels of the Decision Tree with column names, and the Benign flows the multi-class model calls attacks. Reads only saved files; no Spark. Runtime: any."),
    code(p8_setup),
    md("## Feature importance"), code(p8["importance"]),
    md("## Decision Tree rules (top levels)"), code(p8["rules"]),
    md("## Errors on real traffic"), code(p8["errors"]),
])
print("ok")
