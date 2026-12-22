# reports_v2/: final, leak-safe results (v2)

These tables come from the notebooks in `notebooks_v2/`. The final feature set is called `v2_domain` in the files: 46 features, which is Domain 50 without the 4 columns that hold capture times. No file here belongs to the dropped 58-feature experiment.

## Finding and testing the leak

| File | Content |
|---|---|
| `audit_report.csv` | Every raw column with dates or negative values, the share per class, and the verdict (keep or drop) |
| `audit_by_class_day.csv` | The same check per class and capture day |
| `feature_set_v2_domain.csv` | The 46 final features |
| `leak_gate.csv` | First leak test: it failed, because ordinary columns also reveal the short flows |
| `day_gate.csv` | Day test: how well the features predict the capture day of a benign flow |
| `ambiguity_v2_domain.csv` | Train rows identical to a row of another class |
| `overlap_v2_domain.csv` | Test rows whose feature values also appear in train |

## Scores

| File | Content |
|---|---|
| `val_results_v2_domain_binary.csv` | Validation scores of every setting, attack or benign |
| `val_results_v2_domain_multi.csv` | Validation scores of every setting, 10 classes |
| `test_results.csv` | All three models on both test sets |
| `confusion_matrices.csv` | Confusion counts of the same models |
| `v1_vs_v2.csv` | XGBoost before and after the leak fix |
| `v1_vs_v2_per_class_multi.csv` | F1 per class before and after the leak fix, `test_natural` |
| `full_test_results.csv` | Final model on all 41,630,335 held-out flows, and on unseen vectors only |
| `full_test_confusion.csv` | Confusion counts of the full test |
| `full_test_counts.csv` | Held-out flows per class, and the share whose vector is also in train |

## Interpretation

| File | Content |
|---|---|
| `rf_importance_v2_domain_binary.csv` | Random Forest importance, attack or benign |
| `rf_importance_v2_domain_multi.csv` | Random Forest importance, 10 classes |
| `dt_rules_v2_domain_binary.txt` | Full Decision Tree, attack or benign |
| `dt_rules_v2_domain_binary_top.txt` | Its first levels, with column names |
| `dt_rules_v2_domain_multi.txt` | Full Decision Tree, 10 classes |
| `dt_rules_v2_domain_multi_top.txt` | Its first levels, with column names |
