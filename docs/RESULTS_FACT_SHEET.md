# ML-NIDS results fact sheet

One page with every number the report and slides use. Source files are named in each section. All scores are macro-F1 unless stated.

Project: ML-based network intrusion detection, Big Data Analytics, IAUCTB, Fall 2026. Instructor: Dr. Reza Ravanmehr. TA: Ms. Mina Mashayekhi. Team: Iman Nazer Masouleh, Taha Afshari.
Stack: PySpark 4.0 MLlib and XGBoost (`SparkXGBClassifier`, `device="cuda"`) on Google Colab with an L4 GPU.

## 1. Dataset (`reports/label_counts.csv`, `reports/cleaning_summary.csv`)

- BCCC-CSE-CIC-IDS2018 (York University, Shafi et al. 2025): the corrected CSE-CIC-IDS2018, re-extracted with NTLFlowLyzer.
- Raw: 48,182,782 flows, 12 parquet files, 323 columns, 14 labels.
- Capture window: 14 Feb – 2 Mar 2018, 10 days. Benign on all 10 days; each attack on a single day.
- Dropped micro-classes (as the dataset authors did): Brute_Force_Web 536, Brute_Force_XSS 232, SQL_Injection 106, Infiltration 5 (879 flows).
- Cleaning: drop identifiers; text "not a complete handshake" turned into an `incomplete_handshake` flag, then all columns cast to numbers; NaN/inf/null set to the sentinel −1e9; protocol dropped (100% TCP); 3,879,410 exact duplicates removed (3,879,172 of them benign).
- Clean: 44,302,493 flows, 318 columns, 10 classes.

| Class | Clean flows | Share |
|---|---|---|
| Benign | 39,212,961 | 88.5% |
| DDoS_HOIC | 2,164,586 | 4.9% |
| DoS_HULK | 1,824,450 | 4.1% |
| DDoS_LOIC_HTTP | 289,527 | 0.65% |
| Bot | 286,092 | 0.65% |
| Brute_Force_FTP | 193,360 | 0.44% |
| Brute_Force_SSH | 188,229 | 0.42% |
| DoS_SlowHTTP | 105,550 | 0.24% |
| DoS_Golden_Eye | 29,475 | 0.07% |
| DoS_Slowloris | 8,263 | 0.02% |

## 2. Splits (`reports/split_summary.csv`)

- test_natural: 5% held out first, real class mix, 2,213,358 flows (1,958,923 benign, 393 Slowloris).
- Working pool: Benign capped at 1.5M, HOIC and HULK at 300k each; split 70/15/15 into train 2,200,939, val 471,219, test_balanced 471,686.
- Seeds 42 and 7. Class weights = total / (classes × count). All choices made on val only.

## 3. Models and hyperparameters (`reports_v2/val_results_v2_domain_*.csv`)

| Model | Grid (4 settings each) | Chosen binary | Chosen multi |
|---|---|---|---|
| Decision Tree | maxDepth 10, 20 × minInstancesPerNode 1, 50 | depth 20, min 1 | depth 20, min 1 |
| Random Forest | numTrees 50, 100 × maxDepth 15, 20 | 50 trees, depth 20 | 50 trees, depth 15 |
| XGBoost | max_depth 6, 10 × n_estimators 200, 400, lr 0.1 | depth 6, 400 trees | depth 10, 400 trees |

## 4. Feature rounds

| Round | Set | Features | Note |
|---|---|---|---|
| 1 | Domain 42 | 42 | Chosen by networking knowledge (`reports/features_domain42.csv`). 16.5% of train rows identical to a row of another class. |
| 2 | Domain 50 | 50 | Domain 42 + 8 high-importance columns. Ambiguity 0%. Leaky. |
| Final | Leak-safe 46 | 46 | Domain 50 minus 4 timestamp columns (`reports_v2/feature_set_v2_domain.csv`). |

Round 1 ambiguity by class (`reports/ambiguity_by_class.csv`): Bot, DDoS_HOIC, Brute_Force_SSH about 50%; Benign 9.4%; Slowloris 3.3%. On all 316 cleaned columns no row collides.

The 8 Round-2 additions: `bwd_packets_IAT_mode`, `fwd_mode_header_bytes`, `max_header_bytes`, `bwd_min_header_bytes`, `bwd_packets_IAT_min`, `bwd_mean_header_bytes`, `bwd_init_win_bytes`, `bwd_packets_IAT_max`.

## 5. The timestamp leak

