# ML-NIDS: توضیح پروژه، کد ساده‌شده و نقشه راه

> **پروژه تمام شده است** و در ۲۲ دسامبر ۲۰۲۶ تحویل داده شد. مدل نهایی، XGBoost روی ۴۶ ویژگی بدون نشت است (بخش v2). متن زیر در طول کار نوشته شده و سابقه تصمیم‌ها را نگه می‌دارد؛ برای عددهای نهایی `docs/RESULTS_FACT_SHEET.md` را ببینید.
>
> وضعیت در زمان نوشتن: **۱۶ دسامبر ۲۰۲۶** (بعد از فاز ۷). برنامه بخش ۳ در ۱۸ دسامبر برای ارائه ۲۲ دسامبر به‌روز شد. Round 3 (۵۰ ویژگی، domain50) در ۱۹ دسامبر اضافه شد و تا ۲۰ دسامبر مجموعه ویژگی اصلی بود. منابع: پروپوزال، نوت‌بوک‌های `notebooks/`، فایل‌های `reports/` و `figures/`، `PROJECT_PLAN.md` و گفتگوهای همین پروژه.
> هر جا معلوم نیست کاری انجام شده یا چرا، نوشته شده: [نامشخص – باید بررسی شود].

---

## بخش ۱: توضیح پروژه

### پروژه چیست و چه مسئله‌ای را حل می‌کند

هدف پروژه ساختن یک سیستم تشخیص نفوذ شبکه (NIDS) با یادگیری ماشین روی کلان‌داده است. ورودی، جریان‌های شبکه (network flows) دیتاست BCCC-CSE-CIC-IDS2018 است: 48,182,782 flow با ۳۲۳ ستون و ۱۴ برچسب. هر flow خلاصه آماری یک ارتباط است: طول بسته‌ها، نرخ ارسال، فاصله زمانی بسته‌ها، flagهای TCP و غیره. مدل باید ترافیک عادی (Benign) را با Recall بالا و نرخ هشدار کاذب (FPR) پایین از حمله جدا کند. دو کار انجام می‌شود:

- **binary**: عادی در برابر حمله؛
- **multi-class**: تشخیص نوع حمله در ۱۰ کلاس.

داده بزرگ است و کلاس‌ها به‌شدت نامتوازن‌اند (حدود ۸۹٪ Benign). برای همین پردازش با PySpark (Spark 4.0) روی Google Colab انجام می‌شود. سه مدل درختی Decision Tree، Random Forest و XGBoost با هم مقایسه می‌شوند.

### فازهایی که تا امروز انجام شده

**فاز ۰: آماده‌سازی محیط (`00_setup.ipynb`)**
- **کار:** نصب PySpark و XGBoost در Colab، اتصال Google Drive، اولین خواندن داده و شمارش label‌ها.
- **دلیل:** قبل از هر کاری باید مطمئن شویم Spark روی Colab بالا می‌آید و داده کامل خوانده می‌شود.
- **نتیجه:** 48,182,782 ردیف و ۳۲۳ ستون؛ `reports/label_counts.csv`. اول Spark 3.5 نصب شد که با Java 21 در Colab ناسازگار بود، پس به `pyspark==4.0.*` رفتیم.

**فاز ۱: دریافت و بررسی داده**
- **کار:** داده اول از Drive کپی می‌شد. یک بار فایل `chunk_05` ناقص کپی شد و ۶.۷ میلیون ردیف بدون هیچ خطایی گم شد. از آن به بعد داده در هر session مستقیم از Hugging Face دانلود می‌شود. تعداد ردیف هر ۱۲ فایل با footer فایل parquet چک می‌شود و جمع باید 48,182,782 باشد.
- **دلیل:** اگر داده ناقص باشد همه نتایج بعدی غلط است و هیچ خطایی هم دیده نمی‌شود. چک footer حدود یک ثانیه طول می‌کشد.
- **نتیجه:** سلول دانلود و `assert` روی تعداد کل در همه نوت‌بوک‌هایی که داده خام لازم دارند.

**فاز ۲: EDA (`01_eda.ipynb`)**
- **کار:** نمودار توزیع کلاس‌ها، گزارش کیفیت داده (متن غیرعددی، NaN، inf، null)، درصد handshake ناقص در هر کلاس، میانه ویژگی‌های کلیدی، و box plot روی ۲۰۰۰ flow از هر کلاس.
- **دلیل:** قبل از پاک‌سازی باید بدانیم داده چه مشکلی دارد و کلاس‌ها چقدر با هم فرق دارند.
- **نتیجه:**
  - عدم توازن شدید: Benign حدود ۱۰۰۰ برابر کوچک‌ترین کلاس‌هاست، و ۴ کلاس کمتر از ۱۰۰۰ flow دارند؛
  - ۱۸ ستون عددی به‌صورت متن ذخیره شده‌اند؛
  - در بعضی flowها به‌جای عدد، متن «not a complete handshake» آمده (الگوی handshake ناقص)؛
  - فایل‌ها: `reports/quality_report.csv`، `handshake_by_label.csv`، `key_feature_medians.csv` و ۸ نمودار.

**فاز ۳: پاک‌سازی (`02_clean.ipynb`)**
- **کار:**
  1. همه توابع اول روی نمونه ۱٪ (حدود ۴۸۰ هزار ردیف) تست شدند، بعد روی ۴۸ میلیون ردیف اجرا شدند.
  2. حذف ستون‌های شناسه: `flow_id`، `timestamp`، `src_ip`، `dst_ip`، `src_port`، `dst_port`.
  3. حذف کامل ۴ کلاس کوچک (Brute_Force_Web، Brute_Force_XSS، SQL_Injection، Infiltration؛ جمعاً ۸۷۹ ردیف). ۱۰ کلاس می‌ماند.
  4. ساخت ستون `incomplete_handshake`، بعد تبدیل ۱۸ ستون متنی به عدد با `try_cast`.
  5. جایگزینی همه null/NaN/inf با مقدار نگهبان (sentinel) برابر `-1e9`.
  6. نگه داشتن ستون‌هایی که مقدار گمشده زیاد دارند.
  7. حذف ستون `protocol` (۱۰۰٪ TCP) و حذف ردیف‌های تکراری کامل.
- **دلیل هر کار:**
  - **شناسه‌ها:** برچسب‌های دیتاست از روی IP مهاجم ساخته شده‌اند (Shafi et al. 2025). اگر IP یا زمان در ویژگی‌ها بماند، مدل به‌جای رفتار حمله «آدرس مهاجم» را حفظ می‌کند. این نشت داده (data leakage) است.
  - **کلاس‌های کوچک:** با چند صد نمونه نمی‌شود مدل قابل اعتماد ساخت یا آن را منصفانه ارزیابی کرد. مقاله مرجع هم همین کار را کرده، پس مقایسه با جدول ۶ مقاله معنی دارد.
  - **ترتیب flag و `try_cast`:** `try_cast` متن «not a complete handshake» را null می‌کند و این اطلاعات گم می‌شود. پس flag قبل از آن ساخته می‌شود.
  - **sentinel:** مدل‌های درختی MLlib مقدار گمشده قبول نمی‌کنند. `-1e9` از کوچک‌ترین مقدار واقعی (−33,264,237) کمتر است، پس درخت با یک split «گمشده» را از مقدار واقعی جدا می‌کند. این شرط با `assert` چک می‌شود.
  - **ستون‌های پرگمشده:** مقاله (بخش 5.6) نشان داده ویژگی‌های جدید NTLFlowLyzer (skewness، CoV، delta) جزو مفیدترین ویژگی‌ها هستند. پس ستونی فقط به خاطر مقدار گمشده زیاد حذف نشد و تصمیم نگه داشتن یا حذف به فاز ۴ سپرده شد.
  - **ردیف تکراری:** اطلاعات جدیدی ندارد، و اگر یک نسخه در train و نسخه دیگر در test بیفتد، نتیجه بیش از حد خوب نشان داده می‌شود.
- **نتیجه:**
  - از 48,182,782 به 44,302,493 ردیف و ۳۱۸ ستون؛
  - 3,879,410 ردیف تکراری حذف شد (3,879,172 تای آن Benign)؛
  - هیچ ردیفی با ویژگی‌های یکسان و برچسب متفاوت (روی همه ستون‌ها) پیدا نشد؛
  - پاک‌سازی کامل روی L4 حدود ۲۷ دقیقه طول کشید؛ داده پاک در Drive (`processed/clean`) و `reports/cleaning_summary.csv`.

**فاز ۵: تقسیم داده و عدم توازن (`02_clean.ipynb`، مرحله ۷)**
- **کار:**
  - اول ۵٪ تصادفی از کل داده پاک به‌عنوان `test_natural` با نسبت واقعی (حدود ۸۹٪ Benign) کنار گذاشته شد: 2,213,358 ردیف.
  - از ۹۵٪ باقی‌مانده یک «مجموعه کاری» ساخته شد: Benign حدود ۱.۵ میلیون، HOIC و HULK هر کدام حدود ۳۰۰ هزار، و همه ردیف‌های بقیه کلاس‌ها.
  - این مجموعه ۷۰/۱۵/۱۵ به `train` (2,200,939)، `val` (471,219) و `test_balanced` (471,686) تقسیم شد.
- **دلیل:**
  - `test_natural` نرخ هشدار کاذب واقعی را اندازه می‌گیرد، چون در شبکه واقعی بیشتر ترافیک عادی است.
  - کم کردن Benign داده را در حافظه Colab جا می‌دهد و نمی‌گذارد Benign بر آموزش غالب شود. به‌جای SMOTE از class weight استفاده شد: Spark پیاده‌سازی داخلی SMOTE ندارد و داده واقعی کافی داریم.
  - انتخاب مدل و hyperparameter فقط روی `val` با macro-F1 انجام می‌شود؛ هر دو test تا فاز ۷ دست‌نخورده می‌مانند.
- **نتیجه:** `processed/splits` در Drive و `reports/split_summary.csv`.

**فاز 4a: ویژگی‌های حوزه‌ای (طاها)**
- **کار:** طاها ۴۲ ویژگی را بر اساس رفتار هر حمله انتخاب کرد. قبل از آموزش، نام ۲۵ ستون لیست او به نام واقعی ستون‌های دیتاست اصلاح شد.
- **دلیل:** یک مجموعه ویژگی کوچک و قابل توضیح که هر ستونش دلیل امنیتی دارد.
- **نتیجه:** `reports/features_domain42.csv` و `docs/PHASE_4A_FEATURE_SELECTION.md`. ستون `fwd_init_win_bytes` به‌عنوان «اثر محیط آزمایشگاه» (lab artifact) علامت خورد.

**فاز ۶، Round 1: مدل‌سازی روی ۴۲ ویژگی (`04_models.ipynb`)**
- **کار:** DT، RF و XGBoost (XGBoost روی GPU کارت L4)، برای binary و multi. برای هر مدل ۴ ترکیب hyperparameter، و انتخاب بهترین با macro-F1 روی `val`. class weight برابر total/(k×count)، فقط از `train`. یک بار دیگر RF بدون ستون‌های window.
- **دلیل:** macro-F1 به همه کلاس‌ها وزن برابر می‌دهد؛ accuracy در داده نامتوازن ضعف کلاس‌های کوچک را پنهان می‌کند.
- **نتیجه (روی `val`):**
  - binary: XGB 0.9575، DT 0.9575، RF 0.9574؛ Benign FPR حدود ۸.۷٪.
  - multi: XGB 0.8452، DT 0.8422، RF 0.8393؛ Benign FPR حدود ۹.۵٪؛ کمترین Recall: HOIC با 0.498.
  - بدون window (RF): binary 0.9560، multi 0.8240.
  - هر سه مدل با هر تنظیمی به یک سقف رسیدند.

**بررسی سقف (`04b_ambiguity_check.ipynb`)**
- **کار:** شمردیم چند ردیف `train` دقیقاً همان مقادیر ویژگی را دارند که ردیفی با برچسب دیگر.
- **دلیل:** وقتی همه مدل‌ها با هر تنظیمی به یک عدد می‌رسند، مشکل احتمالاً از داده (ویژگی‌ها) است، نه از مدل.
- **نتیجه:** روی ۴۲ ویژگی، 362,656 ردیف از 2,200,939 ردیف `train` (۱۶.۵٪) با ردیفی از کلاس دیگر یکسان‌اند: HOIC 0.499، SSH 0.499، Bot 0.501، Benign 0.094، Slowloris 0.033، HULK 0.004. روی همه ۳۱۶ ویژگی هیچ ردیف مبهمی نیست.

**فاز 4b: انتخاب ویژگی data-driven (`03_features.ipynb`)**
- **کار:** فقط روی `train`: حذف ستون‌های ثابت، حذف یکی از هر جفت ستون با همبستگی بیش از 0.95، رتبه‌بندی با اهمیت Random Forest (تأیید با ANOVA)، و ۱۰ ویژگی مهم هر حمله.
- **دلیل:** ۴۲ ویژگی سقف داشت. یک مجموعه ساخته شد که از روی داده انتخاب شده و ردیف‌های مبهم را جدا می‌کند.
- **نتیجه:** از ۳۱۶ ستون، ۵۸ ستون ماند (۸ تا هم در domain42، ۳۲ فقط از داده، ۱۸ ستون domain با اهمیت کم). حذف‌شده‌ها: ۳ ثابت، ۱۳۹ همبسته، ۱۱۶ کم‌اهمیت. مهم‌ترین‌ها: `bwd_packets_IAT_mode`، `fwd_packets_IAT_max` و ویژگی‌های header bytes. `fwd_init_win_bytes` رتبه ۷ و `bwd_init_win_bytes` رتبه ۱۱ است. چک ابهام روی ۵۸ ستون: صفر ردیف مبهم. فایل‌ها: `reports/feature_report.csv`، `figures/feature_importance.png`، `figures/feature_attack_heatmap.png`.

