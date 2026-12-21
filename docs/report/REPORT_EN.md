# ML-NIDS: Machine Learning Network Intrusion Detection on BCCC-CSE-CIC-IDS2018

Dec 20, 2026 · @Iman Nazer Masouleh

Big Data Analytics course project, Islamic Azad University Central Tehran Branch. Instructor: Dr. Reza Ravanmehr. Team: Iman Nazer Masouleh, Taha Afshari.

## Abstract

We built a machine-learning network intrusion detection system on BCCC-CSE-CIC-IDS2018, a dataset of 48.2 million labelled network flows with over 300 features. The whole pipeline runs on Apache Spark 4.0 (PySpark MLlib) and XGBoost on Google Colab: ingestion, cleaning, balanced sampling, feature selection, training of Decision Tree, Random Forest and XGBoost models, and evaluation on a balanced test set and on a test set with the real class mix.

The final model, XGBoost on 46 leak-safe features, separates attacks from benign traffic with macro-F1 0.9985 on all 41.6 million flows not used for training, with a false-alarm rate of 0.04%. Telling the ten traffic types apart reaches macro-F1 0.807. Its errors are confined to flows whose feature values are identical to flows of another class.

The main methodological finding is a label leak in the dataset itself. When a flow has no packet gap to measure, 18 inter-arrival-time features hold the flow’s capture timestamp. Because each attack was recorded on a single day, the timestamp reveals the label. With these features, multi-class macro-F1 was 0.93; without them it is 0.81. We show how the leak was found, removed and verified.

## 1. Introduction

A network intrusion detection system (NIDS) watches traffic and raises an alarm when a connection looks like an attack. Signature-based systems only catch attacks they already know; machine-learning systems learn the statistical shape of attack traffic from labelled flows and can generalise to variants.

Flow datasets are large: a few weeks of traffic in one lab network produce tens of millions of records. This makes the task a big-data problem. The data does not fit comfortably in a single pandas DataFrame, so every step must run on a distributed engine, and class imbalance (about 89% benign traffic) must be handled without throwing away the rare attacks.

The project had four goals:

1.  Build a reproducible, scalable pipeline on Spark that goes from raw parquet files to evaluated models.

2.  Separate benign traffic from attacks with a high detection rate and a low false-alarm rate (binary task).

3.  Identify the type of attack among nine attack classes (multi-class task).

4.  Keep the models interpretable, so that a security analyst can see which features drive each decision.

## 2. Dataset

BCCC-CSE-CIC-IDS2018 is the corrected version of CSE-CIC-IDS2018, released by the Behaviour-Centric Cybersecurity Center at York University \[1, 2\]. The authors re-extracted the original packet captures with their NTLFlowLyzer tool, re-labelled attacks by attacker IP instead of by time window, and removed UDP attacks that had been mislabelled.

We used the Hugging Face parquet mirror \[3\]: 48,182,782 flows, 323 columns, 14 labels. After cleaning (Section 4), 44,302,493 flows and 318 columns remain in ten classes.

| Class           | Flows after cleaning | Share |
|-----------------|----------------------|-------|
| Benign          | 39,212,961           | 88.5% |
| DDoS_HOIC       | 2,164,586            | 4.9%  |
| DoS_HULK        | 1,824,450            | 4.1%  |
| DDoS_LOIC_HTTP  | 289,527              | 0.65% |
| Bot             | 286,092              | 0.65% |
| Brute_Force_FTP | 193,360              | 0.44% |
| Brute_Force_SSH | 188,229              | 0.42% |
| DoS_SlowHTTP    | 105,550              | 0.24% |
| DoS_Golden_Eye  | 29,475               | 0.07% |
| DoS_Slowloris   | 8,263                | 0.02% |

The largest class is 4,700 times the smallest. Four further labels (Brute_Force_Web, Brute_Force_XSS, SQL_Injection, Infiltration) have 879 flows together; like the dataset authors \[1, Sect. 3.1\], we excluded them.

Each attack was run on one or two specific days between 14 February and 2 March 2018, while benign traffic was recorded on all ten capture days. This detail matters for the leak described in Section 6.

## 3. Related work

The original CSE-CIC-IDS2018 \[4, 5\] became a standard NIDS benchmark, but later studies showed that its CICFlowMeter features contained extraction errors and its labels were assigned by time window, so some “attack” flows were normal traffic. Models trained on it often learned these artefacts instead of attack behaviour.

Shafi et al. \[1\] answered this with NTLFlowLyzer \[6\], a new flow analyser with more than 300 features, and released the corrected BCCC-CSE-CIC-IDS2018. They label by attacker IP, profile each attack, and report per-class F1 for several classifiers (their Table 6). Their best model reaches F1 between 0.84 (DoS_HULK) and 0.99 (Bot, Brute_Force_FTP).

