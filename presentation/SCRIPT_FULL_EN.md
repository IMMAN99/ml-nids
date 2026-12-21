# ML-NIDS presentation script (English)

Full version: 32 slides, about 18 minutes at a calm pace (about 2,300 words). Iman presents slides 1–15 (data, pipeline and how the leak was found); Taha presents slides 16–32 (the fix, results and conclusions). The 10-minute version is in [SCRIPT_10MIN_EN.md](SCRIPT_10MIN_EN.md). The same text is in each slide’s speaker notes. Every number matches the v2 reports in the repository.

## Slide 1 · ML-NIDS: Leak-Safe Intrusion Detection at 44-Million-Flow Scale

*Speaker: Iman*

Good morning. We built a machine-learning intrusion detection system on 48 million network flows using Spark and XGBoost. The most important part of our story is not the high score we first got, but how we found that part of it came from a leak in the data, and what the honest numbers are.

## Slide 2 · Attack detection is near-perfect; attack typing is honest at 0.81

*Speaker: Iman*

Here is the whole talk in one slide. Our final model separates attacks from normal traffic with macro-F1 0.9985 on all 41.6 million flows it never saw, with a false-alarm rate of 0.04 percent. Identifying the exact attack type reaches 0.807. And the most important finding: our earlier multi-class score was about 12 points too high, because a leak in the dataset let the model read the capture date. We found it, removed it, and these are the honest numbers.

## Slide 3 · 44.3M clean flows, 10 classes, one class is 88.5% of them

*Speaker: Iman*

Our data is BCCC-CSE-CIC-IDS2018, the corrected version of the well-known CIC-IDS2018, published by York University in 2025. We read all 48.2 million flows. After cleaning, 44.3 million remain in ten classes. The imbalance is extreme: benign traffic is 88.5 percent, and the largest class is 4,700 times the smallest. We removed four tiny classes with 879 flows in total, exactly as the dataset authors did. One more fact matters later: each attack was recorded on a single day, while benign traffic was recorded on all ten days.

## Slide 4 · A gatekeeper raises the alarm; a diagnostician names the attack

*Speaker: Iman*

We solve two tasks. The binary task is the gatekeeper: is this flow an attack or not. The multi-class task is the diagnostician: which of the ten classes is it. We never use accuracy as the main score, because a model that says benign for everything already gets 88.5 percent accuracy and catches nothing. Instead we use macro-F1, where every class counts equally, and the benign false-alarm rate, which decides how many false alerts an analyst sees in real traffic.

## Slide 5 · One Spark pipeline, from raw parquet to a leak-checked model

*Speaker: Iman*

This is our whole pipeline. Everything heavy runs in PySpark 4.0 on Colab: we read the 12 parquet files, check that the row count matches, clean, deduplicate and save a cached copy. Then we split the data, train three tree models on three feature rounds, and at the end we added a leak check in red, which is the turning point of this project, followed by a test on every flow the model never saw.

## Slide 6 · Six cleaning steps, each one counted

*Speaker: Iman*

Cleaning had six steps and we counted rows after each one. We removed identifier columns like IP addresses, because they describe the lab machines, not attack behaviour. We dropped four tiny classes. Some numeric columns held the text “not a complete handshake”, so we turned that into a flag. Missing and infinite values became a sentinel of minus one billion. Protocol was always TCP, so it went. And we removed almost 3.9 million exact duplicates, so the same row cannot appear in both training and test. Remember the sentinel; it comes back in the leak story.

## Slide 7 · Almost every duplicate was a benign flow

*Speaker: Iman*

Here are the cleaning counts per class. Nearly all of the 3.88 million duplicates were benign flows. Attacks lost almost nothing, a few hundred SSH flows and a handful of others. Five attack classes had no duplicates at all. The four micro-classes we dropped first together had only 879 flows, too few to learn or to test.

## Slide 8 · Two test views: one fair to rare attacks, one true to the real mix

*Speaker: Iman*

We hold out five percent first, before any sampling. That is test_natural, 2.2 million flows with the real mix: nearly two million benign and only 393 Slowloris. It tells us how many false alarms a real analyst would see. From the rest we cap the three largest classes so the training is not drowned by benign traffic, and split into train, validation and a balanced test. Rare classes get larger weights. Every choice, features and hyperparameters, is made on validation only.

## Slide 9 · Rows per class in each split

*Speaker: Iman*

This is the exact split. In training, benign is under half of the rows instead of 88 percent, so the model sees enough attacks. The natural test keeps the real proportions: 1.96 million benign against 393 Slowloris. Every class is present in every split, and the class weights correct for what remains of the imbalance.

## Slide 10 · Three tree models, from readable to strongest

*Speaker: Iman*