**فاز ۶، Round 2: مدل‌سازی روی ۵۸ ویژگی**
- **کار:** همان نوت‌بوک با `FEATURE_SET = "data"`؛ هر سه مدل، هر دو کار؛ و یک بار RF بدون دو ستون window (۵۶ ویژگی).
- **نتیجه (روی `val`):**
  - binary: XGB 0.9997، DT 0.9995، RF 0.9987؛ Benign FPR 0.04٪.
  - multi: XGB 0.9988، DT 0.9862، RF 0.9696؛ Benign FPR 0.05٪.
  - بدون window (RF): binary 0.9918 (FPR 1.6٪)، multi 0.9692 (F1 Slowloris 0.77، HOIC 0.96، Bot 0.975).

**فاز ۷: ارزیابی نهایی (`05_evaluate.ipynb`)**
- **کار:** ۱۶ مدل ذخیره‌شده (۴ مجموعه ویژگی × ۲ کار × مدل‌های موجود) روی `test_balanced` و `test_natural`. Precision/Recall/F1 هر کلاس، macro-F1، Benign FPR، برای binary ROC-AUC و PR-AUC، confusion matrix، و مقایسه با جدول ۶ مقاله.
- **دلیل:** اولین بار است که test خوانده می‌شود، پس این عددها تخمین منصفانه عملکرد هستند.
- **نتیجه:** نمره test در همه مدل‌ها تقریباً همان نمره `val` است. بهترین مدل: XGBoost روی ۵۸ ویژگی data-driven.
  - binary: macro-F1 0.9997 (balanced) و 0.9991 (natural)، Benign FPR 0.04٪، PR-AUC 1.000.
  - multi: 0.9989 (balanced) و 0.9756 (natural).
  - فایل‌ها: `reports/test_results.csv`، `confusion_matrices.csv`، `paper_comparison.csv`، `figures/cm_*.png`.

**فاز ۶، Round 3: مدل‌سازی روی ۵۰ ویژگی (domain50)، ۱۹ دسامبر**
- **کار:** طاها ۸ ستون به ۴۲ ویژگی حوزه‌ای اضافه کرد (`bwd_packets_IAT_mode`، `fwd_mode_header_bytes`، `max_header_bytes`، `bwd_min_header_bytes`، `bwd_packets_IAT_min`، `bwd_mean_header_bytes`، `bwd_init_win_bytes`، `bwd_packets_IAT_max`). اول چک ابهام، بعد DT، RF و XGBoost برای هر دو کار روی L4، و بعد فاز ۷ روی هر دو test. تصمیم تیم: `DROP_WIN = False` از این به بعد همیشه.
- **دلیل:** مجموعه‌ای که هر ستونش دلیل امنیتی دارد (مثل ۴۲ ویژگی) ولی سقف Round 1 را ندارد. ۳۰ ستون از این ۵۰ در ۵۸ ستون data-driven هم هستند.
- **نتیجه:**
  - چک ابهام: صفر ردیف مبهم (با ۴۲ ویژگی ۱۶.۵٪).
  - `val`: binary XGBoost 0.9995 (DT 0.9979، RF 0.9991)؛ multi XGBoost 0.9920 (DT 0.9787، RF 0.9708).
  - test، XGBoost: binary 0.9995 (balanced) و 0.9992 (natural)، FPR 0.03٪، PR-AUC 1.000؛ multi 0.9926 و 0.9315.
  - فایل‌ها: `val_results_domain50_*.csv`، ردیف‌های `domain50` در `test_results.csv`، `figures/cm_domain50_*_xgb_test_natural.png`.

**v2: اجرای دوباره بدون نشت timestamp (`notebooks_v2/`)، ۲۰ دسامبر**
- **کار:** در فاز ۸ آستانه‌هایی حدود 1.5e9 در قوانین DT پیدا شد که تاریخ یونیکس (۱۴ فوریه تا ۲ مارس ۲۰۱۸) هستند. وقتی یک flow فاصله‌ای بین بسته‌ها ندارد، ابزار استخراج به‌جای عدد، زمان ضبط را در ستون‌های `IAT` نوشته است. هر حمله در روز خودش ضبط شده، پس این مقدار برچسب را لو می‌دهد. جایگزینی با `-1e9` هم کافی نبود، چون خودِ sentinel ردیف‌های خراب را نشان می‌داد. پس ستون‌ها حذف شدند.
  - `v2_00_leak_audit`: روی داده خام، ۱۸ ستون `IAT` دقیقاً زمان ضبط همان ردیف را دارند (تطابق 1.0). سهم ردیف خراب در Benign در همه ۱۰ روز 0.29 تا 0.41 است.
  - `v2_01_features_and_gate`: `v2_domain` = domain50 منهای ۴ ستون خراب = ۴۶ ستون (همان domain46). آزمون «پیش‌بینی ردیف خراب» رد شد (دقت 1.0)، ولی هر بار با یک ستون ساختاری مثل `bwd_packets_count` یا `duration`: ردیف خراب یعنی flow بدون بسته برگشتی، نه روز خاص. تصمیم تیم: گزینه B (آموزش، و همزمان آزمون روز).
  - `v2_00b_day_gate`: درخت تصمیم روز ضبط flowهای Benign را حدس می‌زند. شانس 0.102؛ domain50 0.346 (۷۱٪ کار با `fwd_packets_IAT_max`)؛ `v2_domain` 0.204 (بیشترین سهم `handshake_duration` با 0.21). ۱۴ ردیف Benign بدون timestamp حذف شدند (خطای `cannot convert float NaN to integer`).
  - `v2_02_train`، `v2_03_evaluate`، `v2_04_interpretation`: همان کد v1 روی ۴۶ ستون.
- **دلیل:** عددی که از نشت بیاید قابل دفاع نیست؛ باید معلوم شود سهم نشت چقدر بوده است.
- **نتیجه:**
  - نشت تاریخ رفع شد: در قوانین DT دیگر هیچ آستانه تاریخ‌مانند نیست. باقی‌مانده آزمون روز (دو برابر شانس، بدون ستون غالب) به احتمال زیاد تفاوت طبیعی Benign بین روزهاست؛ این یک قضاوت است، نه اثبات.
  - test، XGBoost: binary 0.9993 (balanced) و 0.9987 (natural)، FPR 0.05٪؛ multi 0.8263 و 0.8068 (FPR 1.8٪).
  - binary تقریباً تغییر نکرد؛ multi روی `test_natural` از 0.9315 به 0.8068 رسید. یعنی نشت حدود ۱۲ امتیاز به multi-class داده بود.
  - چک ابهام روی ۴۶ ستون (`ambiguity_v2_domain.csv`): در `train` تقریباً همه ردیف‌های DoS_SlowHTTP (۹۹.۹۸٪) و Brute_Force_FTP (۹۹.۹۹٪) و حدود نیمی از Bot، DDoS_HOIC و Brute_Force_SSH عیناً مثل ردیفی از کلاس دیگرند؛ Benign ۴٪. این سقف multi-class است: هیچ مدلی این ردیف‌ها را جدا نمی‌کند.
  - چک هم‌پوشانی روی ۴۶ ستون (`overlap_v2_domain.csv`): ۳۶٪ ردیف‌های `test_balanced` و ۳۲٪ ردیف‌های `test_natural` بردار ویژگی‌شان در `train` هم هست (روی ۵۰ ستون تقریباً صفر بود). این ردیف‌ها flowهای متفاوت با شکل یکسان‌اند، نه ردیف تکراری؛ برای همین `v2_05_full_test` نمره را جدا روی flowهای «بردار دیده‌نشده» هم می‌دهد.
  - تست روی کل داده (`v2_05_full_test`، `full_test_results.csv`): مدل نهایی روی همه ۴۱,۶۳۰,۳۳۵ flowی که در `train` و `val` نبودند (چک تعداد ردیف قبول شد). binary: macro-F1 0.9985، ۱۶,۹۲۹ هشدار کاذب از ۳۷.۹ میلیون Benign (FPR 0.04٪)، ۳,۵۱۷ حمله ازدست‌رفته از ۳.۶۹ میلیون. multi: 0.8071، تقریباً همان `test_natural` (0.8068). پس نمونه ۲.۲ میلیونی نماینده خوبی بود.
  - فقط flowهایی که بردارشان در `train` نیست (۲۸.۴ میلیون): binary 0.9995؛ multi 0.9478 روی ۸ کلاس موجود (FTP و SlowHTTP هیچ flow دیده‌نشده‌ای ندارند). یعنی همه خطاهای multi در flowهایی است که بردارشان با برچسب دیگری در `train` آمده؛ مثلاً ۶۶۷,۱۶۲ flow عادی Slowloris نامیده شدند. هم‌پوشانی نمره را بالا نبرده است.
  - کلاس‌هایی که فقط با تاریخ جدا می‌شدند قاطی شدند: نیمی از Bot به DDoS_HOIC (F1 از 0.98 به 0.67)؛ DoS_SlowHTTP و Brute_Force_FTP با هم (F1 0.60 و 0.82). ۳۴,۷۲۰ flow عادی DoS_Slowloris نامیده شدند (F1 0.02).
  - فایل‌ها: `reports_v2/` (`v1_vs_v2.csv`، `test_results.csv`، `day_gate.csv`، ...)، `figures/importance_v2_domain_*.png`.

### تغییرات نسبت به برنامه اولیه و دلیل آن‌ها

> **ناهماهنگی با منبع:** خود پروپوزال فقط دیتاست، Hugging Face به‌عنوان منبع داده، و سه مدل را نام برده است. کپی از Drive، ادغام کلاس‌های کوچک و حذف ستون‌های پرگمشده در پروپوزال نیامده‌اند؛ این‌ها از برنامه کاری (`PROJECT_PLAN.md`)، یافته‌های EDA و گفتگوهای اولیه آمده‌اند. تغییرهایی که واقعاً با متن پروپوزال فرق دارند: حذف حملات وب و Infiltration (پروپوزال آن‌ها را جزو پوشش نام برده) و `weight_col` به‌جای `scale_pos_weight`.

| تغییر | دلیل |
|---|---|
| **Drive → Hugging Face:** داده دیگر از Drive کپی نمی‌شود و هر session مستقیم از Hugging Face دانلود و با footer چک می‌شود | یک کپی ناقص `chunk_05` بدون خطا ۶.۷ میلیون ردیف را حذف کرد. Drive هم پر شده بود و فایل‌های نتیجه sync نمی‌شدند |
| **ادغام کلاس‌های کوچک → حذف کامل آن‌ها:** یافته‌های EDA ادغام حملات وب در `Web_Attack` را پیشنهاد کرده بود؛ در پاک‌سازی ۴ کلاس (۸۷۹ ردیف) حذف شدند | مقاله مرجع همین کار را کرده، پس مقایسه با جدول ۶ ممکن می‌ماند. یک کلاس ادغامی از چند حمله با رفتار متفاوت و چند صد نمونه قابل اعتماد نیست. در گزارش باید گفته شود این حمله‌ها پوشش داده نمی‌شوند |
| **حذف ستون‌های پرگمشده → نگه داشتن آن‌ها:** گمشده‌ها با sentinel `-1e9` پر شدند | مقاله نشان داده ویژگی‌های جدید NTLFlowLyzer جزو مفیدترین‌اند؛ انتخاب ستون به فاز ۴ سپرده شد. [نامشخص – باید بررسی شود] که برنامه «حذف» دقیقاً در کدام سند اولیه آمده بود؛ `PROJECT_PLAN.md` الان صریحاً می‌گوید حذف نکنید |
| **یک مجموعه ویژگی → سه دور:** Round 1 با ۴۲ ویژگی حوزه‌ای، Round 2 با ۵۸ ویژگی data-driven، Round 3 با ۵۰ ویژگی (۴۲ + ۸) | دو روش انتخاب ویژگی مستقیم مقایسه می‌شوند. Round 1 سقف داشت و Round 2 نشان داد علت سقف ویژگی‌ها بودند، نه مدل‌ها. Round 3 ۸ ستون جداکننده را به ویژگی‌های حوزه‌ای اضافه کرد تا مدل نهایی هم قابل توضیح باشد و هم سقف نداشته باشد |
| **مدل اصلی: ۵۸ → ۵۰ ویژگی** (تصمیم تیم، ۱۹ دسامبر) | binary همان کیفیت ۵۸ را دارد و هر ستون دلیل امنیتی دارد. هزینه: multi روی `test_natural` 0.9315 به‌جای 0.9756 |
| **آزمایش بدون window فقط برای Rounds 1 و 2** | تصمیم تیم: از Round 3 همیشه `DROP_WIN = False`. نتایج بدون window قبلی برای بخش محدودیت‌ها می‌مانند |
| آزمایش بدون ستون‌های window | این ستون‌ها احتمالاً مقدار ثابت سیستم‌عامل ماشین‌های آزمایشگاه‌اند، نه رفتار حمله |
| XGBoost با `weight_col` به‌جای `scale_pos_weight` | یک روش وزن‌دهی برای هر دو کار؛ در binary همان اثر را دارد |
| بدون SMOTE؛ کم کردن Benign به‌همراه class weight | Spark SMOTE داخلی ندارد؛ داده واقعی کافی است؛ `test_natural` توزیع واقعی را حفظ می‌کند |
| Spark 4.0 به‌جای 3.5 | سازگاری با Java 21 در Colab |
| آزمایش «همه ویژگی‌ها» (Experiment B) اجرا نشد | [نامشخص – باید بررسی شود] تصمیم نهایی. چک ابهام روی ۳۱۶ ستون انجام شده، ولی مدلی روی آن آموزش داده نشده است |

### چرا Round 1 به سقف خورد و Round 2 چطور از آن گذشت

تصور کنید دو flow داریم: یکی حمله HOIC و یکی Bot. اگر فقط با ۴۲ عدد به آن‌ها نگاه کنیم و هر ۴۲ عدد دقیقاً یکی باشد، هیچ مدلی (حتی بهترین مدل دنیا) نمی‌تواند بگوید کدام کدام است. فقط می‌تواند حدس بزند. در `train` این وضعیت برای ۱۶.۵٪ ردیف‌ها برقرار بود: نیمی از HOIC، SSH و Bot، و ۹.۴٪ از Benign. برای همین Recall این کلاس‌ها حدود ۰.۵ و FPR حدود ۹٪ بود، و هیچ تنظیم یا مدل قوی‌تری آن را بهتر نکرد.