Our work differs in three ways:

- **Scale and tooling:** everything runs in Spark on the full 44 million flows, not a sample in memory.

- **Evaluation:** besides a balanced test set, we test on a 2.2 million-flow set with the real class mix, and finally on all 41.6 million unused flows, because false-alarm rates measured on balanced data hide the cost of an 89% benign stream.

- **Leak audit:** we checked features for values that identify the capture day. This found a leak (Section 6) that per-class scores in the literature do not account for.

Because the test sets differ, per-class F1 values from \[1\] are a reference, not a head-to-head comparison.

## 4. Method

Figure 1 shows the pipeline. Every step is a Colab notebook in the project repository \[9\]; Spark runs in local mode with 75% of the machine’s RAM for the driver.

![ML-NIDS pipeline](../../figures/pipeline.png)

*Figure 1: ML-NIDS pipeline. Solid arrows are data flow; dashed purple arrows are diagnoses that fed back into feature selection; the dashed red arrow is the leak fix.*

### 4.1 Ingestion

The 12 parquet chunks are downloaded from Hugging Face and the row count of every file is checked against its parquet footer before anything is read. All 48,182,782 rows were present.

### 4.2 Cleaning

- **Identifier columns dropped:** flow_id, timestamp, source and destination IP and port. Labels were built from attacker IPs \[1\], so keeping them would let a model memorise addresses instead of behaviour.

- **Excluded classes:** the four classes with 879 flows in total (Section 2).

- **Text to numbers:** 18 numeric columns were stored as text, with the value “not a complete handshake” in some rows. That fact is kept as a 0/1 column incomplete_handshake before the columns are cast to numbers.

- **Missing values:** null, NaN and infinity become one sentinel, -1e9, which is below every real value, so a tree can split “missing” from real values in one step.

- **Constant column:** protocol is TCP in 100% of rows and was dropped.

- **Duplicates:** 3,879,410 exact duplicate rows were removed (almost all benign), so the same row cannot sit in both train and test.

### 4.3 Splits

- test_natural: a random 5% of all flows (2,213,358) with the real class mix, set aside first.

- From the rest, a balanced working set: benign undersampled to 1.5 million, DDoS_HOIC and DoS_HULK to 300,000 each, smaller classes kept whole.

- The working set is split 70/15/15 into train (2,200,939), val (471,219) and test_balanced (471,686).

The two test sets are not read until final evaluation.

### 4.4 Feature sets

All feature selection used train only.

- **Domain 42 (Round 1):** 42 features chosen per attack family from domain knowledge (rates, packet counts, flag ratios, header and window sizes, durations).

- **Domain 50 (Round 2):** Domain 42 plus 8 features ranked highest by Random Forest importance among the columns that separated the classes confused in Round 1.

- **Leak-safe 46 (Round 3, final):** Domain 50 minus the 4 inter-arrival-time features that carry the capture timestamp (Section 6).

### 4.5 Models

Decision Tree and Random Forest from Spark MLlib, XGBoost through its PySpark estimator on an NVIDIA L4 GPU. Class weights total / (k × count) are computed on train and passed to every model, so rare attacks count as much as benign traffic. Hyper-parameters (tree depth, minimum instances per node, number of trees, boosting rounds) were picked by a small grid search on val by macro-F1.

### 4.6 Metrics

- **Macro-F1:** the mean F1 over classes, so each attack class counts equally; this is the main score.

- **Benign false-positive rate (FPR):** the share of benign flows flagged as attacks; on real traffic this decides how many false alarms an analyst sees.

- **PR-AUC (binary):** robust under heavy imbalance.

- Per-class precision, recall, F1 and confusion matrices.

## 5. Results

### 5.1 Feature-set rounds

XGBoost was the best model in every round. The table gives its macro-F1 on test_balanced / test_natural.

| Feature set                   | Binary macro-F1 | Binary benign FPR | Multi macro-F1  |
|-------------------------------|-----------------|-------------------|-----------------|
| Domain 42 (Round 1)           | 0.9577 / 0.8514 | 8.7%              | 0.8437 / 0.7442 |
| Domain 50 (Round 2, leaky)    | 0.9995 / 0.9992 | 0.03%             | 0.9926 / 0.9315 |
| Leak-safe 46 (Round 3, final) | 0.9993 / 0.9987 | 0.05%             | 0.8263 / 0.8068 |

Round 1 hit a ceiling: 16.5% of train rows had a feature vector identical to a row of another class, so no model could separate them. Adding 8 columns removed every such collision and lifted all scores. Section 6 shows that part of that lift came from a timestamp leak; Round 3 is the honest result.

