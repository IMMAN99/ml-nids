# Appended to build.py: Phase 7 evaluation notebook.
EV = {}
EV["settings"] = '''RUNS = ["domain42", "domain42_nowin", "data", "data_nowin", "domain50", "domain50_timefix", "domain46"]   # all rounds; _timefix = timestamp leak fixed
TASKS = ["binary", "multi"]
TEST_SETS = ["test_balanced", "test_natural"]   # balanced like train; natural = real 89/11 mix (real false-alarm rate)
WIN = ("fwd_init_win_bytes", "bwd_init_win_bytes")
# Shafi et al. 2025, Table 6: per-class F1 of their best model (comparison only; their test set differs)
PAPER_F1 = {"Benign": 0.94, "Bot": 0.99, "DoS_HULK": 0.84, "DoS_Golden_Eye": 0.93, "DDoS_LOIC_HTTP": 0.90,
            "DoS_SlowHTTP": 0.92, "DoS_Slowloris": 0.97, "DDoS_HOIC": 0.93, "Brute_Force_FTP": 0.99, "Brute_Force_SSH": 0.98}'''
EV["load"] = '''from pyspark.ml.classification import DecisionTreeClassificationModel, RandomForestClassificationModel
from pyspark.ml.feature import StringIndexerModel, VectorAssembler
from pyspark.ml.evaluation import MulticlassClassificationEvaluator as MCE, BinaryClassificationEvaluator as BCE
from xgboost.spark import SparkXGBClassifierModel

spark, CORES = start_spark()
GPU = shutil.which("nvidia-smi") is not None and subprocess.run(["nvidia-smi"], capture_output=True).returncode == 0
tests = {name: load_split(spark, name).cache() for name in TEST_SETS}   # first time these splits are read
kept = pd.read_csv(f"{BASE}/reports/feature_report.csv").query("status == 'kept'")["column"].tolist()

def features_for(run):
    """The exact feature list each run was trained on (same rules as 04_models)."""
    base = list(DOMAIN46) if run.startswith("domain46") else list(DOMAIN50) if run.startswith("domain50") else list(DOMAIN42) if run.startswith("domain42") else list(kept)
    return [c for c in base if c not in WIN] if "_nowin" in run else base

LOADERS = {"dt": DecisionTreeClassificationModel, "rf": RandomForestClassificationModel, "xgb": SparkXGBClassifierModel}'''
EV["evaluate"] = '''def evaluate(pred, labels, binary):
    """Per-class precision/recall/F1, macro- and weighted-F1, Benign FPR; ROC-AUC and PR-AUC for binary; confusion counts."""
    pred = pred.select("y", "prediction", *(["probability"] if binary else [])).cache()
    ev = MCE(labelCol="y", predictionCol="prediction")
    m = {}
    for i, l in enumerate(labels):
        for name, metric in [("precision", "precisionByLabel"), ("recall", "recallByLabel"), ("f1", "fMeasureByLabel")]:
            m[f"{name}_{l}"] = ev.evaluate(pred, {ev.metricName: metric, ev.metricLabel: float(i)})
    m["macro_f1"] = float(np.mean([m[f"f1_{l}"] for l in labels]))
    m["weighted_f1"] = ev.evaluate(pred, {ev.metricName: "f1"})   # MLlib "f1" is weighted by class size
    m["accuracy"] = ev.evaluate(pred, {ev.metricName: "accuracy"})
    m["min_recall"] = min(m[f"recall_{l}"] for l in labels)
    m["min_recall_class"] = min(labels, key=lambda l: m[f"recall_{l}"])
    m["benign_fpr"] = 1 - m[f"recall_{labels[0]}"]               # class 0 is Benign in both tasks
    if binary:                                                   # PR-AUC is the honest score on the 89/11 test set
        b = BCE(labelCol="y", rawPredictionCol="probability")
        m["roc_auc"] = b.evaluate(pred, {b.metricName: "areaUnderROC"})
        m["pr_auc"] = b.evaluate(pred, {b.metricName: "areaUnderPR"})
    cm = pred.groupBy("y", "prediction").count().toPandas()
    pred.unpersist()
    return m, cm'''