> **ناهماهنگی کوچک:** در خلاصه شما سقف «حدود 0.957 macro-F1 و 8.7٪ FPR» برای همه مدل‌هاست. این عدد مال binary است؛ سقف multi-class حدود 0.845 با FPR حدود ۹.۵٪ بود.

ویژگی‌های ۴۲گانه آن جزئیاتی را که این flowها را از هم جدا می‌کند نداشتند. روی همه ۳۱۶ ستون هیچ ردیف مبهمی نبود، پس اطلاعات لازم در داده بود. فاز 4b ستون‌ها را از روی خود داده انتخاب کرد (اندازه header بسته‌ها، فاصله زمانی بسته‌ها، window اولیه TCP و غیره). با این ۵۸ ستون تعداد ردیف‌های مبهم صفر شد و مدل‌ها از 0.957 به 0.9997 (binary) و از 0.845 به 0.9989 (multi) رسیدند.

### نتایج نهایی در عمل یعنی چه

> **به‌روزرسانی ۲۰ دسامبر:** مدل اصلی حالا XGBoost روی ۴۶ ستون بدون نشت (`v2_domain`) است. binary: 0.9993 / 0.9987 (FPR 0.05٪). multi: 0.8263 / 0.8068 (FPR 1.8٪). عددهای domain50 در این بخش به نشت timestamp آلوده‌اند و فقط برای نشان دادن اثر نشت می‌مانند (بخش v2 بالا).

مدل اصلی از ۱۹ تا ۲۰ دسامبر XGBoost روی ۵۰ ویژگی (domain50) بود. اعداد ۵۸ ویژگی برای مقایسه آمده‌اند.

- **هشدار کاذب:** روی `test_natural` (توزیع واقعی)، مدل binary از 1,958,923 flow عادی ۶۶۳ تا را حمله اعلام کرد (FPR 0.03٪؛ مدل ۵۸ ویژگی ۷۹۵ تا). مدل Round 1 حدود ۸.۷٪ هشدار کاذب داشت، یعنی حدود ۲۶۰ برابر بیشتر. با ۸.۷٪ تیم امنیت در هشدار غرق می‌شود و هشدارها را نادیده می‌گیرد (alert fatigue).
- **حمله‌های از دست رفته:** مدل binary از 254,435 حمله ۸۱ تا را ندید (Recall حدود 0.9997؛ مدل ۵۸ ویژگی ۱۵ تا).
- **ضعف multi-class روی ترافیک واقعی:** مدل ۵۰ ویژگی حدود ۴,۲۰۰ flow عادی را حمله می‌نامد: ۲,۲۸۰ تا DoS_HULK، ۱,۴۷۲ تا DoS_Slowloris و ۴۶۰ تا Bot. این از ۲ میلیون Benign خیلی کم است (حدود 0.2٪)، ولی کل Slowloris در `test_natural` فقط ۳۹۳ flow است، پس Precision آن به 0.21 (F1 0.35) می‌رسد، در حالی که Recall آن 0.9975 می‌ماند. همین افت macro-F1 از 0.9926 (balanced) به 0.9315 (natural) است. مدل ۵۸ ویژگی همین اشتباه Slowloris را ۲۳۰ بار داشت (Precision 0.63، macro-F1 0.9756). در binary این خطا دیده نمی‌شود، چون این flowها در هر حال «حمله» حساب می‌شوند.
- **مقایسه با مقاله:** روی `test_balanced`، F1 مدل ۵۰ ویژگی در ۹ کلاس از ۱۰ برابر یا بیشتر از جدول ۶ مقاله است؛ DoS_Slowloris کمتر است (0.931 در برابر 0.97). مقایسه تقریبی است، چون مقاله test set دیگری دارد.
- **احتیاط:** همه داده از یک شبکه آزمایشگاهی است. مدل ۵۰ ویژگی هر دو ستون window و چهار ستون اندازه header را دارد که ممکن است به سیستم‌عامل ماشین‌های آزمایشگاه وابسته باشند. آزمایش بدون window فقط روی ۵۸ ستون انجام شد (binary FPR 1.6٪، multi natural 0.8602)؛ برای ۵۰ ستون تصمیم تیم این بود که آن را اجرا نکنیم. پس عدد 0.9995 برای شبکه دیگر تضمین نمی‌شود.

---

## بخش ۲: کد ساده‌شده با توضیح کامل

کد در ۷ نوت‌بوک است (`00_setup` تا `05_evaluate`؛ نسخه‌های قدیمی با خروجی اجراها در `notebooks/archive/`). بخش‌ها به ترتیب فازها آمده‌اند. هر نوت‌بوک در Colab یک session جدا است و بخش «Phase 0» بالای همه آن‌ها می‌آید. نام‌ها و مسیرهای ذخیره (`FEATS`، `val_results_domain42_binary.csv`، `models/domain42/binary/{dt,rf,xgb}`) عوض نشده‌اند.

```python
# === Phase 0: Setup, shared cell at the top of every notebook (includes the Phase 4a domain list) ===
!pip install -q "pyspark==4.0.*" xgboost huggingface_hub
import os, glob, json, shutil, subprocess, time
import numpy as np, pandas as pd, matplotlib.pyplot as plt
from google.colab import drive
from pyspark.sql import SparkSession, functions as F

drive.mount("/content/drive")
BASE = "/content/drive/MyDrive/Big Data/Project/ML-NIDS"   # project folder on Drive
MISSING = -1e9   # one value for null/NaN/inf; must stay below every real value (checked in Step 4)

def start_spark():
    """Local Spark sized to the runtime: 75% of RAM for the driver, 4 shuffle partitions per core."""
    ram_gb = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") // 2**30
    cores = os.cpu_count()
    spark = (SparkSession.builder.appName("ML-NIDS").master("local[*]")
             .config("spark.driver.memory", f"{int(ram_gb * 0.75)}g")
             .config("spark.sql.shuffle.partitions", str(cores * 4))
             .getOrCreate())
    print(ram_gb, "GB RAM,", cores, "cores")
    return spark, cores

def load_split(spark, name):
    """Copy one split from Drive to the local disk once (local reads are much faster), then read it."""
    local = f"/content/splits/split={name}"
    if not os.path.exists(local):
        shutil.copytree(f"{BASE}/processed/splits/split={name}", local)
    return spark.read.parquet(local)

# Time-gap columns that hold a Unix date instead of seconds (found Dec 20 in the DT rules; see 04b timestamp check)
LO, HI = 1.5e9, 1.53e9   # Unix dates Jul 2017 - Jun 2018; the capture ran Feb 14 - Mar 2, 2018

def time_columns():
    """Columns where train rows hold a date (from reports/timestamp_values.csv, train split only)."""
    t = pd.read_csv(f"{BASE}/reports/timestamp_values.csv")
    return sorted(set(t.loc[(t["split"] == "train") & (t["column"] != "ANY_COLUMN"), "column"]))

def fix_time_columns(df, cols):
    """A date in a time-gap column is an extractor error, not a time gap: treat it as missing (MISSING)."""
    for c in cols:
        df = df.withColumn(c, F.when((F.col(c) >= LO) & (F.col(c) <= HI), F.lit(MISSING)).otherwise(F.col(c)))
    return df

# Taha's 42 domain features (Phase 4a, real column names; also in reports/features_domain42.csv)
DOMAIN42 = ["active_mean", "avg_fwd_bulk_rate", "bwd_ack_flag_percentage_in_total", "bwd_packets_count",
            "bwd_rst_flag_counts", "bwd_syn_flag_counts", "bwd_syn_flag_percentage_in_total", "bytes_rate",
            "down_up_rate", "duration", "fin_flag_percentage_in_total", "fwd_ack_flag_percentage_in_total",
            "fwd_bulk_total_size", "fwd_init_win_bytes", "fwd_packets_IAT_max", "fwd_packets_rate",
            "fwd_payload_bytes_mean", "fwd_payload_bytes_median", "fwd_payload_bytes_std", "fwd_syn_flag_counts",
            "handshake_duration", "idle_max", "idle_mean", "incomplete_handshake",
            "mean_bwd_header_bytes_delta_len", "mean_bwd_packets_delta_time", "mean_fwd_packets_delta_len",
            "mean_fwd_packets_delta_time", "mode_bwd_header_bytes_delta_len", "packet_IAT_std",
            "packets_IAT_cov", "packets_count", "packets_rate", "psh_flag_percentage_in_total",
            "rst_flag_counts", "rst_flag_percentage_in_total", "std_bwd_header_bytes_delta_len",
            "std_fwd_packets_delta_len", "std_fwd_packets_delta_time", "std_fwd_payload_bytes_delta_len",
            "subflow_fwd_packets", "syn_flag_percentage_in_total"]
assert len(DOMAIN42) == 42
# Domain 50 (Dec 18): domain 42 + 8 columns aimed at the Round 1 collisions (Taha's 50-feature report)
DOMAIN50 = DOMAIN42 + ["bwd_packets_IAT_mode", "fwd_mode_header_bytes", "max_header_bytes", "bwd_min_header_bytes",
                       "bwd_packets_IAT_min", "bwd_mean_header_bytes", "bwd_init_win_bytes", "bwd_packets_IAT_max"]
assert len(set(DOMAIN50)) == 50
# Domain 46 (Dec 20): domain 50 without the 4 IAT columns that hold capture timestamps in some source files (leak)
LEAK_IAT = ["fwd_packets_IAT_max", "bwd_packets_IAT_max", "bwd_packets_IAT_min", "bwd_packets_IAT_mode"]
DOMAIN46 = [c for c in DOMAIN50 if c not in LEAK_IAT]
assert len(DOMAIN46) == 46
```

**توضیح:** این بخش بالای هر نوت‌بوک می‌آید. Spark را به اندازه همان runtime تنظیم می‌کند (CPU یا L4)، تا نه حافظه هدر برود و نه خطای کمبود حافظه بگیریم. `load_split` هر split را یک بار از Drive به دیسک محلی Colab کپی می‌کند، چون خواندن مستقیم از Drive کند است. لیست ۴۲ ویژگی فقط یک بار اینجا تعریف شده، تا همه نوت‌بوک‌ها دقیقاً یک لیست را استفاده کنند.

```python
# === Phase 1: Download the raw data from Hugging Face and verify it (notebooks 01_eda and 02_clean) ===
!hf download init5iv3/BCCC-CSE-CIC-IDS2018 --repo-type dataset --local-dir /content/data --include "*.parquet"
import pyarrow.parquet as pq

EXPECTED_ROWS = {"chunk_01": 8431079, "chunk_02": 1245697, "chunk_03": 1230805,
                 "chunk_04": 460, "chunk_05": 8141319, "chunk_06": 3691496,
                 "chunk_07": 414, "chunk_08": 9301040, "chunk_09": 4227353,
                 "chunk_10": 4340698, "chunk_11": 2167183, "chunk_12": 5405238}

files = {os.path.basename(p)[:-8]: p    # "chunk_01.parquet" -> "chunk_01"
         for p in glob.glob("/content/data/**/chunk_*.parquet", recursive=True)}
total = 0
for name, expected in EXPECTED_ROWS.items():
    # the row count is stored in the parquet footer, so this reads ~1 KB per file, not the data
    got = pq.ParquetFile(files[name]).metadata.num_rows if name in files else 0
    total += got
    print(name, got, "OK" if got == expected else f"WRONG (expected {expected})")
assert total == 48182782, "rows missing, do not continue"   # a truncated copy once lost 6.7M rows silently

spark, CORES = start_spark()
raw = spark.read.parquet(*sorted(files.values()))
```

**توضیح:** داده مستقیم از Hugging Face دانلود می‌شود. قبلاً یک کپی ناقص از Drive بدون هیچ خطایی ۶.۷ میلیون ردیف را حذف کرده بود. تعداد ردیف هر فایل در footer فایل parquet ذخیره است، پس چک کامل حدود یک ثانیه طول می‌کشد. اگر تعداد کل درست نباشد، `assert` اجرا را متوقف می‌کند.