### 5.2 Final model on the test sets

Leak-safe 46, all three models (test_balanced / test_natural):

| Model         | Binary macro-F1 | Binary benign FPR | Multi macro-F1  | Multi benign FPR |
|---------------|-----------------|-------------------|-----------------|------------------|
| Decision Tree | 0.9992 / 0.9994 | 0.01%             | 0.8229 / 0.8030 | 1.8%             |
| Random Forest | 0.9989 / 0.9981 | 0.07%             | 0.7908 / 0.7119 | 1.8%             |
| XGBoost       | 0.9993 / 0.9987 | 0.05%             | 0.8263 / 0.8068 | 1.8%             |

Per-class F1 of XGBoost on test_natural: DDoS_LOIC_HTTP 1.000, DoS_HULK 0.999, Brute_Force_SSH 0.999, DoS_Golden_Eye 0.999, Benign 0.991, DDoS_HOIC 0.968, Brute_Force_FTP 0.823, Bot 0.670, DoS_SlowHTTP 0.598, DoS_Slowloris 0.022.

The weak classes fail for one reason. Half of Bot flows are predicted as DDoS_HOIC; DoS_SlowHTTP and Brute_Force_FTP are confused with each other; and 1.8% of benign flows are called DoS_Slowloris, which swamps the 393 real Slowloris flows in test_natural.

### 5.3 Final model on the full data

To check that the 2.2 million-flow sample is representative, the final XGBoost model was applied to every cleaned flow not used for training or validation: 44,302,493 − 2,200,939 − 471,219 = 41,630,335 flows (the notebook stops if this count does not hold).

| Task                        | Flows      | Macro-F1 | Benign FPR | Notes                                                                                 |
|-----------------------------|------------|----------|------------|---------------------------------------------------------------------------------------|
| Binary                      | 41,630,335 | 0.9985   | 0.04%      | 16,929 false alarms out of 37.9M benign; 3,517 of 3.69M attacks missed; PR-AUC 0.9996 |
| Multi                       | 41,630,335 | 0.8071   | 1.8%       | 667,162 benign flows called DoS_Slowloris                                             |
| Binary, unseen vectors only | 28,420,801 | 0.9995   | 0.02%      | flows whose 46 values never occur in train                                            |
| Multi, unseen vectors only  | 28,420,801 | 0.9478   | 0.01%      | over the 8 classes present; FTP and SlowHTTP have no unseen flows                     |

The full-data scores match test_natural (0.9987 and 0.8068). On flows whose feature vector never appears in train, multi-class macro-F1 rises to 0.948: every multi-class error sits in flows that look exactly like training flows of another class (Section 7).

## 6. Data leakage analysis

### 6.1 How it was found

While reading the Decision Tree rules of the Domain 50 model, we saw split thresholds around 1.5 × 10⁹ on inter-arrival-time (IAT) features, which should hold seconds between packets. Converted as Unix time, these values fall between 14 February and 2 March 2018: the capture dates.

### 6.2 Cause

An audit of the raw data showed that 18 IAT columns (packet, forward and backward IAT max, min, mean, median, mode and total) hold exactly the flow’s own capture timestamp whenever there is no gap to measure, for example a flow with no return packets. The match with each row’s own timestamp was 100%.

Because every attack ran on a single day, a date identifies the label. Shares of affected rows per class: Brute_Force_FTP and DoS_SlowHTTP 100%, DDoS_HOIC, Bot and Brute_Force_SSH about 50%, Benign 36%. Four of these columns were in Domain 50 (one, fwd_packets_IAT_max, already in Domain 42).

Replacing the dates with the missing-value sentinel was not enough: the sentinel itself still marked the affected rows, and a tree split on it. The columns were therefore dropped, giving the 46-feature set.

### 6.3 Verification

A first gate asked whether the 46 features can still predict which rows were affected. They can, with 100% accuracy, but each time through one ordinary structural column such as bwd_packets_count or duration. An affected row is simply a flow with no return traffic, which is legitimate information, so this gate could not tell structure from a date leak.

The decisive test asks whether the features still reveal the capture day. Benign traffic exists on all ten days, so a Decision Tree was trained to predict the day of benign flows (30,000 per day):

| Feature set          | Day accuracy | Top feature (importance)   |
|----------------------|--------------|----------------------------|
| Chance (largest day) | 0.102        | —                          |
| Domain 50            | 0.346        | fwd_packets_IAT_max (0.71) |
| Leak-safe 46         | 0.204        | handshake_duration (0.21)  |

With Domain 50 one timestamp column does most of the work. With the 46 features no column dominates, and the Decision Tree rules contain no date-like thresholds. We read the remaining signal, twice chance, as real day-to-day variation in benign traffic; this is a judgement, not a proof.