EV["run"] = '''rows, cms = [], []
for run in RUNS:
    feats = features_for(run)
    assembler = VectorAssembler(inputCols=feats, outputCol="features")
    for task in TASKS:
        out = f"{BASE}/models/{run}/{task}"
        if task == "binary":
            labels = ["Benign", "Attack"]
            add_y = lambda d: d.withColumn("y", F.col("is_attack").cast("double"))
        else:
            indexer = StringIndexerModel.load(f"{out}/label_indexer")   # same label order as in training
            labels = list(indexer.labels)
            add_y = indexer.transform
        assert labels[0] == "Benign"
        for name, loader in LOADERS.items():
            if not os.path.exists(f"{out}/{name}"):
                continue                                               # e.g. no DT/XGB for the _nowin runs
            model = loader.load(f"{out}/{name}")
            if name == "xgb" and not GPU:
                model.set(model.getParam("device"), "cpu")             # trained on GPU; predict on CPU
            for test in TEST_SETS:
                t0 = time.time()
                test_df = fix_time_columns(tests[test], time_columns()) if run.endswith("_timefix") else tests[test]
                data = assembler.transform(add_y(test_df)).select("features", "y")
                m, cm = evaluate(model.transform(data), labels, task == "binary")
                rows.append({"run": run, "task": task, "model": name, "test_set": test, "n_features": len(feats),
                             "n_rows": int(cm["count"].sum()), "seconds": round(time.time() - t0, 1), **m})
                names = dict(enumerate(labels))
                cms.append(cm.assign(true=cm["y"].astype(int).map(names), pred=cm["prediction"].astype(int).map(names),
                                     run=run, task=task, model=name, test_set=test)
                             [["run", "task", "model", "test_set", "true", "pred", "count"]])
                print(f"{run:15s} {task:6s} {name:3s} {test:13s} macro-F1 {m['macro_f1']:.4f}  "
                      f"Benign FPR {m['benign_fpr']:.4f}  min recall {m['min_recall']:.4f} ({m['min_recall_class']})")

results = pd.DataFrame(rows)
results.to_csv(f"{BASE}/reports/test_results.csv", index=False)
pd.concat(cms).to_csv(f"{BASE}/reports/confusion_matrices.csv", index=False)'''
EV["tables"] = '''# Main comparison: macro-F1 and Benign FPR per feature set and model, for each task and test set
for task in TASKS:
    for col in ["macro_f1", "benign_fpr"]:
        t = results[results.task == task].pivot_table(index=["run"], columns=["test_set", "model"], values=col).reindex(RUNS)
        print(f"\\n{task} - {col}"); display(t.round(4))
display(results[results.task == "binary"].pivot_table(index="run", columns=["test_set", "model"], values="pr_auc").reindex(RUNS).round(4))'''
EV["cm"] = '''def plot_cm(run, task, model, test):
    """Row-normalised confusion matrix: each row shows where the flows of one true class went."""
    c = pd.read_csv(f"{BASE}/reports/confusion_matrices.csv").query(
        "run == @run and task == @task and model == @model and test_set == @test")
    order = list(c.groupby("true")["count"].sum().sort_values(ascending=False).index)
    mat = c.pivot_table(index="true", columns="pred", values="count", fill_value=0).reindex(index=order, columns=order, fill_value=0)
    norm = mat.div(mat.sum(axis=1), axis=0)
    plt.figure(figsize=(8, 7) if task == "multi" else (4, 3.5))
    plt.imshow(norm, cmap="Blues", vmin=0, vmax=1)
    plt.xticks(range(len(order)), order, rotation=60, ha="right"); plt.yticks(range(len(order)), order)
    for i in range(len(order)):
        for j in range(len(order)):
            if norm.iloc[i, j] >= 0.005:
                plt.text(j, i, f"{norm.iloc[i, j]:.2f}", ha="center", va="center", fontsize=7,
                         color="white" if norm.iloc[i, j] > 0.5 else "black")
    plt.xlabel("predicted"); plt.ylabel("true"); plt.title(f"{run} / {task} / {model} / {test}")
    plt.tight_layout(); plt.savefig(f"{BASE}/reports/cm_{run}_{task}_{model}_{test}.png", dpi=150); plt.show()

# Best model of each feature set (by test_balanced macro-F1), shown on test_natural
for task in TASKS:
    for run in ["domain42", "domain50", "domain46"]:
        r = results.query("task == @task and run == @run and test_set == 'test_balanced'")
        best = r.loc[r.macro_f1.idxmax(), "model"]
        plot_cm(run, task, best, "test_natural")'''