```python
# === Phase 2: Exploratory data analysis (notebook 01_eda) ===
import seaborn as sns

# 2a: class counts and distribution
label_counts = raw.groupBy("label").count().orderBy(F.desc("count")).toPandas()
label_counts.to_csv(f"{BASE}/reports/label_counts.csv", index=False)
lc = label_counts.sort_values("count")

fig, ax = plt.subplots(figsize=(9, 6))
ax.barh(lc["label"], lc["count"])
ax.set_xscale("log"); ax.set_xlabel("flows (log scale)")   # log scale: Benign is ~1000x the small classes
ax.set_title("Class distribution, 48.2M flows")
plt.tight_layout(); plt.savefig(f"{BASE}/reports/class_distribution.png", dpi=150); plt.show()

benign = lc.loc[lc.label == "Benign", "count"].sum()
plt.pie([benign, lc["count"].sum() - benign], labels=["Benign", "Attack"], autopct="%.1f%%")
plt.savefig(f"{BASE}/reports/benign_vs_attack.png", dpi=150); plt.show()

# 2b: data quality: text that is not a number, NaN, inf, null; one pass over the data
types = dict(raw.dtypes)
not_checked = {"flow_id", "timestamp", "src_ip", "dst_ip", "protocol", "label"}
str_cols = [c for c, t in types.items() if t == "string" and c not in not_checked]
dbl_cols = [c for c, t in types.items() if t == "double"]
int_cols = [c for c, t in types.items() if t == "bigint"]

checks = []
for c in str_cols:   # numbers stored as text: count values that fail the cast
    checks.append(F.sum((F.col(c).isNotNull() &
                         F.expr(f"try_cast(`{c}` as double)").isNull()).cast("int")).alias(f"{c}|non_numeric"))
for c in dbl_cols:
    checks.append(F.sum(F.isnan(c).cast("int")).alias(f"{c}|nan"))
    checks.append(F.sum(F.col(c).isin(float("inf"), float("-inf")).cast("int")).alias(f"{c}|inf"))
for c in str_cols + dbl_cols + int_cols:
    checks.append(F.sum(F.col(c).isNull().cast("int")).alias(f"{c}|null"))

quality = raw.select(checks).toPandas().T.reset_index()   # one row per (column, problem)
quality.columns = ["key", "count"]
quality[["column", "problem"]] = quality["key"].str.split("|", expand=True)
quality = quality[quality["count"] > 0].drop(columns="key").sort_values("count", ascending=False)
quality.to_csv(f"{BASE}/reports/quality_report.csv", index=False)

# 2c: share of incomplete TCP handshakes per class (stored as text in handshake_duration)
handshake = (raw.groupBy("label")
                .agg(F.count("*").alias("total"),
                     F.sum((F.col("handshake_duration") == "not a complete handshake").cast("int")).alias("incomplete"))
                .withColumn("pct", F.round(100 * F.col("incomplete") / F.col("total"), 2))
                .orderBy(F.desc("pct")))
handshake.toPandas().to_csv(f"{BASE}/reports/handshake_by_label.csv", index=False)

# 2d: medians of key features per class, and box plots on ~2000 flows per class
KEY = ["duration", "packets_count", "total_payload_bytes", "packets_rate", "syn_flag_counts", "fwd_init_win_bytes"]
medians = raw.groupBy("label").agg(*[F.percentile_approx(c, 0.5).alias(f"{c}_median") for c in KEY])
medians.toPandas().to_csv(f"{BASE}/reports/key_feature_medians.csv", index=False)

fractions = {k: min(1.0, 2000 / v) for k, v in zip(lc.label, lc["count"])}   # same sample size for every class
eda_sample = raw.select("label", *KEY).sampleBy("label", fractions, seed=42).toPandas()
for c in KEY:
    plt.figure(figsize=(10, 4))
    sns.boxplot(data=eda_sample, x="label", y=c, showfliers=False)
    plt.yscale("symlog"); plt.xticks(rotation=60); plt.title(c)   # symlog: handles zeros and huge ranges
    plt.tight_layout(); plt.savefig(f"{BASE}/reports/box_{c}.png", dpi=120); plt.show()
eda_sample.to_csv(f"{BASE}/reports/eda_sample.csv", index=False)
```

**توضیح:** EDA سه سؤال را جواب می‌دهد:
- کلاس‌ها چقدر نامتوازن‌اند؟ نمودار لگاریتمی و نمودار دایره‌ای.
- داده چه خرابی‌هایی دارد؟ گزارش کیفیت، که فقط با یک بار خواندن داده ساخته می‌شود.
- کلاس‌ها در کدام ویژگی با هم فرق دارند؟ میانه‌ها، box plotها و درصد handshake ناقص.

همه نتایج در Drive ذخیره می‌شود، تا در فاز ۳ تصمیم‌ها (مثلاً sentinel و حذف `protocol`) بر اساس عدد گرفته شوند.

```python
# === Phase 3: Cleaning, part 1: functions tested on a 1% sample (notebook 02_clean, Steps 1-5) ===
ID_COLS = ["flow_id", "timestamp", "src_ip", "dst_ip", "src_port", "dst_port"]   # labels were built from attacker IPs
SMALL_CLASSES = ["Brute_Force_Web", "Brute_Force_XSS", "SQL_Injection", "Infiltration"]  # Shafi et al. 2025, Sect. 3.1
HANDSHAKE_TEXT = "not a complete handshake"

def drop_ids_and_small_classes(d):
    return (d.drop(*ID_COLS)
             .filter(~F.col("label").isin(SMALL_CLASSES))
             .withColumn("is_attack", (F.col("label") != "Benign").cast("int")))   # 0 = Benign, 1 = attack

def text_to_numbers(d):
    # build the flag BEFORE try_cast: try_cast turns the handshake text into null and the information is lost
    d = d.withColumn("incomplete_handshake", (F.col("handshake_duration") == HANDSHAKE_TEXT).cast("int"))
    text_cols = [c for c, t in d.dtypes if t == "string" and c not in ("protocol", "label")]   # 18 columns
    return d.select(*[F.expr(f"try_cast(`{c}` as double)").alias(c) if c in text_cols else F.col(c)
                      for c in d.columns])

def lowest_real_value(d):
    """Smallest real value in any numeric column, ignoring NaN/inf; MISSING must be below it."""
    num = [c for c, t in d.dtypes if t in ("double", "bigint", "int") and c != "is_attack"]
    mins = d.select([F.min(F.when(~F.isnan(c) & ~F.col(c).isin(float("inf"), float("-inf")), F.col(c))).alias(c)
                     for c in num]).first()
    return min(v for v in mins if v is not None)

def fill_missing(d):
    """Replace null/NaN/inf with MISSING; trees can then split 'missing' from real values in one step."""
    out = []
    for c, t in d.dtypes:
        if t == "double":
            bad = F.col(c).isNull() | F.isnan(c) | F.col(c).isin(float("inf"), float("-inf"))
            out.append(F.when(bad, F.lit(MISSING)).otherwise(F.col(c)).alias(c))
        elif t in ("bigint", "int"):   # integer columns cannot hold NaN/inf, only null
            out.append(F.coalesce(F.col(c), F.lit(int(MISSING))).alias(c))
        else:
            out.append(F.col(c))
    return d.select(*out)

RUN_DEV_CHECKS = True   # the checks below were run once on the 1% sample; results are in PROJECT_PLAN.md
if RUN_DEV_CHECKS:
    dev = raw.sample(fraction=0.01, seed=42).cache()                 # ~480k rows: fast to test on
    dev_clean = fill_missing(text_to_numbers(drop_ids_and_small_classes(dev))).cache()
    assert MISSING < lowest_real_value(text_to_numbers(drop_ids_and_small_classes(dev)))
    num = [c for c, t in dev_clean.dtypes if t in ("double", "bigint", "int") and c != "is_attack"]
    left = dev_clean.select([F.sum((F.col(c).isNull() | F.isnan(c)).cast("int")).alias(c) for c in num]).first()
    print("bad values left:", sum(left))                              # must be 0
    dev_clean.groupBy("protocol").count().show()                      # 100% TCP -> protocol is dropped
    feats = [c for c in dev_clean.columns if c not in ("label", "is_attack")]
    dedup = dev_clean.dropDuplicates()
    print("exact duplicates:", dev_clean.count() - dedup.count())
    conflicts = dedup.groupBy(*feats).agg(F.countDistinct("label").alias("n")).filter("n > 1").count()
    print("feature rows with more than one label:", conflicts)        # label noise, reported
```

**توضیح:** هر مرحله پاک‌سازی یک تابع است:
- `drop_ids_and_small_classes`: حذف شناسه‌ها و ۴ کلاس کوچک؛
- `text_to_numbers`: ساخت flag و تبدیل متن به عدد؛
- `fill_missing`: جایگزینی مقادیر بد با sentinel.

توابع اول روی نمونه ۱٪ تست می‌شوند، چون اجرای هر اشتباه روی ۴۸ میلیون ردیف ده‌ها دقیقه وقت می‌گیرد. بلوک `RUN_DEV_CHECKS` همان چک‌های نوت‌بوک اصلی است: هیچ مقدار بدی نماند، `protocol` فقط TCP است، و تعداد ردیف‌های تکراری و متناقض.

```python
# === Phase 3: Cleaning, part 2: all 48M rows, checkpoint to Drive (notebook 02_clean, Step 6; L4 runtime) ===
spark.conf.set("spark.sql.shuffle.partitions", "400")   # dropDuplicates on 48M rows is one big shuffle

labeled = text_to_numbers(drop_ids_and_small_classes(raw))
lowest = lowest_real_value(labeled)
print("lowest real value (full data):", lowest)          # -33,264,237
assert MISSING < lowest, "sentinel collides with real data"

t0 = time.time()
counts_before = labeled.groupBy("label").count().withColumnRenamed("count", "before")
clean = fill_missing(labeled).drop("protocol").dropDuplicates()   # protocol is 100% TCP: no information
clean.write.mode("overwrite").parquet("/content/clean")          # local disk first: much faster than Drive
print(f"cleaning took {(time.time() - t0) / 60:.1f} min")

clean = spark.read.parquet("/content/clean")
counts_after = clean.groupBy("label").count().withColumnRenamed("count", "after")
summary = (counts_before.join(counts_after, "label")
                        .withColumn("removed", F.col("before") - F.col("after"))
                        .orderBy(F.desc("before")))
summary.toPandas().to_csv(f"{BASE}/reports/cleaning_summary.csv", index=False)
assert len(clean.columns) == 318 and [c for c, t in clean.dtypes if t == "string"] == ["label"]

# checkpoint: later sessions copy this back instead of re-cleaning.
# Delete the old copy first: Spark part-file names change on every run, so copying into an
# existing folder would keep the old files next to the new ones and double every row.
shutil.rmtree(f"{BASE}/processed/clean", ignore_errors=True)
shutil.copytree("/content/clean", f"{BASE}/processed/clean")
```

**توضیح:** همان توابع بخش ۳ روی کل داده اجرا می‌شوند. sentinel یک بار دیگر روی داده کامل چک می‌شود، چون نمونه ۱٪ ممکن است کوچک‌ترین مقدار واقعی را نداشته باشد. خروجی اول روی دیسک محلی نوشته می‌شود (سریع) و بعد به Drive کپی می‌شود، تا session بعدی مجبور نباشد ۲۰ تا ۴۰ دقیقه دوباره پاک‌سازی کند. `assert` آخر چک می‌کند که ۳۱۸ ستون مانده و تنها ستون متنی `label` است.

```python
# === Phase 5: Splits: test_natural, balanced working set, train/val/test_balanced (notebook 02_clean, Step 7) ===
class_counts = {r["label"]: r["after"] for r in counts_after.collect()}
TARGET = {"Benign": 1_500_000, "DDoS_HOIC": 300_000, "DoS_HULK": 300_000}   # all other classes: keep every row
# fraction per class, computed on the 95% that remains after the natural test set
fractions = {k: min(1.0, TARGET.get(k, float("inf")) / (0.95 * n)) for k, n in class_counts.items()}

with_rand = clean.withColumn("r1", F.rand(seed=42))
test_natural = with_rand.filter("r1 < 0.05").withColumn("split", F.lit("test_natural"))   # real 89/11 mix
working = (with_rand.filter("r1 >= 0.05")
                    .sampleBy("label", fractions, seed=42)                  # undersample big classes
                    .withColumn("r2", F.rand(seed=7))
                    .withColumn("split", F.when(F.col("r2") < 0.70, "train")
                                          .when(F.col("r2") < 0.85, "val")
                                          .otherwise("test_balanced"))
                    .drop("r2"))

test_natural.unionByName(working).drop("r1").write.mode("overwrite").partitionBy("split").parquet("/content/splits")
shutil.rmtree(f"{BASE}/processed/splits", ignore_errors=True)   # same reason as the clean checkpoint
shutil.copytree("/content/splits", f"{BASE}/processed/splits")

splits = spark.read.parquet("/content/splits")
(splits.groupBy("label").pivot("split", ["train", "val", "test_balanced", "test_natural"]).count()
       .orderBy("label").toPandas().to_csv(f"{BASE}/reports/split_summary.csv", index=False))
```

**توضیح:** اول ۵٪ از داده با توزیع واقعی برای `test_natural` جدا می‌شود. این مجموعه فقط در فاز ۷ استفاده می‌شود و نرخ هشدار کاذب واقعی را نشان می‌دهد. از بقیه، کلاس‌های بزرگ کم می‌شوند و بعد ۷۰/۱۵/۱۵ تقسیم می‌شوند. چون ردیف‌های تکراری قبلاً حذف شده‌اند، هیچ ردیفی هم در train و هم در test نیست. `seed` ثابت است، پس هر بار همان تقسیم ساخته می‌شود.

