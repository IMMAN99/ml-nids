# reports/: result tables of the first pipeline (v1)

The final, leak-safe results are in [`reports_v2/`](../reports_v2/README.md). The tables here cover the data steps and the earlier feature sets.

Names used in the files:

- **domain42**: Round 1, 42 features chosen by networking knowledge.
- **domain50**: Round 2, domain42 plus 8 columns. **Leaky**: 4 of its columns hold capture times.
- **domain50_timefix**: domain50 with the capture times replaced by `-1e9`. This first fix failed.
- **data**: the 58 features picked from the data. **Dropped experiment**, kept for the record. It is not part of the final results.
- **nowin**: the same set without the TCP initial-window columns.

## Data and cleaning

| File | Content |
|---|---|
| `label_counts.csv` | Raw flows per class |
| `quality_report.csv` | Missing, infinite and non-numeric values per column |
| `handshake_by_label.csv` | Share of incomplete TCP handshakes per class |
| `key_feature_medians.csv` | Medians of six key features per class |
| `cleaning_summary.csv` | Flows per class before and after cleaning |
| `split_summary.csv` | Flows per class in train, val and both test sets |

## Feature selection and checks

| File | Content |
|---|---|
| `features_domain42.csv` | The 42 features of Round 1 |
| `feature_report.csv` | All 316 columns ranked by importance, marked kept (the 58 of the dropped experiment) or dropped |
| `ambiguity_by_class.csv` | Train rows identical to a row of another class, per feature set (`data_kept*` rows: dropped experiment) |
| `ambiguity_pairs.csv` | Which classes share those identical rows (`data_kept*` rows: dropped experiment) |
| `train_test_overlap.csv` | Test rows whose feature values also appear in train (`data_kept` rows: dropped experiment) |
| `timestamp_values.csv` | **Leak evidence:** rows per class and column that hold a capture time |

## Validation scores (every setting tried)

| File | Content |
|---|---|
| `val_results_domain42_binary.csv` | domain42, attack or benign |
| `val_results_domain42_multi.csv` | domain42, 10 classes |
| `val_results_domain42_nowin_binary.csv` | domain42 without the window column, attack or benign, Random Forest only |
| `val_results_domain42_nowin_multi.csv` | domain42 without the window column, 10 classes, Random Forest only |
| `val_results_domain50_binary.csv` | domain50 (leaky), attack or benign |
| `val_results_domain50_multi.csv` | domain50 (leaky), 10 classes; rebuilt from the printed training log |
| `val_results_domain50_timefix_binary.csv` | Failed first fix, attack or benign |
| `val_results_data_binary.csv` | **Dropped 58-feature experiment**, attack or benign |
| `val_results_data_multi.csv` | **Dropped 58-feature experiment**, 10 classes |
| `val_results_data_nowin_binary.csv` | **Dropped 58-feature experiment** without the window columns, attack or benign |
| `val_results_data_nowin_multi.csv` | **Dropped 58-feature experiment** without the window columns, 10 classes |

## Test scores

| File | Content |
|---|---|
| `test_results.csv` | All v1 models on both test sets (`data*` rows: dropped experiment) |
| `confusion_matrices.csv` | Confusion counts of the same models (`data*` rows: dropped experiment) |
| `paper_comparison.csv` | F1 per class against Shafi et al. 2025 (`data*` columns: dropped experiment) |

## Random Forest importance

| File | Content |
|---|---|
| `rf_importance_domain42_binary.csv` | domain42, attack or benign |
| `rf_importance_domain42_multi.csv` | domain42, 10 classes |
| `rf_importance_domain42_nowin_binary.csv` | domain42 without the window column, attack or benign |
| `rf_importance_domain42_nowin_multi.csv` | domain42 without the window column, 10 classes |
| `rf_importance_domain50_binary.csv` | domain50 (leaky), attack or benign |
| `rf_importance_domain50_multi.csv` | domain50 (leaky), 10 classes |
| `rf_importance_domain50_timefix_binary.csv` | Failed first fix, attack or benign |
| `rf_importance_data_binary.csv` | **Dropped 58-feature experiment**, attack or benign |
| `rf_importance_data_multi.csv` | **Dropped 58-feature experiment**, 10 classes |
| `rf_importance_data_nowin_binary.csv` | **Dropped 58-feature experiment** without the window columns, attack or benign |
| `rf_importance_data_nowin_multi.csv` | **Dropped 58-feature experiment** without the window columns, 10 classes |

## Decision Tree rules

| File | Content |
|---|---|
| `dt_rules_domain50_binary.txt` | **Leak evidence:** thresholds around 1.5 billion are dates |
| `dt_rules_domain50_multi.txt` | **Leak evidence:** the same in the 10-class tree |
| `dt_rules_domain50_timefix_binary.txt` | Full tree after the failed first fix |
| `dt_rules_domain50_timefix_binary_top.txt` | Its first levels; the split `bwd_packets_IAT_max <= -5.0E8` shows why the fix failed |
| `dt_rules_domain50_timefix_binary_top3.txt` | A shorter cut of the same tree |

Two figures also belong to the dropped 58-feature experiment: `figures/cm_data_binary_xgb_test_natural.png` and `figures/cm_data_multi_xgb_test_natural.png`.