### 6.4 Effect

Binary results are almost unchanged (test_natural macro-F1 0.9992 → 0.9987), so attack detection does not depend on the leak. Multi-class drops from 0.9315 to 0.8068: the leak was what separated classes whose flows look the same, such as Bot and DDoS_HOIC, or DoS_SlowHTTP and Brute_Force_FTP. Domain 42 also contained one leaking column, so its scores are slightly optimistic too.

## 7. Discussion and limitations

**Identical flows set the multi-class ceiling.** With the 46 features, 99.98% of DoS_SlowHTTP and 99.99% of Brute_Force_FTP training rows are identical to a row of another class, as are about half of Bot, DDoS_HOIC and Brute_Force_SSH rows and 4% of benign rows. These are short flows without return traffic; the flow features alone cannot tell which attack produced them. Better models will not fix this; richer context would (payload, the sequence of flows from one host, or time windows).

**Overlap between train and test.** About a third of test rows share their exact feature vector with a training row (36% in test_balanced, 32% in test_natural). They are distinct flows with the same shape, not duplicates (duplicates were removed before splitting). Scoring only unseen vectors raises the scores (binary 0.9995, multi 0.948), so the overlap does not inflate the results; it is where the errors are.

**Benign flows called Slowloris.** 1.8% of benign flows match the shape of slow DoS flows. In a deployment, multi-class labels should be shown only for flows that the binary model already flags, where the binary false-alarm rate is 0.04%.

**Lab data.** The traffic comes from one simulated network in 2018. Window-size and header-size features rank high and may be specific to that lab’s operating systems. The model must be tested on a second network before any real use.

**Evaluation scope.** Hyper-parameter search was small, and no cross-validation was run because the data is large; whole capture days were not held out because most attacks occur on a single day, so leaving a day out removes the class from training.

## 8. Conclusion and future work

A Spark and XGBoost pipeline on 44 million flows detects attacks with macro-F1 0.9985 and a 0.04% false-alarm rate on 41.6 million unseen flows. Attack-type identification reaches 0.807 overall and 0.948 on flows whose features do not collide with another class.

The most important lesson is about the data. A label leak inside the feature extractor’s output made multi-class results look 12 points better than they are. It was found by reading the model’s rules, confirmed on the raw data, and removed. Checking feature values against capture dates should be a standard step for any dataset where attacks were recorded on separate days.

Future work:

- Add flow context (sequences per host, time windows) to separate classes whose single flows are identical.

- Show attack types only for flows the binary model flags, to remove the benign-to-Slowloris confusion.

- Test on a second network; deploy as a model registry with real-time inference on streaming traffic.

## References

1.  Shafi, M., Lashkari, A. H., & Roudsari, A. H. (2025). Toward Generating a Large Scale Intrusion Detection Dataset and Intruders Behavioral Profiling Using Network and Transportation Layers Traffic Flow Analyzer (NTLFlowLyzer). *Journal of Network and Systems Management*, 33, 44. [doi:10.1007/s10922-025-09917-0](https://doi.org/10.1007/s10922-025-09917-0)

2.  BCCC-CSE-CIC-IDS2018 dataset, Behaviour-Centric Cybersecurity Center, York University. [Dataset page](https://www.yorku.ca/research/bccc/ucs-technical/cybersecurity-datasets-cds/large-scale-intrusion-detection-dataset-bccc-cse-cic-ids2018/)

3.  BCCC-CSE-CIC-IDS2018 parquet mirror on Hugging Face. [init5iv3/BCCC-CSE-CIC-IDS2018](https://huggingface.co/datasets/init5iv3/BCCC-CSE-CIC-IDS2018)

4.  Sharafaldin, I., Lashkari, A. H., & Ghorbani, A. A. (2018). Toward Generating a New Intrusion Detection Dataset and Intrusion Traffic Characterization. *Proc. 4th International Conference on Information Systems Security and Privacy (ICISSP)*, 108–116.

5.  CSE-CIC-IDS2018 dataset, Canadian Institute for Cybersecurity, University of New Brunswick. [Dataset page](https://www.unb.ca/cic/datasets/ids-2018.html)

6.  NTLFlowLyzer source code. [github.com/ahlashkari/NTLFlowLyzer](https://github.com/ahlashkari/NTLFlowLyzer)

7.  Apache Spark MLlib guide. [spark.apache.org](https://spark.apache.org/docs/latest/ml-guide.html)

8.  XGBoost PySpark estimator. [xgboost.readthedocs.io](https://xgboost.readthedocs.io/en/stable/tutorials/spark_estimator.html)

9.  Project repository. [github.com/IMMAN99/ml-nids](https://github.com/IMMAN99/ml-nids)