```python
# === Phase 6: Modeling DT -> RF -> XGBoost, Round 3 settings shown (notebook 04_models) ===
TASK = "binary"           # "binary" (Benign vs attack) or "multi" (10 classes)
FEATURE_SET = "domain46"  # "domain42" (Round 1), "domain50" (Round 2), "domain46" (domain50 without the leaking IAT columns); "data" = old 58
DROP_WIN = False          # True = without fwd_/bwd_init_win_bytes (possible lab artifacts); team decision Dec 19: always False from Round 3
MODELS = ["dt", "rf", "xgb"]   # CPU runtime: ["dt", "rf"]; L4 GPU: all three
SQRT_WEIGHTS = False      # True = square root of the class weights (softer)
FIX_TIME = False          # True = dates in time-gap columns become MISSING (tried Dec 20; the MISSING value still flags the broken rows)

spark, CORES = start_spark()
GPU = shutil.which("nvidia-smi") is not None and subprocess.run(["nvidia-smi"], capture_output=True).returncode == 0
train, val = load_split(spark, "train"), load_split(spark, "val")   # test sets are not touched here
if FIX_TIME:
    TIME_COLS = time_columns()
    train, val = fix_time_columns(train, TIME_COLS), fix_time_columns(val, TIME_COLS)
    print("time columns fixed:", TIME_COLS)

# 7a: feature list and output paths
if FEATURE_SET == "domain42":
    FEATS = list(DOMAIN42)
elif FEATURE_SET == "domain50":
    FEATS = list(DOMAIN50)
elif FEATURE_SET == "domain46":
    FEATS = list(DOMAIN46)
else:
    feature_report = pd.read_csv(f"{BASE}/reports/feature_report.csv")
    FEATS = feature_report.loc[feature_report["status"] == "kept", "column"].tolist()
if DROP_WIN:   # both TCP initial-window columns are lab-specific values (Phase 4a/4b)
    FEATS = [c for c in FEATS if c not in ("fwd_init_win_bytes", "bwd_init_win_bytes")]
assert not [c for c in FEATS if c not in train.columns]
RUN = f"{FEATURE_SET}{'_nowin' if DROP_WIN else ''}{'_sqrtw' if SQRT_WEIGHTS else ''}{'_timefix' if FIX_TIME else ''}"   # each setting combination gets its own files
OUT = f"{BASE}/models/{RUN}/{TASK}"

# 7b: target y and class weights (from train only)
from pyspark.ml.feature import StringIndexer, VectorAssembler
if TASK == "binary":
    tr = train.withColumn("y", F.col("is_attack").cast("double"))
    va = val.withColumn("y", F.col("is_attack").cast("double"))
    LABELS = ["Benign", "Attack"]
else:
    indexer = StringIndexer(inputCol="label", outputCol="y").fit(train)   # ordered by frequency: Benign = 0
    tr, va = indexer.transform(train), indexer.transform(val)
    LABELS = list(indexer.labels)
    indexer.write().overwrite().save(f"{OUT}/label_indexer")              # needed to decode predictions later
assert LABELS[0] == "Benign"   # benign_fpr below assumes class 0 is Benign

class_counts = {r["y"]: r["count"] for r in tr.groupBy("y").count().collect()}
total, k = sum(class_counts.values()), len(class_counts)
weights = {y: total / (k * n) for y, n in class_counts.items()}   # every class gets the same total weight
if SQRT_WEIGHTS:
    weights = {y: w ** 0.5 for y, w in weights.items()}
weight_map = F.create_map([F.lit(x) for kv in weights.items() for x in kv])
tr = tr.withColumn("w", weight_map[F.col("y")])

assembler = VectorAssembler(inputCols=FEATS, outputCol="features")   # MLlib models need one vector column
tr = assembler.transform(tr).select("features", "y", "w").cache()
va = assembler.transform(va).select("features", "y").cache()

# 7c: evaluation on val: macro-F1 (MLlib's "f1" is weighted, so it is not used), lowest recall, Benign FPR
from pyspark.ml.evaluation import MulticlassClassificationEvaluator as MCE

def evaluate(pred):
    pred = pred.select("y", "prediction").cache()
    ev = MCE(labelCol="y", predictionCol="prediction")
    f1 = [ev.evaluate(pred, {ev.metricName: "fMeasureByLabel", ev.metricLabel: float(i)}) for i in range(len(LABELS))]
    rec = [ev.evaluate(pred, {ev.metricName: "recallByLabel", ev.metricLabel: float(i)}) for i in range(len(LABELS))]
    m = {"macro_f1": float(np.mean(f1)), "min_recall": float(min(rec)),
         "min_recall_class": LABELS[int(np.argmin(rec))],
         "benign_fpr": 1 - rec[0],   # share of Benign flows predicted as an attack (false alarms)
         "accuracy": ev.evaluate(pred, {ev.metricName: "accuracy"})}
    m.update({f"f1_{l}": v for l, v in zip(LABELS, f1)})
    m.update({f"recall_{l}": v for l, v in zip(LABELS, rec)})
    pred.unpersist()
    return m

RESULTS = []
def fit_and_score(name, params, estimator):
    t0 = time.time()
    model = estimator.fit(tr)
    minutes = (time.time() - t0) / 60
    m = evaluate(model.transform(va))
    RESULTS.append({"round": RUN, "task": TASK, "model": name, "params": json.dumps(params),
                    "n_features": len(FEATS), "train_minutes": round(minutes, 2), **m})
    print(f"{name} {params}: macro-F1 {m['macro_f1']:.4f}, min recall {m['min_recall']:.4f} "
          f"({m['min_recall_class']}), Benign FPR {m['benign_fpr']:.4f}, {minutes:.1f} min")
    return model, m["macro_f1"]

def best_of(name, grid, make_estimator):
    """Train every combination, keep the one with the best macro-F1 on val, save it to Drive."""
    best_model, best_score, best_params = None, None, None
    for params in grid:
        model, score = fit_and_score(name, params, make_estimator(params))
        if best_score is None or score > best_score:
            best_model, best_score, best_params = model, score, params
    best_model.write().overwrite().save(f"{OUT}/{name}")
    print("BEST", name, best_params, round(best_score, 4))
    return best_model

# 7d: the three models (4 combinations each)
from pyspark.ml.classification import DecisionTreeClassifier, RandomForestClassifier
from xgboost.spark import SparkXGBClassifier

if "dt" in MODELS:   # baseline; its rules are saved for Phase 8
    grid = [{"maxDepth": d, "minInstancesPerNode": m} for d in (10, 20) for m in (1, 50)]
    dt = best_of("dt", grid, lambda p: DecisionTreeClassifier(labelCol="y", weightCol="w", maxBins=64, seed=42, **p))
    open(f"{BASE}/reports/dt_rules_{RUN}_{TASK}.txt", "w").write(
        "features: " + json.dumps(FEATS) + "\nlabels: " + json.dumps(LABELS) + "\n\n" + dt.toDebugString)

if "rf" in MODELS:   # feature importances are saved for Phase 8
    grid = [{"numTrees": n, "maxDepth": d} for n in (50, 100) for d in (15, 20)]
    rf = best_of("rf", grid, lambda p: RandomForestClassifier(labelCol="y", weightCol="w", maxBins=64,
                                                             featureSubsetStrategy="sqrt", seed=42, **p))
    (pd.Series(rf.featureImportances.toArray(), index=FEATS).sort_values(ascending=False)
       .to_csv(f"{BASE}/reports/rf_importance_{RUN}_{TASK}.csv", header=["importance"]))

if "xgb" in MODELS:  # GPU on L4 (1 worker); on CPU one worker per core; class weights via weight_col
    hardware = {"device": "cuda", "num_workers": 1} if GPU else {"device": "cpu", "num_workers": CORES}
    grid = [{"max_depth": d, "n_estimators": n, "learning_rate": 0.1} for d in (6, 10) for n in (200, 400)]
    xgb = best_of("xgb", grid, lambda p: SparkXGBClassifier(features_col="features", label_col="y", weight_col="w",
                                                           tree_method="hist", seed=42, **hardware, **p))

# 7e: save results; keep rows from earlier runs (for example DT/RF on CPU, XGBoost later on L4)
results = pd.DataFrame(RESULTS)
path = f"{BASE}/reports/val_results_{RUN}_{TASK}.csv"
if os.path.exists(path):
    results = pd.concat([pd.read_csv(path), results]).drop_duplicates(["model", "params"], keep="last")
results.to_csv(path, index=False)
```

**توضیح:** یک نوت‌بوک برای هر دو کار و هر دو دور؛ فقط ۵ تنظیم بالا عوض می‌شود.
- class weight فقط از `train` حساب می‌شود و کلاس‌های کوچک وزن بیشتری می‌گیرند.
- برای هر مدل ۴ ترکیب hyperparameter آموزش داده می‌شود، و بهترین ترکیب با macro-F1 روی `val` انتخاب و در Drive ذخیره می‌شود.
- `test` در این مرحله اصلاً خوانده نمی‌شود، تا ارزیابی نهایی منصفانه بماند.
- زمان آموزش هم ثبت می‌شود، چون در درس کلان‌داده مقایسه زمان اجرا هم مهم است.
- `RUN` از تنظیم‌ها ساخته می‌شود (مثلاً `domain42_nowin`)، پس هر ترکیب فایل و پوشه جدا دارد و نتیجه قبلی پاک نمی‌شود.

نتیجه Round 1 روی `val`: binary حدود 0.9575 برای هر سه مدل، multi بین 0.839 و 0.845.

```python
# === Phase 6b: Why do all Round 1 models stop at the same score? (notebook 04b_ambiguity_check) ===
# A train row is "ambiguous" when the exact same feature values also appear with another label.
# No model can separate such rows, so their share is a ceiling on recall.
spark, CORES = start_spark()
train = load_split(spark, "train")
NUMERIC = {"int", "bigint", "double", "float", "smallint", "tinyint", "boolean"}
ALL_FEATS = [c for c, t in train.dtypes if t in NUMERIC and c != "is_attack"]
FEATURE_SETS = {"domain42": DOMAIN42,
                "domain50": DOMAIN50,
                "domain46": DOMAIN46,
                "domain41_nowin": [c for c in DOMAIN42 if c != "fwd_init_win_bytes"],
                "all": ALL_FEATS}
report_path = f"{BASE}/reports/feature_report.csv"   # Phase 4b output; checked once it exists
if os.path.exists(report_path):
    kept = pd.read_csv(report_path).query("status == 'kept'")["column"].tolist()
    FEATURE_SETS["data_kept"] = kept
    FEATURE_SETS["data_kept_nowin"] = [c for c in kept if c not in ("fwd_init_win_bytes", "bwd_init_win_bytes")]
class_totals = train.groupBy("label").count().withColumnRenamed("count", "total")

summary, pairs = [], []
for name, cols in FEATURE_SETS.items():
    # shortcut: a 64-bit hash of the feature values instead of grouping by every column; collisions are negligible at 2.2M rows
    hashed = train.select("label", F.xxhash64(*cols).alias("h"))
    groups = (hashed.groupBy("h").agg(F.sort_array(F.collect_set("label")).alias("labels"))
                    .filter(F.size("labels") > 1))                   # value sets seen with 2+ labels
    ambiguous = hashed.join(groups, "h")
    s = (ambiguous.groupBy("label").count().join(class_totals, "label", "right").fillna(0)
                  .withColumn("share", F.round(F.col("count") / F.col("total"), 4))
                  .withColumn("feature_set", F.lit(name)).withColumn("n_features", F.lit(len(cols))).toPandas())
    summary.append(s)
    p = ambiguous.groupBy("label", F.array_join("labels", " + ").alias("shares_values_with")).count().toPandas()
    p["feature_set"] = name
    pairs.append(p)

pd.concat(summary).to_csv(f"{BASE}/reports/ambiguity_by_class.csv", index=False)
pd.concat(pairs).to_csv(f"{BASE}/reports/ambiguity_pairs.csv", index=False)

# Overlap check (Dec 19): share of test rows whose exact feature values also appear in train.
# Duplicates were removed on all columns before the split, but two different flows can still be identical on a feature subset.
overlap = []
for split_name in ["test_balanced", "test_natural"]:
    test = load_split(spark, split_name)
    test_totals = test.groupBy("label").count().withColumnRenamed("count", "total")
    for name in ["domain42", "domain50", "data_kept", "all"]:
        cols = FEATURE_SETS[name]
        train_hashes = train.select(F.xxhash64(*cols).alias("h")).distinct()
        seen = test.select("label", F.xxhash64(*cols).alias("h")).join(train_hashes, "h", "left_semi")   # test rows seen in train
        o = (seen.groupBy("label").count().join(test_totals, "label", "right").fillna(0)
                 .withColumn("share", F.round(F.col("count") / F.col("total"), 4))
                 .withColumn("feature_set", F.lit(name)).withColumn("test_set", F.lit(split_name)).toPandas())
        overlap.append(o)
overlap = pd.concat(overlap)
overlap.to_csv(f"{BASE}/reports/train_test_overlap.csv", index=False)
overlap.pivot_table(index="label", columns=["test_set", "feature_set"], values="share")

# Timestamp check (Dec 20): time-gap columns should hold seconds, not dates.
# LO, HI (setup cell): Unix dates Jul 2017 - Jun 2018 (capture: Feb 14 - Mar 2, 2018).
stamp = []
for split_name in ["train", "test_balanced", "test_natural"]:
    df = train if split_name == "train" else load_split(spark, split_name)
    is_date = {c: ((F.col(c) >= LO) & (F.col(c) <= HI)) for c in ALL_FEATS}
    any_date = F.greatest(*[e.cast("int") for e in is_date.values()])   # 1 if any column holds a date
    hits = (df.groupBy("label")
              .agg(F.count("*").alias("total"), F.sum(any_date).alias("ANY_COLUMN"),
                   *[F.sum(e.cast("int")).alias(c) for c, e in is_date.items()])
              .toPandas()
              .melt(id_vars=["label", "total"], var_name="column", value_name="count"))
    hits = hits[hits["count"] > 0].copy()
    hits["share"] = (hits["count"] / hits["total"]).round(4)
    hits["split"] = split_name
    stamp.append(hits)
stamp = pd.concat(stamp)
stamp.to_csv(f"{BASE}/reports/timestamp_values.csv", index=False)
stamp[stamp["split"] == "train"].pivot_table(index="column", columns="label", values="share").fillna(0)

# Leak check (Dec 20): can the domain46 columns still tell which rows came from a broken source file?
# "broken" = any time-gap column holds a date. Within a class, accuracy far above the majority share = leftover leak.
from pyspark.ml.feature import VectorAssembler
from pyspark.ml.classification import DecisionTreeClassifier
broken = F.greatest(*[((F.col(c) >= LO) & (F.col(c) <= HI)).cast("int") for c in time_columns()]).cast("double")
d = VectorAssembler(inputCols=DOMAIN46, outputCol="features").transform(train.withColumn("broken", broken))
fit_part, check_part = d.select("features", "broken", "label").randomSplit([0.7, 0.3], seed=42)
pred = DecisionTreeClassifier(labelCol="broken", maxDepth=10, seed=42).fit(fit_part).transform(check_part)
leak = (pred.groupBy("label")
            .agg(F.count("*").alias("rows"), F.avg("broken").alias("broken_share"),
                 F.avg((F.col("prediction") == F.col("broken")).cast("int")).alias("accuracy"))
            .toPandas())
leak["majority_share"] = leak["broken_share"].apply(lambda b: max(b, 1 - b))   # accuracy of always guessing the larger group
leak = leak.round(4).sort_values("label")
leak.to_csv(f"{BASE}/reports/leak_check_domain46.csv", index=False)
leak
```

**توضیح:** وقتی DT، RF و XGBoost با هر تنظیمی به یک عدد می‌رسند، مشکل احتمالاً از ویژگی‌هاست نه از مدل. این بخش می‌شمارد چند ردیف `train` دقیقاً مثل ردیفی با برچسب دیگر هستند. نتیجه نشان داد با ۴۲ ویژگی نیمی از HOIC، SSH و Bot از کلاس‌های دیگر قابل تشخیص نیستند، ولی با همه ۳۱۶ ویژگی هیچ ردیف مبهمی نیست. پس دور دوم باید ویژگی‌های جداکننده را نگه دارد. بعد از فاز 4b، دو مجموعه `data_kept` و `data_kept_nowin` هم به همین چک اضافه شدند: روی ۵۸ ستون صفر ردیف مبهم، و روی ۵۶ ستون فقط ۱۸ ردیف.

