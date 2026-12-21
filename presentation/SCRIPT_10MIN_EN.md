# 10-minute version (5 minutes each)

This matches the 12-slide deck “ML-NIDS: 10-minute talk”. Iman speaks slides 1–6 (0:00–5:00), Taha slides 7–12 (5:00–10:00). Each script is about 400–450 words, which leaves room for pauses.

### Slide 1 · Title

*Iman, 0:00 to 0:15.* Good morning. We built an intrusion detection system on 48 million network flows with Spark and XGBoost. I’ll cover the data and how we found a leak; Taha will cover the fix and the honest results.

### Slide 2 · Attack detection is near-perfect; attack typing is honest at 0.81

*Iman, 0:15 to 1:00.* Here is the whole talk in one slide. Our final model tells attacks from normal traffic with macro-F1 0.9985 on 41.6 million flows it never saw, with only 0.04 percent false alarms. Naming the exact attack type reaches 0.807. And our main finding: an earlier version scored about 12 points higher on attack typing, but that extra score came from a leak, the model was reading the capture date. We found it and removed it.

### Slide 3 · 44.3M clean flows, 10 classes, 88.5% of them benign

*Iman, 1:00 to 1:50.* Our data is BCCC-CSE-CIC-IDS2018, the corrected version of CIC-IDS2018 from York University. After cleaning, 44.3 million flows remain in ten classes, and 88.5 percent are benign. So accuracy is useless: saying benign for everything already gives 88.5 percent. We use macro-F1, where every class counts equally, and the false-alarm rate. We solve two tasks: attack or not, and which attack. Keep one fact in mind: each attack was recorded on a single day.

### Slide 4 · One Spark pipeline, two test views, three tree models

*Iman, 1:50 to 2:40.* Everything heavy runs in PySpark on Colab with an L4 GPU. We hold out five percent first, with the real class mix, so we can measure real false alarms. From the rest we cap the biggest classes and split into train, validation and a balanced test. We train three tree models: a decision tree we can read, a random forest, and XGBoost on the GPU, which is our main model.

### Slide 5 · 42 features hit a ceiling; 8 more made the scores almost perfect

*Iman, 2:40 to 3:40.* Round one used 42 features chosen from networking knowledge. It hit a wall: 16.5 percent of training rows were identical to a row of another class, and for Bot, HOIC and SSH that was half their rows. No model can separate identical rows. In round two we added eight columns the forest ranked highly. Suddenly everything was separable: 0.9995 binary and 0.99 multi-class. A jump like that should make you suspicious. So we checked what the model had learned.

### Slide 6 · The tree split on 1518812571

*Iman, 3:40 to 5:00.* The decision tree gave it away, because we can read its rules. One rule said: if the maximum gap between forward packets is below 1.5 billion seconds. That’s 48 years, which makes no sense for a gap. But read as a Unix timestamp, it is Friday 16 February 2018, at 20:22. Every big threshold in the tree was a date inside the capture window. The model was sorting flows by day, and since each attack happened on one day, the date gave away the label. Taha will explain why, and how we fixed it.

### Slide 7 · No gap to measure, so 18 timing columns stored the clock

*Taha, 5:00 to 6:00.* Why does a timing column hold a date? The flow tool measures gaps between packets. When a flow is too short to have a gap, it writes the capture timestamp instead. Eighteen columns do this, and it hits every FTP and SlowHTTP flow and half of Bot, HOIC and SSH. Our first fix replaced the dates with a missing-value marker, but the tree just split on the marker. So we removed the four leaking columns from our set, giving the leak-safe set of 46 features.

### Slide 8 · Can the features still guess the day a benign flow was captured?

*Taha, 6:00 to 6:40.* To check the fix, we asked: can a model guess which day a benign flow was recorded? Chance is 10 percent. The leaky set gets 35 percent, mostly from one timestamp column. The leak-safe set drops to 20 percent, with no single column dominating; the rest is normal day-to-day change in traffic.

### Slide 9 · Binary survives the fix; multi-class loses 12 points on real traffic

*Taha, 6:40 to 7:40.* Here is the honest comparison. Binary detection barely changes: 0.9987 on natural traffic with 0.05 percent false alarms, so telling attacks from normal traffic never needed the date. Multi-class falls from 0.93 to 0.81 on natural traffic: that gap was the leak. All three models agree on this pattern, and XGBoost is the best at naming the attack.

### Slide 10 · The errors live in flows that look exactly like another class

*Taha, 7:40 to 8:40.* Six classes are near perfect. Four fail, each because of a look-alike: half of Bot is called HOIC, half of SlowHTTP is called FTP, and many benign flows are called Slowloris. Without the date, these flows are literally identical to another class, so no model can split them. When we score only the 28 million flows with a feature vector never seen in training, multi-class rises to 0.948. The limit is the features, not the model.

### Slide 11 · Every flow the model never saw: 41,630,335

*Taha, 8:40 to 9:20.* To make sure the sampled tests were not lucky, we scored every one of the 41.6 million held-out flows. Binary held at 0.9985: about 17 thousand false alarms in 38 million benign flows. Multi-class held at 0.807. Spark did each task in about three minutes, so the results hold at full scale.

### Slide 12 · Three things we take away

*Taha, 9:20 to 10:00.* Three takeaways. Spark let us work on all 48 million flows on one machine. Detecting attacks works very well here, without the date. And most important: a near-perfect score should start an investigation. Because we could read the tree’s rules, we found a leak worth 12 points. Thank you; we’re happy to take questions.