- Found in the decision-tree rules of Domain 50: thresholds above 10^8 were Unix times. Example: `fwd_packets_IAT_max <= 1518812571.91` = Fri 16 Feb 2018, 20:22 UTC. 15 such split points in the binary tree, 27 in the multi-class tree (`reports/dt_rules_domain50_*.txt`).
- Cause: when a flow is too short to have a packet gap, NTLFlowLyzer writes the flow's capture time into 18 inter-arrival-time (IAT) columns instead of a gap.
- These are the flows with an incomplete handshake (`reports/handshake_by_label.csv`): FTP 100%, SlowHTTP 100%, Bot/SSH/HOIC 50%, Slowloris 39.4%, Benign 37.1%, GoldenEye 8.9%, HULK 1.2%, LOIC 0.07%.
- Train rows with a timestamp in any column (`reports/timestamp_values.csv`): SlowHTTP and FTP 100%, Bot/HOIC/SSH about 50%, Benign 36%.
- First fix (replace timestamps with the sentinel, "timefix") failed: the tree split on `bwd_packets_IAT_max <= -5.0E8` at level 3.
- Final fix: drop `fwd_packets_IAT_max` (was already in Domain 42), `bwd_packets_IAT_max`, `bwd_packets_IAT_min`, `bwd_packets_IAT_mode`.
- Day test (`reports_v2/day_gate.csv`), predicting the capture day of a benign flow: chance 0.102; Domain 50 0.346 (top column `fwd_packets_IAT_max`, importance 0.71); Leak-safe 46 0.204 (top `handshake_duration`, 0.21).

## 6. Results, XGBoost (`reports_v2/v1_vs_v2.csv`)

| Task · test | Domain 42 | Domain 50 (leaky) | Leak-safe 46 |
|---|---|---|---|
| Binary · balanced | 0.9577 | 0.9995 | 0.9993 |
| Binary · natural | 0.8514 | 0.9992 | 0.9987 |
| Multi · balanced | 0.8437 | 0.9926 | 0.8263 |
| Multi · natural | 0.7442 | 0.9315 | 0.8068 |
| Benign false-alarm rate · binary natural | 8.71% | 0.03% | 0.05% |

All three models, Leak-safe 46 (`reports_v2/test_results.csv`):

| Model | Binary bal. | Binary nat. | Multi bal. | Multi nat. |
|---|---|---|---|---|
| Decision Tree | 0.9992 | 0.9994 | 0.8229 | 0.8030 |
| Random Forest | 0.9989 | 0.9981 | 0.7908 | 0.7119 |
| XGBoost | 0.9993 | 0.9987 | 0.8263 | 0.8068 |

Binary confusion, XGBoost, test_natural: benign 1,958,028 correct, 895 false alarms; attacks 254,175 caught, 260 missed. PR-AUC 0.9998.

Per-class F1, XGBoost multi, test_natural: LOIC 1.000, HULK 0.999, GoldenEye 0.999, SSH 0.999, Benign 0.991, HOIC 0.968, FTP 0.823, Bot 0.670, SlowHTTP 0.598, Slowloris 0.022.

Main confusions (test_natural): Bot → HOIC 7,043 of 14,292 (49%); SlowHTTP → FTP 2,546 of 5,301 (48%); FTP → SlowHTTP 1,152 of 9,727 (12%); Benign → Slowloris 34,720 (1.8% of benign) against 393 real Slowloris (Slowloris recall 0.997, precision 0.011).

## 7. Why multi-class stops at 0.81 (`reports_v2/ambiguity_v2_domain.csv`, `overlap_v2_domain.csv`)

- Identical vectors across classes in train, Leak-safe 46: SlowHTTP 99.98%, FTP 99.99%, Bot/HOIC/SSH about 50%, Benign 4.0%.
- Test rows whose vector is also in train: 36% of test_balanced, 32% of test_natural.

## 8. Full test on every held-out flow (`reports_v2/full_test_*.csv`)

- 41,630,335 flows (= clean − train − val; 37,938,557 benign, 3,691,778 attacks), about 3 minutes per task in Spark.
- Binary: macro-F1 0.9985, PR-AUC 0.9996, 16,929 false alarms (0.04%), 3,517 attacks missed (0.10%).
- Multi-class: macro-F1 0.8071; 667,162 benign flows called Slowloris.
- Only flows with a never-seen vector (28,420,801): binary 0.9995, multi-class 0.948 over the 8 classes present (FTP and SlowHTTP have no unseen vectors).

## 9. What the final model uses (`reports_v2/rf_importance_v2_domain_*.csv`)

- Binary: `bwd_init_win_bytes` 0.170, `fwd_mode_header_bytes` 0.070, `max_header_bytes` 0.068, `handshake_duration` 0.063, `packets_count` 0.054.
- Multi-class: `bwd_mean_header_bytes` 0.076, `std_fwd_packets_delta_len` 0.056, `fwd_mode_header_bytes` 0.052, `fwd_packets_rate` 0.051, `bwd_min_header_bytes` 0.048.

## 10. Comparison with the dataset paper (paper: `reports/paper_comparison.csv`; ours: `reports_v2/test_results.csv`)

Per-class F1, Shafi et al. 2025 vs ours (Leak-safe XGBoost, test_balanced): Benign 0.94 vs 0.99; HULK 0.84 vs 1.00; LOIC 0.90 vs 1.00; GoldenEye 0.93 vs 1.00; SSH 0.98 vs 1.00; HOIC 0.93 vs 0.82; FTP 0.99 vs 0.82; Bot 0.99 vs 0.67; SlowHTTP 0.92 vs 0.60; Slowloris 0.97 vs 0.36. Different splits and feature sets, so this is context, not a contest.

## 11. Limits

One 2018 lab network; look-alike pairs need information outside flow statistics; Slowloris false alarms need a class threshold or second check; batch only (no streaming); day test 0.204 above chance 0.102 is believed to be real traffic change, not proven.