```python
# === Phase 4b: Data-driven feature selection on train only (notebook 03_features; run Dec 15) ===
spark, CORES = start_spark()
train = load_split(spark, "train").cache()
ALL_FEATS = [c for c in train.columns if c not in ("label", "is_attack")]

# 6a: constant columns carry no information
stddev = train.select([F.stddev(c).alias(c) for c in ALL_FEATS]).first().asDict()
constant = [c for c, v in stddev.items() if not v]
nonconstant = [c for c in ALL_FEATS if c not in constant]

# 6b: ~20k rows per class in pandas; drop one of each pair with |r| > 0.95 (a domain column is kept)
class_counts = {r["label"]: r["count"] for r in train.groupBy("label").count().collect()}
sample = train.sampleBy("label", {k: min(1.0, 20000 / n) for k, n in class_counts.items()}, seed=42).toPandas()
corr = sample[nonconstant].replace(MISSING, np.nan).corr().abs()   # sentinel would distort the correlation
upper = corr.where(np.triu(np.ones(corr.shape), 1).astype(bool))  # each pair once
dropped_corr = {}                                                  # dropped column -> the column it duplicates
for a in upper.columns:
    for b in upper.index[upper[a] > 0.95]:
        if a in dropped_corr or b in dropped_corr:
            continue
        drop, keep = (a, b) if (b in DOMAIN42 and a not in DOMAIN42) else (b, a)
        dropped_corr[drop] = keep
candidates = [c for c in nonconstant if c not in dropped_corr]

# 6c: Random Forest importance on 10 classes, cross-checked with the ANOVA F-test
from pyspark.ml.feature import VectorAssembler, StringIndexer
from pyspark.ml.classification import RandomForestClassifier
from sklearn.feature_selection import f_classif

sdf = spark.createDataFrame(sample[candidates + ["label"]])
sdf = StringIndexer(inputCol="label", outputCol="y").fit(sdf).transform(sdf)
sdf = VectorAssembler(inputCols=candidates, outputCol="features").transform(sdf)
rf = RandomForestClassifier(labelCol="y", numTrees=100, maxDepth=12, seed=42).fit(sdf)
importance = pd.Series(rf.featureImportances.toArray(), index=candidates).sort_values(ascending=False)

X = sample[candidates].replace(MISSING, np.nan)
f_values, _ = f_classif(X.fillna(X.median()).fillna(0), sample["label"])   # ANOVA needs real numbers
anova = pd.Series(f_values, index=candidates).fillna(0)
rank = pd.DataFrame({"rf_importance": importance, "anova_rank": anova.rank(ascending=False)})
rank["rf_rank"] = rank["rf_importance"].rank(ascending=False)

# 6d: top 10 features per attack (one attack vs Benign)
top_attacks = {c: [] for c in candidates}
for attack in sorted(set(sample["label"]) - {"Benign"}):
    s = sample[sample["label"].isin(["Benign", attack])]
    d = spark.createDataFrame(s[candidates].assign(y=(s["label"] == attack).astype(float)))
    d = VectorAssembler(inputCols=candidates, outputCol="features").transform(d)
    m = RandomForestClassifier(labelCol="y", numTrees=50, maxDepth=10, seed=42).fit(d)
    for c in pd.Series(m.featureImportances.toArray(), index=candidates).nlargest(10).index:
        top_attacks[c].append(attack)

# 6e: decide and save: keep top 40 by RF, or a domain column with some importance
TOP_N = 40
top_set = set(rank.sort_values("rf_rank").index[:TOP_N])
rows = []
for c in ALL_FEATS:
    if c in constant:
        status, reason = "dropped", "constant"
    elif c in dropped_corr:
        status, reason = "dropped", f"|r|>0.95 with {dropped_corr[c]}"
    elif c in top_set and c in DOMAIN42:
        status, reason = "kept", "data + domain"
    elif c in top_set:
        status, reason = "kept", "data only"
    elif c in DOMAIN42 and rank.loc[c, "rf_importance"] > 0.001:
        status, reason = "kept", "domain, low importance"
    else:
        status, reason = "dropped", "low importance" + (" (domain pick)" if c in DOMAIN42 else "")
    r = rank.loc[c] if c in rank.index else None
    rows.append({"column": c, "status": status, "reason": reason, "in_domain_42": c in DOMAIN42,
                 "rf_importance": None if r is None else round(r["rf_importance"], 5),
                 "importance_rank": None if r is None else int(r["rf_rank"]),
                 "anova_rank": None if r is None else int(r["anova_rank"]),
                 "top_attacks": ", ".join(top_attacks.get(c, []))})
report = pd.DataFrame(rows).sort_values(["status", "importance_rank"])
report.to_csv(f"{BASE}/reports/feature_report.csv", index=False)

# 6f: figures: top 20 features (orange = domain) and feature x attack heatmap
top20 = rank.sort_values("rf_rank").head(20)[::-1]
plt.figure(figsize=(8, 7))
plt.barh(top20.index, top20["rf_importance"], color=["tab:orange" if c in DOMAIN42 else "tab:blue" for c in top20.index])
plt.title("Top 20 features (Random Forest, 10 classes); orange = in domain list")
plt.tight_layout(); plt.savefig(f"{BASE}/reports/feature_importance.png", dpi=150); plt.show()

attacks = sorted(set(sample["label"]) - {"Benign"})
shown = [c for c in rank.sort_values("rf_rank").index if top_attacks[c]][:30]
heat = pd.DataFrame([[1 if a in top_attacks[c] else 0 for a in attacks] for c in shown], index=shown, columns=attacks)
plt.figure(figsize=(9, 10)); plt.imshow(heat, cmap="Blues", aspect="auto")
plt.xticks(range(len(attacks)), attacks, rotation=60, ha="right"); plt.yticks(range(len(shown)), shown)
plt.title("Which features are in each attack's top 10 (vs Benign)")
plt.tight_layout(); plt.savefig(f"{BASE}/reports/feature_attack_heatmap.png", dpi=150); plt.show()
```

**توضیح:** انتخاب ویژگی از روی داده در چهار مرحله انجام می‌شود:
1. حذف ستون‌های ثابت؛
2. حذف یکی از هر دو ستون خیلی همبسته، که اطلاعات تکراری دارند؛
3. رتبه‌بندی با اهمیت Random Forest و تأیید آن با ANOVA؛
4. پیدا کردن ۱۰ ویژگی مهم هر حمله در برابر Benign.

همه این محاسبات فقط روی `train` انجام می‌شود، تا `val` و `test` روی انتخاب ویژگی اثر نگذارند. خروجی یک جدول است که برای هر ستون وضعیت و دلیل را نوشته، به‌همراه دو نمودار. نتیجه اجرای ۱۵ دسامبر: از ۳۱۶ ستون، ۵۸ ستون نگه داشته شد (۳ ثابت، ۱۳۹ همبسته و ۱۱۶ کم‌اهمیت حذف شدند).

```python
# === Phase 6, Round 2: same notebook (04_models), only the settings cell changes ===
TASK = "binary"           # run once with "binary" and once with "multi"
FEATURE_SET = "data"      # the 58 columns with status == "kept" in reports/feature_report.csv
DROP_WIN = False          # second pass with True: 56 columns, without fwd_/bwd_init_win_bytes
MODELS = ["dt", "rf", "xgb"]   # with DROP_WIN = True only ["rf"] was run
SQRT_WEIGHTS = False
# Then run every cell below the settings. Outputs: models/data/<task>/, models/data_nowin/<task>/,
# reports/val_results_data_<task>.csv, reports/val_results_data_nowin_<task>.csv
```

**توضیح:** Round 2 کد جدید ندارد؛ همان نوت‌بوک Round 1 با `FEATURE_SET = "data"` اجرا می‌شود. لیست ستون‌ها از `feature_report.csv` خوانده می‌شود، پس مدل دقیقاً روی همان ۵۸ ستون فاز 4b آموزش می‌بیند. اجرای دوم بدون دو ستون window نشان می‌دهد نتیجه چقدر به این ستون‌های مشکوک وابسته است. نتیجه روی `val`: binary تا 0.9997 و multi تا 0.9988 با XGBoost؛ بدون window با RF، binary 0.9918 و multi 0.9692.

```python
# === Phase 7: Final evaluation on both test sets (notebook 05_evaluate; L4 runtime) ===
RUNS = ["domain42", "domain42_nowin", "data", "data_nowin", "domain50", "domain50_timefix", "domain46"]   # all rounds; _timefix = timestamp leak fixed
TASKS = ["binary", "multi"]
TEST_SETS = ["test_balanced", "test_natural"]   # balanced like train; natural = real 89/11 mix (real false-alarm rate)
WIN = ("fwd_init_win_bytes", "bwd_init_win_bytes")
# Shafi et al. 2025, Table 6: per-class F1 of their best model (comparison only; their test set differs)
PAPER_F1 = {"Benign": 0.94, "Bot": 0.99, "DoS_HULK": 0.84, "DoS_Golden_Eye": 0.93, "DDoS_LOIC_HTTP": 0.90,
            "DoS_SlowHTTP": 0.92, "DoS_Slowloris": 0.97, "DDoS_HOIC": 0.93, "Brute_Force_FTP": 0.99, "Brute_Force_SSH": 0.98}

from pyspark.ml.classification import DecisionTreeClassificationModel, RandomForestClassificationModel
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

LOADERS = {"dt": DecisionTreeClassificationModel, "rf": RandomForestClassificationModel, "xgb": SparkXGBClassifierModel}

def evaluate(pred, labels, binary):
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
    return m, cm

rows, cms = [], []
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
pd.concat(cms).to_csv(f"{BASE}/reports/confusion_matrices.csv", index=False)

# Main comparison: macro-F1 and Benign FPR per feature set and model, for each task and test set
for task in TASKS:
    for col in ["macro_f1", "benign_fpr"]:
        t = results[results.task == task].pivot_table(index=["run"], columns=["test_set", "model"], values=col).reindex(RUNS)
        print(f"\n{task} - {col}"); display(t.round(4))
display(results[results.task == "binary"].pivot_table(index="run", columns=["test_set", "model"], values="pr_auc").reindex(RUNS).round(4))

def plot_cm(run, task, model, test):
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
        plot_cm(run, task, best, "test_natural")

# Per-class F1 of the best multi-class model per feature set (test_balanced) next to the paper
best = (results.query("task == 'multi' and test_set == 'test_balanced'")
               .sort_values("macro_f1", ascending=False).groupby("run").head(1).set_index("run").reindex(RUNS))
paper = pd.DataFrame({"paper (Shafi 2025)": PAPER_F1})
ours = pd.DataFrame({f"{run} ({best.loc[run, 'model']})": {l: best.loc[run, f"f1_{l}"] for l in PAPER_F1} for run in RUNS})
comparison = paper.join(ours).round(3)
comparison.to_csv(f"{BASE}/reports/paper_comparison.csv")
comparison
```

**توضیح:** این تنها جایی است که `test_balanced` و `test_natural` خوانده می‌شوند. هر مدل ذخیره‌شده با همان لیست ستون‌ها و همان ترتیب label که در آموزش داشت بارگذاری می‌شود (`features_for` و `label_indexer`). معیارها برای هر کلاس جدا حساب می‌شوند، چون macro-F1 و FPR مهم‌ترین اعداد گزارش‌اند. PR-AUC فقط برای binary است و روی `test_natural`، که حمله کم است، از ROC-AUC صادقانه‌تر است. در آخر confusion matrix بهترین مدل هر مجموعه ویژگی و مقایسه F1 هر کلاس با جدول ۶ مقاله ذخیره می‌شود.

### فهرست تغییرات نسبت به کد اصلی

ردیف‌های ۱۲ دسامبر (بازنویسی نوت‌بوک‌ها) و بعد از آن:

| تغییر | دلیل |
|---|---|
| در `02_clean`، `!cp -r` به Drive با `shutil.rmtree` + `shutil.copytree` جایگزین شد | باگ: نام part-fileهای Spark در هر اجرا عوض می‌شود؛ کپی روی پوشه موجود فایل‌های قدیمی را نگه می‌داشت و در اجرای دوباره همه ردیف‌ها دو بار خوانده می‌شدند |
| نوت‌بوک‌های `notebooks/` با همین کد جایگزین شدند (۱۲ دسامبر). نسخه‌های قبلی با خروجی اجراهایشان در `notebooks/archive/` هستند | کد تمیز برای ادامه کار؛ خروجی‌های قبلی به‌عنوان مدرک نتایج حفظ می‌شوند |
| ۴ نوت‌بوک `04_models_binary`، `_multi`، `_binary_nowin`، `_multi_nowin` در یک بخش با ۵ تنظیم ادغام شدند | کد آن‌ها جز سلول تنظیمات یکی بود؛ چهار کپی یعنی هر اصلاح باید چهار بار انجام شود |
| تابع `start_spark()` و `load_split()` اضافه شد | راه‌اندازی Spark و کپی split در ۵ نوت‌بوک تکرار شده بود |
| لیست `DOMAIN42` فقط یک بار تعریف شد | در دو نوت‌بوک جدا تکرار شده بود و ممکن بود فرق کنند |
| `00_setup.ipynb` حذف شد؛ شمارش label به بخش EDA رفت | کپی از Drive با دانلود از Hugging Face جایگزین شده بود؛ کامنت `#taha was here` و دستورهای `nproc`/`free`/`df` فقط برای بررسی دستی بودند |
| در EDA، کپی داده از Drive و تابع `ok()` حذف شد؛ همان دانلود و چک footer بخش ۱ استفاده می‌شود | روش قدیمی همان باگ کپی ناقص را داشت؛ داده همان داده است |
| در `00`/`01`، Spark با حافظه ثابت `10g` و `32` partition بود؛ حالا اندازه runtime است | فقط سرعت و پایداری؛ نتیجه محاسبات عوض نمی‌شود |
| سلول‌های `!ls`، `!du` و `!ls reports` حذف شدند | فقط برای نگاه کردن بودند |
| در پاک‌سازی، `STR_NUM` داخل `text_to_numbers` از روی schema حساب می‌شود | قبلاً یک بار از نمونه dev حساب می‌شد؛ schema یکی است، پس همان ۱۸ ستون است |
| محاسبه sentinel در یک تابع `lowest_real_value` | دو بار (dev و full) با کد تکراری نوشته شده بود |
| چک‌های نمونه ۱٪ زیر `RUN_DEV_CHECKS` جمع شدند | برای اجرای کامل لازم نیستند، ولی برای بازتولید نتایج گزارش می‌مانند |
| سلول Diagnostic در `04_models_*` حذف شد | باگ داشت (پایین، مورد ۱)؛ نوت‌بوک `04b` همان کار را درست انجام می‌دهد |
| در `best_of`، tuple `best` به سه متغیر با نام روشن تبدیل شد؛ `run` به `fit_and_score` تغییر نام داد | خوانایی؛ منطق انتخاب یکسان است |
| نام متغیرها: `smp` به `sample`، `left2` به `candidates`، `rep` به `report`، `asm` به `assembler` | خوانایی |
| `print`های میانی (مثلاً `rank.head(30)` و `stats.show()`) حذف شدند | فقط نمایشی بودند؛ همه نتایج در CSV ذخیره می‌شوند |
| `DROP_WIN=True` حالا هر دو ستون `fwd_init_win_bytes` و `bwd_init_win_bytes` را حذف می‌کند (۱۵ دسامبر) | مجموعه data-driven هر دو را دارد. در domain42 فقط `fwd_init_win_bytes` هست، پس نتایج Round 1 عوض نمی‌شوند (اجرای دوباره همان اعداد را داد) |
| در `04b`، مجموعه‌های `data_kept` و `data_kept_nowin` اضافه شدند، فقط اگر `feature_report.csv` وجود داشته باشد | چک ابهام برای مجموعه Round 2 هم لازم بود |
| نوت‌بوک جدید `05_evaluate` (فاز ۷) | قبلاً نوت‌بوک ارزیابی وجود نداشت. یک حلقه همه مدل‌های ذخیره‌شده را روی هر دو test ارزیابی می‌کند؛ لیست ستون‌ها با همان قانون `04_models` ساخته می‌شود (`features_for`) تا با آموزش یکی باشد |
| در این سند، سرتیترها از «Step» به «Phase» تغییر کردند و بخش‌ها به ترتیب اجرا مرتب شدند (Round 1، بررسی ابهام، 4b، Round 2، فاز ۷) | فقط خوانایی؛ کد نوت‌بوک‌ها عوض نشده است |
| بخش «Round 2» فقط سلول تنظیمات است، نه کد جدید | Round 2 همان نوت‌بوک Round 1 است؛ کپی کردن کد یعنی دو نسخه که ممکن است از هم جدا شوند |

### فهرست باگ‌ها و نشت احتمالی داده (اصلاح بی‌صدا انجام نشده)

**اصلاح‌شده با اطلاع شما (تاریخچه):**
1. سلول Diagnostic در `04_models_*` (خطای `NameError` و مقایسه بی‌معنی در multi) حذف شد؛ روی نتایج ذخیره‌شده اثری نداشت.
2. `SQRT_WEIGHTS` در نام اجرا نبود و می‌توانست نتایج قبلی را بازنویسی کند؛ `_sqrtw` اضافه شد (هیچ‌وقت با `True` اجرا نشده بود).
3. کپی `!cp -r` به Drive در `02_clean` فایل‌های قدیمی Spark را نگه می‌داشت و در اجرای دوباره ردیف‌ها دو برابر می‌شدند؛ با `rmtree` + `copytree` جایگزین شد. چک شد: پوشه `split=train` در Drive همان ۲۰۰ فایل محلی را دارد.

**باز، بررسی نشده:**
4. **ردیف‌های یکسان بین train و test (بررسی شد، ۱۹ دسامبر):** حذف تکراری روی همه ستون‌ها انجام شده بود، ولی دو flow می‌توانند روی یک زیرمجموعه ستون یکسان باشند. شمارش در `reports/train_test_overlap.csv`: روی ۵۰ ستون ۴ ردیف `test_balanced` و ۳۹ ردیف `test_natural` (تقریباً صفر)؛ روی ۵۸ ستون 0.08٪ و 0.04٪؛ روی ۴۲ ستون ۱۷.۷٪ و ۱۳.۷٪ (همان گروه مبهم Benign/Bot/SSH/HOIC). نمره مدل اصلی از این ناشی نمی‌شود.
5. **اثر محیط آزمایشگاه (نه نشت به معنی دقیق):** ستون‌های window (رتبه ۷ و ۱۱) و header bytes (بین مهم‌ترین‌ها) ممکن است به سیستم‌عامل ماشین‌های آزمایشگاه وابسته باشند. شناسه، IP، port یا timestamp در ۵۸ ستون نیست؛ `duration` و `handshake_duration` طول flow هستند، نه زمان ضبط. بدون window، binary RF روی `test_natural` از 0.9961 به 0.9666 و FPR از 0.17٪ به 1.6٪ می‌رسد. [نامشخص – باید بررسی شود] وابستگی header bytes به سیستم‌عامل.
6. **جزئی، EDA روی کل داده:** EDA و چک sentinel روی کل داده (شامل ردیف‌هایی که بعداً test شدند) انجام شد. هیچ پارامتری که مدل یاد بگیرد از آن ساخته نشد (فقط حذف `protocol` و انتخاب `-1e9`)، پس اثرش بسیار کم است. در گزارش یک خط کافی است.
7. **جزئی، فیلتر همبستگی در `03_features`:** ستونی که در یک جفت «نگه داشته» شده ممکن است در جفت بعدی حذف شود؛ مثلاً زوج `idle_max` و `idle_mean`. در آن صورت ستونی که به‌خاطرش حذف شده بود نماینده‌ای ندارد. اثر روی نتیجه: [نامشخص – باید بررسی شود]؛ با نتایج Round 2 احتمالاً کم است.
8. **مقایسه با مقاله:** `paper_comparison.csv` نمره ما روی `test_balanced` را با جدول ۶ مقاله مقایسه می‌کند که test دیگری دارد. باگ نیست، ولی باید در گزارش «تقریبی» نوشته شود.
9. **ناهماهنگی مستندات (باگ نیست):**
   - `PROJECT_PLAN.md` برای XGBoost binary `scale_pos_weight` و برای تنظیم `TrainValidationSplit` را می‌گوید؛ کد `weight_col` و یک حلقه دستی روی `val` دارد که همان ایده است.
   - متن یافته‌های `01_eda` هنوز ادغام حملات وب در `Web_Attack` را پیشنهاد می‌کند، در حالی که بعداً حذف شدند.

10. **نشت timestamp در ستون‌های `IAT` (پیدا شد ۲۰ دسامبر، رفع شد در v2):** ۱۸ ستون فاصله زمانی وقتی فاصله‌ای وجود ندارد زمان ضبط را دارند؛ چون هر حمله در روز خودش ضبط شده، برچسب را لو می‌دهند. ۴ تا در domain50 و چند تا در ۵۸ ستون بودند، پس همه عددهای domain50 و data-driven آلوده‌اند. رفع: حذف ستون‌ها (`v2_domain`، ۴۶ ستون). اثر: binary تقریباً هیچ، multi روی `test_natural` 0.9315 → 0.8068.

**چک‌شده و سالم:** فاز 4b فقط `train` را می‌خواند؛ `04_models` فقط `train` و `val`؛ class weight فقط از `train`؛ `test_natural` قبل از ساخت مجموعه کاری جدا شد، پس با `train` هم‌پوشانی ندارد؛ ستون‌های شناسه قبل از هر کاری حذف شدند.

---

## بخش ۳: نقشه راه (سابقه؛ پروژه تمام شده است)

### جدول فازها

| فاز | وضعیت | خروجی | مسئول | تاریخ |
|---|---|---|---|---|
| 0: آماده‌سازی محیط | انجام شده | Colab + Spark 4.0، repo در GitHub، پوشه مشترک Drive | Iman | ۲۸ نوامبر |
| 1: دریافت داده | انجام شده | دانلود از Hugging Face و چک 48,182,782 ردیف | Iman | ۲۸ نوامبر |
| 2: EDA | انجام شده | `01_eda.ipynb`، ۴ CSV، ۸ نمودار | Both (اجرای اول: Iman) | ۲ دسامبر |
| 3: پاک‌سازی | انجام شده | `processed/clean` (44.3M ردیف، ۳۱۸ ستون)، `cleaning_summary.csv` | Iman | ۹ دسامبر |
| 5: تقسیم و عدم توازن | انجام شده | `processed/splits`، `split_summary.csv` | Iman | ۹ دسامبر |
| 4a: ویژگی حوزه‌ای | انجام شده | ۴۲ ویژگی، `features_domain42.csv`، سند 4a | Taha | ۱۰ دسامبر |
| 6، Round 1 | انجام شده | `val_results_domain42*`، مدل‌ها در Drive | Both | ۱۲ دسامبر |
| بررسی سقف (ابهام) | انجام شده | `ambiguity_by_class.csv`، `ambiguity_pairs.csv` | Iman | ۱۲ دسامبر |
| اجرای دوباره همه فازها با نوت‌بوک‌های جدید | انجام شده | همان اعداد قبلی | Iman | ۱۵ دسامبر |
| 4b: ویژگی data-driven | انجام شده | `feature_report.csv` (۵۸ ستون)، ۲ نمودار | Taha (اجرا: Iman) | ۱۵ دسامبر |
| 6، Round 2 | انجام شده | `val_results_data*` | Iman | ۱۶ دسامبر |
| 7: ارزیابی و مقایسه | انجام شده | `test_results.csv`، `confusion_matrices.csv`، `paper_comparison.csv`، `cm_*.png` | Iman | ۱۶ دسامبر |
| 8: تفسیر (قوانین DT، importance، ربط ویژگی به حمله) | انجام شده در v2 (`v2_04_interpretation`)؛ ربط ویژگی‌ها به هر حمله کامل نشد | قوانین If-Then از `dt_rules_domain50_*.txt`، نمودار importance از `rf_importance_domain50_*.csv`، علت اشتباه Benign → HULK/Slowloris/Bot | Taha | ۱۹ دسامبر |
| Round 3: domain50 (۵۰ ویژگی) | انجام شده | چک ابهام (صفر ردیف)، `val_results_domain50_*`، ردیف‌های `domain50` در `test_results.csv`، `cm_domain50_*` | Iman | ۱۹ دسامبر |
| شمارش ردیف‌های یکسان بین train و test | انجام شده | `train_test_overlap.csv`: ۵۰ ستون ۴ و ۳۹ ردیف (تقریباً صفر)، ۵۸ ستون 0.08٪ و 0.04٪، ۴۲ ستون ۱۷.۷٪ و ۱۳.۷٪ | Iman | ۱۹ دسامبر |
| کشف نشت timestamp (فاز ۸) | انجام شده | آستانه‌های تاریخ در قوانین DT؛ `timestamp_values.csv` | Iman | ۲۰ دسامبر |
| v2: اجرای دوباره بدون نشت | انجام شده | `reports_v2/`، `v1_vs_v2.csv`، `day_gate.csv`، نمودار pipeline جدید | Iman | ۲۰ دسامبر |
| توقف کد (code freeze) | انجام شده | همه عددها نهایی | Both | ۱۹ دسامبر (آخر روز) |
| پیش‌نویس کامل گزارش | انجام شده | داده، پاک‌سازی، تقسیم، مدل، نتایج، محدودیت‌ها (Iman)؛ ویژگی‌ها و تفسیر (Taha) | Both | ۲۰ دسامبر |
| گزارش نهایی، اسلاید، repo، تمرین | گزارش، اسلاید و repo انجام شده؛ دو تمرین انجام نشد؛ تگ `v1.0` در ۲۳ دسامبر زده شد | گزارش PDF، README، تگ `v1.0`، اسلایدهای ۱۲ تا ۱۵ و پشتیبان، دو تمرین با زمان‌گیری | Both | ۲۱ دسامبر |
| تحویل | انجام شده | ارسال گزارش و repo، ارائه در کلاس | Both | **۲۲ دسامبر** |

### برنامه روزهای پایانی (سابقه)

> ددلاین در ۱۸ دسامبر از ۲۹ به **۲۲ دسامبر** تغییر کرد: گزارش کتبی، repo و ارائه همه همان روز.

| تاریخ | Iman | Taha | چرا این ترتیب |
|---|---|---|---|
| سه‌شنبه ۲۲ دسامبر | ارسال گزارش و repo؛ ارائه | ارائه | ددلاین جدید |
| دوشنبه ۲۱ دسامبر | ویرایش نهایی گزارش (PDF)؛ README و تگ `v1.0`؛ بازبینی اسلایدها | تمام کردن اسلایدها و اسلایدهای پشتیبان؛ بازبینی گزارش | آخر روز: گزارش نهایی و دو تمرین کامل با زمان‌گیری |
| یکشنبه ۲۰ دسامبر | گزارش: داده، پاک‌سازی، تقسیم، مدل‌ها، نتایج، محدودیت‌ها | گزارش: ویژگی‌ها و تفسیر؛ شروع اسلایدها | اسلاید خلاصه گزارش است، پس گزارش اول نوشته می‌شود؛ عددها از شب قبل قفل شده‌اند |
| شنبه ۱۹ دسامبر | آموزش و ارزیابی domain50 (اگر چک قبول شد)؛ شمارش ردیف‌های یکسان | تمام کردن فاز ۸ | آخر روز code freeze؛ هر آزمایشی بعد از این وقت اسلاید را می‌خورد |
| جمعه ۱۸ دسامبر | اضافه کردن domain50 به نوت‌بوک‌ها؛ چک ابهام | شروع فاز ۸: قوانین DT، نمودار importance | تصمیم Option B یا C امشب گرفته شود |