We use three tree models because flow features are tabular and trees handle that well without scaling. The decision tree is the simplest and fully readable; that readability turned out to be important. The random forest is more stable and ranks features. XGBoost on the GPU gives the best macro-F1, so it is our main model. Each one got a small hyperparameter grid, chosen only on validation.

## Slide 11 · A 4-setting grid per model, picked by validation macro-F1

*Speaker: Iman*

Here are the exact grids. Each model got four settings, and we kept the one with the best validation macro-F1. The differences inside each grid are small, usually in the third decimal, so the results are not sensitive to tuning. XGBoost trains on the GPU in about a minute per fit, which is what made trying several feature rounds practical.

## Slide 12 · 42 hand-picked features hit a ceiling: identical flows, different labels

*Speaker: Iman*

Round one used 42 features we chose from networking knowledge. It hit a wall. 16.5 percent of training rows have exactly the same feature values as a row from another class. For Bot, HOIC and SSH it is half of their rows. When two rows are identical, no model can tell them apart, so this is a ceiling, not a training problem. The binary false-alarm rate was 8.7 percent, which in real traffic means millions of false alerts.

## Slide 13 · Eight more columns, and the scores jumped almost to perfect

*Speaker: Iman*

In round two we added eight columns that the forest ranked highly. The scores jumped: 0.9995 binary and 0.99 multi-class on the balanced test. Classes that were identical in round one were suddenly separable. A jump like that should make you suspicious, not happy. So before calling it a result, we looked at what the models had actually learned.

## Slide 14 · The model was reading the calendar, not the traffic.

*Speaker: Iman*

This is the turning point of our project. The near-perfect score of round two was partly fake. The model had learned to read the calendar. In this dataset each attack was recorded on a single day, and some features were secretly holding the capture time. If you know the date, you know the attack. Let me show you how we caught it.

## Slide 15 · The decision tree split on numbers that are dates

*Speaker: Iman*

The decision tree gave it away, because we can read its rules. One rule said: if the maximum gap between forward packets is less than 1.5 billion seconds. That is 48 years, which makes no sense for a gap. But read as a Unix timestamp, it is Friday the 16th of February 2018, at 20:22. Every threshold above a hundred million was a date inside the capture window, between the 14th of February and the 2nd of March. The tree was cutting the data by day.

## Slide 16 · When there is no gap to measure, 18 timing columns store the clock

*Speaker: Taha*

Why does a timing column hold a date? The flow tool, NTLFlowLyzer, measures gaps between packets. When a flow has too few packets there is no gap to measure, and instead of leaving the value empty, it writes the capture timestamp. 18 such columns do this. For SlowHTTP and FTP brute force, every training row has a timestamp in one of them. Since benign traffic runs on all ten days and each attack on a single day, the date points straight to the attack.

## Slide 17 · The timestamp rows are the flows with an incomplete handshake

*Speaker: Taha*

This explains the whole pattern. The flows that hold a timestamp are the ones with an incomplete handshake: every FTP and SlowHTTP flow, exactly half of Bot, SSH and HOIC, and 37 percent of benign. These are tiny connections with almost no information except, by accident, the clock. Remove the clock and they become identical across classes, which is exactly the ambiguity we see in the final model.

## Slide 18 · Masking the dates was not enough, so we removed the columns

*Speaker: Taha*

Our first fix was to replace the timestamps with the missing-value sentinel. It did not work. The tree simply split on the sentinel: whether a flow had a date in that column still told it the attack. So we removed the four leaking columns that were in our feature set, which gives the leak-safe set of 46 features. We kept the version-one notebooks and results untouched, so the before-and-after comparison is honest.

## Slide 19 · Header sizes, flags, payload, rates and handshake timing

*Speaker: Taha*

For completeness, these are the 46 final features. Most are header sizes, TCP flag shares, payload statistics, rates and handshake timing. The five in blue are the round-two additions that are not timestamps. Of the original 42, only one column was removed, fwd_packets_IAT_max, because it carried the clock.

## Slide 20 · Day test: can the features guess which day a benign flow was captured?

*Speaker: Taha*

To check the fix, we asked a different question: from the features alone, can a model guess which day a benign flow was recorded? Chance is about 10 percent. With the leaky Domain 50 set it gets 35 percent, and one timestamp column does 71 percent of the work. With the leak-safe set it drops to 20 percent, and no single column dominates. The small rest is real day-to-day variation in normal traffic, not a clock.

## Slide 21 · Binary survives the fix; multi-class loses 12 points on real traffic

*Speaker: Taha*

Here is the honest comparison. For the binary task, removing the leak costs almost nothing: 0.9987 on natural traffic with 0.05 percent false alarms, so the model really separates attacks from normal traffic. For the multi-class task the score falls from 0.99 to 0.83 on the balanced test. That gap was the leak. Without the date, Bot looks like HOIC, and FTP brute force looks like SlowHTTP. Still, the final model beats round one on natural traffic, 0.81 against 0.74.

