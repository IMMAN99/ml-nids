# Phase 8 code: read saved reports, no Spark. In Colab BASE = Drive project folder; locally BASE = repo root.
P8 = {}
P8["setup"] = '''import os, re, json
import pandas as pd, matplotlib.pyplot as plt
BASE = "/content/drive/MyDrive/Big Data/Project/ML-NIDS" if os.path.exists("/content") else "."
if BASE.startswith("/content"):
    from google.colab import drive
    drive.mount("/content/drive")
RUN = "domain50_timefix"   # main model (timestamp leak fixed)
ADDED8 = ["bwd_packets_IAT_mode", "fwd_mode_header_bytes", "max_header_bytes", "bwd_min_header_bytes",
          "bwd_packets_IAT_min", "bwd_mean_header_bytes", "bwd_init_win_bytes", "bwd_packets_IAT_max"]
os.makedirs(f"{BASE}/figures", exist_ok=True)'''
P8["importance"] = '''# Random Forest importance of the main model (top 15); orange = one of the 8 added columns
for task in ["binary", "multi"]:
    imp = pd.read_csv(f"{BASE}/reports/rf_importance_{RUN}_{task}.csv", index_col=0)["importance"].sort_values().tail(15)
    plt.figure(figsize=(8, 6))
    plt.barh(imp.index, imp.values, color=["tab:orange" if c in ADDED8 else "tab:blue" for c in imp.index])
    plt.title(f"Random Forest importance, domain50 ({task}); orange = added columns")
    plt.xlabel("importance (sum = 1)")
    plt.tight_layout()
    plt.savefig(f"{BASE}/figures/importance_{RUN}_{task}.png", dpi=150)
    plt.show()
    print(task, "top 5:", list(imp.index[::-1][:5]))'''
P8["rules"] = '''# Decision Tree rules: the first levels of the saved tree, with column names instead of "feature N"
def top_rules(task, depth=3):
    text = open(f"{BASE}/reports/dt_rules_{RUN}_{task}.txt").read()
    feats = json.loads(text.split("\\n")[0][len("features: "):])
    labels = json.loads(text.split("\\n")[1][len("labels: "):])
    out = []
    for line in text.split("\\n")[3:]:
        level = (len(line) - len(line.lstrip())) - 2          # toDebugString: root at 2 spaces, +1 per level
        if not line.strip() or line.startswith("Decision") or level > depth or (level == depth and "Predict" not in line):
            continue
        line = re.sub(r"feature (\\d+)", lambda m: feats[int(m.group(1))], line)
        line = re.sub(r"Predict: ([\\d.]+)", lambda m: "Predict: " + labels[int(float(m.group(1)))], line)
        out.append(line)
    return "\\n".join(out)

for task in ["binary", "multi"]:
    rules = top_rules(task)
    open(f"{BASE}/reports/dt_rules_{RUN}_{task}_top.txt", "w").write(rules)
    print(f"== {task} ==\\n{rules}\\n")'''
P8["errors"] = '''# Which Benign flows does the multi-class model call attacks on real traffic (test_natural)?
cm = pd.read_csv(f"{BASE}/reports/confusion_matrices.csv")
for run in ["domain50", RUN]:
    c = cm.query("run == @run and task == 'multi' and model == 'xgb' and test_set == 'test_natural'")
    if c.empty:
        continue
    fp = c[(c.true == "Benign") & (c.pred != "Benign")].sort_values("count", ascending=False)
    print(run, "Benign flows labelled as attacks:", int(fp["count"].sum()))
    print(fp[["pred", "count"]].head(5).to_string(index=False), "\\n")'''