### خروجی‌های نهایی (آنچه تحویل می‌دهیم)

1. **مدل‌های آموزش‌دیده** (دیگر در Drive نیستند؛ `models/<run>/<task>/{dt,rf,xgb}` و `label_indexer`): v2_domain (مدل نهایی)، domain50، domain42 و data (هر سه مدل)، domain42_nowin و data_nowin (RF).
2. **CSVهای نتایج:** `reports/val_results_*.csv` (انتخاب مدل) و `reports/test_results.csv` (ارزیابی نهایی).
3. **Confusion matrixها:** `reports/confusion_matrices.csv` و `figures/cm_{domain50,domain42,data}_{binary,multi}_xgb_test_natural.png`.
4. **مقایسه ۴۲، ۵۸ و ۵۰ ویژگی:** جدول نتایج پایین، به‌همراه `ambiguity_by_class.csv` (علت فرق) و `train_test_overlap.csv` (ردیف‌های یکسان بین train و test).
5. **مقایسه با مقاله:** `reports/paper_comparison.csv` (F1 هر کلاس در برابر جدول ۶).
6. **نمودارهای feature importance:** `figures/feature_importance.png`، `figures/feature_attack_heatmap.png`، و نمودارهای فاز ۸.
7. **قوانین DT:** خروجی فاز ۸ (قوانین خام همه دورها به‌صورت `dt_rules_*.txt` در Drive هستند، از جمله `dt_rules_domain50_*`).
8. **گزارش نهایی.**
9. **اسلایدهای ارائه.**
10. **repo GitHub** (`IMMAN99/ml-nids`): نوت‌بوک‌ها، `reports/`، `figures/`، `docs/`، `PROJECT_PLAN.md`، README.

### جدول نتایج برای گزارش

همه اعداد از `reports/test_results.csv` (فاز ۷) و `reports_v2/test_results.csv` (v2). مدل اصلی (پررنگ): XGBoost روی `v2_domain` (۴۶ ستون بدون نشت). ردیف‌های domain50 و data-driven به نشت timestamp آلوده‌اند و فقط برای مقایسه می‌مانند. FPR = Benign FPR، یعنی سهم flowهای عادی که حمله اعلام شدند. PR-AUC فقط برای binary محاسبه شده است.

| مدل | مجموعه ویژگی | کار | macro-F1 (balanced / natural) | FPR (balanced / natural) | PR-AUC (balanced / natural) |
|---|---|---|---|---|---|
| Decision Tree | domain42 (42) | binary | 0.9577 / 0.8514 | 8.71% / 8.71% | 0.9915 / 0.9468 |
| Random Forest | domain42 (42) | binary | 0.9576 / 0.8513 | 8.71% / 8.72% | 0.9914 / 0.9466 |
| XGBoost | domain42 (42) | binary | 0.9577 / 0.8514 | 8.70% / 8.71% | 0.9915 / 0.9446 |
| Random Forest | domain42_nowin (41) | binary | 0.9560 / 0.8502 | 8.75% / 8.75% | 0.9911 / 0.9452 |
| Decision Tree | data-driven (58) | binary | 0.9996 / 0.9992 | 0.03% / 0.03% | 0.9999 / 0.9996 |
| Random Forest | data-driven (58) | binary | 0.9987 / 0.9961 | 0.17% / 0.17% | 0.9999 / 0.9997 |
| XGBoost | data-driven (58) | binary | 0.9997 / 0.9991 | 0.03% / 0.04% | 1.0000 / 1.0000 |
| Random Forest | data_nowin (56) | binary | 0.9918 / 0.9666 | 1.61% / 1.60% | 0.9990 / 0.9855 |
| Decision Tree | domain50 (50) | binary | 0.9979 / 0.9924 | 0.34% / 0.34% | 0.9995 / 0.9979 |
| Random Forest | domain50 (50) | binary | 0.9991 / 0.9979 | 0.08% / 0.08% | 0.9999 / 0.9996 |
| XGBoost | domain50 (50) | binary | 0.9995 / 0.9992 | 0.03% / 0.03% | 1.0000 / 1.0000 |
| Decision Tree | v2_domain (46) | binary | 0.9992 / 0.9994 | 0.01% / 0.01% | 0.9998 / 0.9987 |
| Random Forest | v2_domain (46) | binary | 0.9989 / 0.9981 | 0.08% / 0.07% | 0.9999 / 0.9993 |
| **XGBoost** | **v2_domain (46)** | binary | **0.9993 / 0.9987** | **0.04% / 0.05%** | **1.0000 / 0.9998** |
| Decision Tree | domain42 (42) | multi | 0.8404 / 0.7436 | 9.56% / 9.57% | — |
| Random Forest | domain42 (42) | multi | 0.8372 / 0.7420 | 9.68% / 9.69% | — |
| XGBoost | domain42 (42) | multi | 0.8437 / 0.7442 | 9.45% / 9.47% | — |
| Random Forest | domain42_nowin (41) | multi | 0.8219 / 0.6412 | 10.49% / 10.47% | — |
| Decision Tree | data-driven (58) | multi | 0.9861 / 0.9174 | 0.20% / 0.20% | — |
| Random Forest | data-driven (58) | multi | 0.9676 / 0.8971 | 1.01% / 0.98% | — |
| XGBoost | data-driven (58) | multi | 0.9989 / 0.9756 | 0.04% / 0.05% | — |
| Random Forest | data_nowin (56) | multi | 0.9683 / 0.8602 | 2.60% / 2.62% | — |
| Decision Tree | domain50 (50) | multi | 0.9777 / 0.9005 | 0.46% / 0.47% | — |
| Random Forest | domain50 (50) | multi | 0.9690 / 0.8717 | 1.08% / 1.07% | — |
| XGBoost | domain50 (50) | multi | 0.9926 / 0.9315 | 0.20% / 0.22% | — |
| Decision Tree | v2_domain (46) | multi | 0.8229 / 0.8030 | 1.77% / 1.78% | — |
| Random Forest | v2_domain (46) | multi | 0.7908 / 0.7119 | 1.78% / 1.79% | — |
| **XGBoost** | **v2_domain (46)** | multi | **0.8263 / 0.8068** | **1.77% / 1.78%** | **—** |

- multi-class: PR-AUC محاسبه نشده است (`05_evaluate` فقط برای binary آن را حساب می‌کند).
- برای `_nowin` فقط RF آموزش داده شد، پس DT و XGBoost در این دو مجموعه نیستند.

### ۵ سؤال احتمالی استاد

**۱. چرا 0.9995 بیش‌برازش (overfitting) نیست؟**
- `test` تا فاز ۷ خوانده نشد و انتخاب مدل و ویژگی فقط با `train` و `val` انجام شد.
- عدد `val` (0.9995) با `test_balanced` (0.9995) و `test_natural` (0.9992) یکی است (مدل binary روی ۵۰ ویژگی). مدل بیش‌برازش‌شده روی داده جدید افت می‌کند.
- ردیف‌های تکراری کامل قبل از تقسیم حذف شدند، پس هیچ ردیفی هم در train و هم در test نیست.
- چک ابهام نشان می‌دهد این ۵۰ ستون (و ۵۸ ستون) کلاس‌ها را واقعاً از هم جدا می‌کنند.
- چک هم‌پوشانی (۱۹ دسامبر، `reports/train_test_overlap.csv`): روی ۵۰ ستون فقط ۴ ردیف از 471,686 ردیف `test_balanced` و ۳۹ ردیف از 2,213,358 ردیف `test_natural` عیناً در `train` هستند (تقریباً صفر). پس نمره بالا از «دیدن همان ردیف‌ها» نیست. برای مقایسه: روی ۴۲ ستون ۱۷.۷٪ و ۱۳.۷٪، روی ۵۸ ستون 0.08٪ و 0.04٪.
- **محدودیتی که باید گفت:** همه داده از یک آزمایشگاه است. نتیجه بیش‌برازش به این داده نیست، ولی تعمیم به شبکه دیگر ثابت نشده (سؤال ۵).

**۲. چرا ۴ کلاس را حذف کردید؟**
- Brute_Force_Web، Brute_Force_XSS، SQL_Injection و Infiltration جمعاً ۸۷۹ ردیف از ۴۸ میلیون بودند. با این تعداد نه آموزش قابل اعتماد است و نه ارزیابی (test آن‌ها چند ده ردیف می‌شد).
- مقاله مرجع (Shafi et al. 2025) هم همین کار را کرده، پس مقایسه با جدول ۶ ممکن است.
- ادغام آن‌ها در یک کلاس `Web_Attack` حمله‌هایی با رفتار متفاوت را یکی می‌کرد.
- در گزارش می‌گوییم این حمله‌ها پوشش داده نمی‌شوند.

**۳. چرا ویژگی‌های حوزه‌ای شکست خوردند؟**
- مشکل از مدل نبود: هر سه مدل با هر تنظیمی به همان سقف رسیدند.
- با ۴۲ ستون، ۱۶.۵٪ ردیف‌های `train` دقیقاً مثل ردیفی از کلاس دیگرند (نیمی از HOIC، SSH و Bot). مدل این‌ها را فقط می‌تواند حدس بزند.
- روی همه ۳۱۶ ستون و روی ۵۸ ستون data-driven هیچ ردیف مبهمی نیست. پس اطلاعات لازم در داده بود، ولی در آن ۴۲ ستون نبود.
- با اضافه کردن ۸ ستون جداکننده (۵۰ ویژگی) ردیف مبهم صفر شد و binary از 0.9577 به 0.9995 رسید.
- نتیجه قابل گزارش: دانش حوزه برای توضیح خوب است، ولی باید با چک داده تأیید شود.

**۴. چرا macro-F1 و چرا دو test set؟**
- مدلی که همه چیز را Benign بگوید روی `test_natural` حدود ۸۹٪ accuracy می‌گیرد. macro-F1 به همه کلاس‌ها وزن برابر می‌دهد و این را لو می‌دهد.
- `test_balanced` با train هم‌توزیع است و مقایسه مدل‌ها را منصفانه می‌کند.
- `test_natural` توزیع واقعی دارد و FPR و PR-AUC واقعی را نشان می‌دهد. مثال: Slowloris روی `test_balanced` خوب است (F1 0.931)، ولی روی `test_natural` Precision آن 0.21 می‌شود.

**۵. آیا ستون‌های window و header bytes «تقلب» آزمایشگاهی نیستند؟**
- این سؤال باز است و باید صادقانه گفت.
- `fwd_init_win_bytes` و `bwd_init_win_bytes` (رتبه ۷ و ۱۱) معمولاً به سیستم‌عامل ماشین بستگی دارند؛ در آزمایشگاه ماشین‌های مهاجم و قربانی ثابت‌اند.
- مدل نهایی (۴۶ ویژگی) و مدل ۵۰ ویژگی هر دو ستون را دارند. آزمایش بدون window فقط روی ۵۸ ستون انجام شد: بدون این دو ستون، RF روی binary به 0.9918 (balanced) و 0.9666 (natural) و FPR 1.6٪ می‌رسد. هنوز خیلی بهتر از Round 1 (0.9576، FPR 8.7٪) است.
- مهم‌ترین ستون‌ها بعد از حذف window، `max_header_bytes`، `handshake_duration` و `fwd_mode_header_bytes` هستند. اندازه header هم ممکن است به سیستم‌عامل وابسته باشد: [نامشخص – باید بررسی شود].
- **نشت به معنی دقیق نیست** (شناسه یا زمان یا اطلاعات test نیست)، ولی تعمیم به شبکه دیگر را محدود می‌کند.

**۶. چرا multi-class در نسخه نهایی از 0.93 به 0.81 افت کرد؟**
- چون عدد قبلی به نشت timestamp آلوده بود و ما خودمان آن را پیدا کردیم (قوانین DT آستانه‌های تاریخ داشتند).
- ۱۸ ستون `IAT` وقتی فاصله‌ای نیست زمان ضبط را دارند؛ هر حمله روز خودش را دارد، پس تاریخ = برچسب.
- بعد از حذف، binary عوض نشد (0.9992 → 0.9987)؛ پس تشخیص حمله واقعی است. فقط جدا کردن چند حمله‌ای که شکل یکسان دارند (Bot/HOIC، SlowHTTP/FTP) به تاریخ وابسته بود.
- آزمون روز نشان می‌دهد ستون‌های باقی‌مانده دیگر روز را لو نمی‌دهند (0.20 در برابر 0.35 با نشت، شانس 0.10).

### سه ریسک اصلی تا ددلاین (سابقه)

| ریسک | راه کاهش |
|---|---|
| ۱. استاد نتیجه 0.9995 را غیرواقعی بداند (اثر آزمایشگاه، ردیف‌های یکسان بین train و test) | هم‌پوشانی شمرده شد: روی ۵۰ ستون تقریباً صفر (۴ و ۳۹ ردیف)؛ این را در گزارش و اسلاید بگذاریم. نتایج بدون window (Round 2) را در بخش محدودیت‌ها بگذاریم و محدودیت «یک آزمایشگاه» را خودمان بگوییم |
| ۲. فاز ۸ دیر تمام شود و گزارش بخش تفسیر نداشته باشد | ددلاین سخت ۱۹ دسامبر برای طاها. حداقل لازم: قوانین ۳ سطح اول DT و یک نمودار importance برای مدل‌های domain50. اگر تا ظهر ۲۰ دسامبر آماده نبود، Iman از `rf_importance_domain50_*.csv` و `dt_rules_domain50_*.txt` که آماده‌اند استفاده کند |
| ۳. مشکل Colab (قطع session، نبود L4، تمام شدن compute unit) در اجرای فاز ۸ | فاز ۸ GPU لازم ندارد (DT و RF روی CPU High-RAM)؛ برای XGBoost از T4 High-RAM استفاده شود. همه مدل‌ها و نتایج الان در Drive و GitHub ذخیره‌اند، پس قطع شدن فقط همان سلول را تکرار می‌کند. بعد از ۱۹ دسامبر هیچ اجرای جدیدی نباشد |