## Slide 22 · All three models agree; XGBoost leads on attack typing

*Speaker: Taha*

With the leak-safe features, all three models land in the same place, which tells us the result comes from the data and not from one model’s quirk. For binary detection all three are above 0.998. For attack typing XGBoost is best at 0.81 on natural traffic. The random forest is weakest on attack typing: it resolves the look-alike pairs the other way round, so it finds only half of HOIC and a third of FTP brute force, and its Bot precision on natural traffic is just 0.21.

## Slide 23 · On 2.2M real-mix flows: 895 false alarms, 260 missed attacks

*Speaker: Taha*

Here is the binary result as a confusion matrix on the natural test. Out of almost two million benign flows, 895 were flagged as attacks. Out of 254 thousand attacks, 260 were missed. That is a false-alarm rate of 0.05 percent and an attack recall of 99.9 percent, with a precision-recall area of 0.9998.

## Slide 24 · Six classes are near-perfect; four collide with a look-alike

*Speaker: Taha*

Here is where the model goes wrong. Six classes are close to perfect. Four are not, and each failure has one cause: a look-alike class. Half of Bot flows are called HOIC; half of SlowHTTP flows are called FTP. Slowloris is the extreme case: the model finds almost every real Slowloris flow, but in natural traffic there are only 393 of them, and it also flags 34,720 benign flows as Slowloris. A 1.8 percent error on two million benign flows swamps a tiny class.

## Slide 25 · XGBoost on test_natural: rows = actual, columns = predicted

*Speaker: Taha*

This is the full multi-class confusion matrix on natural traffic. The diagonal is mostly clean. The orange cells are the four problems we described: Bot split almost in half with HOIC, SlowHTTP split with FTP, a smaller FTP-to-SlowHTTP leak, and 34,720 benign flows called Slowloris. Note the asymmetry: HOIC is never called Bot, so the model resolves the shared vectors in favour of the larger class.

## Slide 26 · Every flow the model never saw: 41,630,335

*Speaker: Taha*

To be sure the sampled tests were not lucky, we ran the final XGBoost on every one of the 41.6 million flows it never saw. Spark scored them in about three minutes per task, and we checked that the row count matched exactly. Binary detection held at 0.9985: about 17 thousand false alarms in 38 million benign flows, and about 3,500 attacks missed out of 3.7 million. Multi-class held at 0.807, the same as the smaller natural test. So the results scale.

## Slide 27 · The errors live in flows that look exactly like another class

*Speaker: Taha*

So why does multi-class stop at 0.81? Without the timestamp columns, the ambiguity comes back. Almost every SlowHTTP and FTP brute-force flow has exactly the same feature values as some other row, and half of Bot, HOIC and SSH do too. These look-alikes cannot be separated by any model. To prove the model itself is sound, we scored only the 28.4 million held-out flows whose feature vector never appeared in training: binary rises to 0.9995 and multi-class to 0.948. The ceiling is in the features, not in the model.

## Slide 28 · Window and header sizes lead; no timing column dominates

*Speaker: Taha*

After the fix, the features the model relies on make networking sense. For attack detection, the server’s initial TCP window size is the strongest signal, followed by header sizes and handshake duration. For attack typing, importance is spread across header sizes, packet-length variation and rates. And the decision tree now splits on window sizes and flag shares, not on dates.

## Slide 29 · Against the dataset paper: close on most classes, honest about the rest

*Speaker: Taha*

For context, here are the per-class F1 scores from the dataset paper next to ours on the balanced test. We match or beat them on five classes. On Bot, SlowHTTP, Slowloris, HOIC and FTP we are lower. These are exactly the classes that collide once the date is removed. The setups differ, so this is not a direct contest. But our finding suggests that any result on this dataset using the timestamp-holding columns deserves the same check.

## Slide 30 · What this work does not show yet

*Speaker: Taha*

Some honest limits. All data comes from one lab network in 2018, so we have not shown it works elsewhere. Two look-alike pairs remain and need information outside the flow statistics. Slowloris needs a better threshold or a second check. We worked in batch; streaming is the natural next step. The day test is not at chance level, which we believe reflects real daily traffic change, but we did not prove it. And the comparison with the paper is not like for like.

## Slide 31 · Three things we take away

*Speaker: Taha*

To close, three takeaways. First, Spark lets us work on the full 48 million flows on a single Colab machine. Second, detecting attacks against benign traffic works very well on this data, and it does not depend on the date. Third, and most important for us: a near-perfect score should trigger an investigation. Because we could read the decision tree’s rules, we found a leak that was worth 12 points of multi-class F1. Thank you.

## Slide 32 · Questions

*Speaker: Taha*

Thank you. We are happy to take questions. The code, notebooks and all result tables are in our GitHub repository.