EV["paper"] = '''# Per-class F1 of the best multi-class model per feature set (test_balanced) next to the paper
best = (results.query("task == 'multi' and test_set == 'test_balanced'")
               .sort_values("macro_f1", ascending=False).groupby("run").head(1).set_index("run").reindex(RUNS))
paper = pd.DataFrame({"paper (Shafi 2025)": PAPER_F1})
ours = pd.DataFrame({f"{run} ({best.loc[run, 'model']})": {l: best.loc[run, f"f1_{l}"] for l in PAPER_F1} for run in RUNS})
comparison = paper.join(ours).round(3)
comparison.to_csv(f"{BASE}/reports/paper_comparison.csv")
comparison'''
EV_CELLS = [
    md("# Phase 7: Final evaluation on the test sets\nThe test sets are read here for the first time. Every saved model from Round 1 (domain 42) and Round 2 (data-driven), with and without the window columns, is evaluated on:\n- `test_balanced`: same class mix as train/val;\n- `test_natural`: the real mix (about 89% Benign), so its Benign FPR is the real false-alarm rate.\n\nRuntime: **L4** (or T4 High-RAM): the XGBoost models were trained on GPU.\n\nOutputs on Drive `reports/`: `test_results.csv`, `confusion_matrices.csv`, `cm_*.png`, `paper_comparison.csv`."),
    md("## Step 0: Shared setup"), "SETUP",
    md("## Settings"), code(EV["settings"]),
    md("## Load the test sets and the feature lists"), code(EV["load"]),
    md("## Metrics\n- Per class: precision, recall, F1.\n- Summary: macro-F1 (every class counts the same), weighted-F1, accuracy, lowest recall.\n- Benign FPR = share of Benign flows flagged as attacks (false alarms).\n- Binary only: ROC-AUC and PR-AUC; PR-AUC is the better score when attacks are rare (`test_natural`)."), code(EV["evaluate"]),
    md("## Evaluate every saved model on both test sets"), code(EV["run"]),
    md("## Comparison tables"), code(EV["tables"]),
    md("## Confusion matrices (`test_natural`)"), code(EV["cm"]),
    md("## Comparison with the paper (Table 6)"), code(EV["paper"]),
    md("## Write down (text cell)\n1. Best model per task on `test_balanced` and `test_natural`; do the test scores match the `val` scores?\n2. Real false-alarm rate (Benign FPR on `test_natural`) for Round 1 vs Round 2.\n3. PR-AUC on `test_natural` (binary).\n4. Which classes are still confused (confusion matrices)?\n5. Where we beat or miss the paper's per-class F1, and why the comparison is only approximate."),
    md("""## Findings (Dec 16: Rounds 1-2; Dec 19: Round 3 domain50)
1. **Test vs val:** every model scores the same on `test_balanced` as on `val` (domain50 XGBoost: binary 0.9995 vs 0.9995, multi 0.9926 vs 0.9920), so model choice on `val` did not overfit.
   | Best model (XGBoost) | Binary macro-F1 (balanced / natural) | Multi macro-F1 (balanced / natural) |
   |---|---|---|
   | domain42 (Round 1) | 0.9577 / 0.8514 | 0.8437 / 0.7442 |
   | data-driven 58 (Round 2) | 0.9997 / 0.9991 | 0.9989 / 0.9756 |
   | domain50 (Round 3) | 0.9995 / 0.9992 | 0.9926 / 0.9315 |
2. **Real false-alarm rate (binary, `test_natural`):** domain42 8.7%; data-driven 58 0.04% (795 of 1,958,923 Benign flows); domain50 0.03% (663 flows). Missed attacks: 58 → 15 of 254,435; domain50 → 81.
3. **PR-AUC (binary, `test_natural`):** domain42 0.945; data-driven 58 1.000; domain50 1.000.
4. **Still confused (multi, `test_natural`):** domain50 XGBoost labels Benign flows as DoS_HULK (2,280), DoS_Slowloris (1,472) and Bot (460) out of ~2M Benign. Slowloris has only 393 flows, so its precision falls to 0.21 (F1 0.35) while its recall stays 0.9975; Bot precision 0.97, HULK 0.98. The 58-column model makes the same Slowloris mistake 230 times (precision 0.63). Every other class has F1 above 0.98.
5. **Paper (Table 6, `test_balanced`):** domain50 matches or beats the paper on 9 of 10 classes (e.g. DoS_HULK 0.997 vs 0.84); DoS_Slowloris is lower (0.931 vs 0.97). Approximate only: the paper used a different test set.

**Decision (Dec 19):** domain50 becomes the main feature set (every column has a domain reason; binary is as good as the 58). The cost is multi-class on real traffic: 0.9315 instead of 0.9756, caused by Benign flows labelled Slowloris, HULK and Bot."""),
]
save("05_evaluate", [c if c != "SETUP" else code(B[0]) for c in EV_CELLS])
