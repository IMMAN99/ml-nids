# ML-NIDS: توضیح پروژه، کد ساده‌شده و نقشه راه

> وضعیت تا **۱۲ دسامبر ۲۰۲۶**. منابع: پروپوزال، نوت‌بوک‌های `notebooks/`، فایل‌های `reports/`، `PROJECT_PLAN.md` و گفتگوهای همین پروژه.
> هر جا معلوم نیست کاری انجام شده یا چرا، نوشته شده: [نامشخص – باید بررسی شود].

---

## بخش ۱: توضیح پروژه

### پروژه چیست و چه مسئله‌ای را حل می‌کند

هدف پروژه ساختن یک سیستم تشخیص نفوذ شبکه (NIDS) با یادگیری ماشین روی کلان‌داده است. ورودی، جریان‌های شبکه (network flows) دیتاست BCCC-CSE-CIC-IDS2018 است: حدود ۴۸.۲ میلیون flow با بیش از ۳۰۰ ویژگی آماری مثل طول بسته‌ها، نرخ ارسال، فاصله زمانی بسته‌ها و flagهای TCP. مدل باید ترافیک عادی (Benign) را با Recall بالا و نرخ هشدار کاذب (FPR) پایین از حمله جدا کند. دو کار انجام می‌شود:

- **binary**: عادی در برابر حمله؛
- **multi-class**: تشخیص نوع حمله در ۱۰ کلاس.

داده بزرگ است و کلاس‌ها به‌شدت نامتوازن‌اند (۸۹٪ Benign). برای همین پردازش با PySpark روی Google Colab انجام می‌شود. سه مدل درختی Decision Tree، Random Forest و XGBoost با هم مقایسه می‌شوند.

### کارهایی که تا امروز انجام شده (قدم به قدم)

**قدم ۰: آماده‌سازی محیط (`00_setup.ipynb`)**
- **کار:** نصب PySpark و XGBoost در Colab، اتصال Google Drive و اولین شمارش label‌ها.
- **دلیل:** قبل از هر کاری باید مطمئن شویم Spark روی Colab بالا می‌آید و داده کامل خوانده می‌شود.
- **نتیجه:** `reports/label_counts.csv`.
- **نکته:** اول Spark 3.5 نصب شد که با Java 21 در Colab ناسازگار بود، پس به `pyspark==4.0.*` رفتیم.

**قدم ۱: دریافت و بررسی داده**
- **کار:** داده اول از Drive کپی می‌شد. یک بار فایل `chunk_05` ناقص کپی شد و ۶.۷ میلیون ردیف بی‌صدا گم شد. بعد از آن داده مستقیم از Hugging Face دانلود می‌شود، و تعداد ردیف هر ۱۲ فایل با footer فایل parquet چک می‌شود (جمع باید 48,182,782 باشد).
- **دلیل:** اگر داده ناقص باشد، همه نتایج بعدی غلط است و هیچ خطایی هم دیده نمی‌شود. چک footer حدود یک ثانیه طول می‌کشد.
- **نتیجه:** سلول‌های Setup 1 و 2 در `02_clean.ipynb` با `assert` روی تعداد کل.

**قدم ۲: EDA (`01_eda.ipynb`)**
- **کار:**
  - نمودار توزیع کلاس‌ها؛
  - گزارش کیفیت داده (متن غیرعددی، NaN، inf، null)؛
  - درصد handshake ناقص در هر کلاس؛
  - میانه ویژگی‌های کلیدی در هر کلاس؛
  - box plot روی نمونه ۲۰۰۰تایی از هر کلاس.
- **دلیل:** قبل از پاک‌سازی باید بدانیم چه مشکلی در داده هست و کلاس‌ها چقدر با هم فرق دارند.
- **نتیجه:**
  - `reports/quality_report.csv`، `handshake_by_label.csv`، `key_feature_medians.csv` و ۸ نمودار؛
  - یافته‌ها: عدم توازن شدید، ۴ کلاس با کمتر از ۱۰۰۰ flow، و ۱۸ ستون عددی که به‌صورت متن (string) ذخیره شده‌اند.

**قدم ۳: پاک‌سازی (`02_clean.ipynb`، مراحل ۱ تا ۶)**
- **کار:**
  1. همه توابع اول روی نمونه ۱٪ (حدود ۴۸۰ هزار ردیف) تست شدند. بعد همان توابع روی ۴۸ میلیون ردیف اجرا شدند.
  2. حذف ستون‌های شناسه: `flow_id`، `timestamp`، `src_ip`، `dst_ip`، `src_port`، `dst_port`.
  3. حذف ۴ کلاس کوچک (Brute_Force_Web، Brute_Force_XSS، SQL_Injection، Infiltration). نتیجه: ۱۰ کلاس.
  4. ساخت ستون `incomplete_handshake` و بعد تبدیل ۱۸ ستون متنی به عدد با `try_cast`.
  5. جایگزینی همه null/NaN/inf با یک مقدار نگهبان (sentinel) برابر `-1e9`.
  6. حذف ستون `protocol` (۱۰۰٪ TCP) و حذف ردیف‌های تکراری کامل.
- **دلیل هر کار:**
  - **ستون‌های شناسه:** برچسب‌های دیتاست از روی IP مهاجم ساخته شده‌اند (مقاله Shafi et al. 2025). اگر IP یا زمان در ویژگی‌ها بماند، مدل به‌جای رفتار حمله «آدرس مهاجم» را حفظ می‌کند. این یعنی نشت داده (data leakage).
  - **کلاس‌های کوچک:** با چند صد نمونه نمی‌شود مدل قابل اعتمادی ساخت. همین تصمیم را مقاله مرجع هم گرفته، پس مقایسه با جدول ۶ مقاله منصفانه می‌ماند.
  - **ترتیب flag و `try_cast`:** `try_cast` متن «not a complete handshake» را null می‌کند و این اطلاعات از دست می‌رود. پس flag باید قبل از آن ساخته شود.
  - **sentinel:** مدل‌های درختی MLlib مقدار گمشده را قبول نمی‌کنند. `-1e9` از کوچک‌ترین مقدار واقعی داده (−33,264,237) کمتر است، پس درخت می‌تواند با یک split «گمشده» را از مقدار واقعی جدا کند. این شرط با `assert` چک می‌شود.
  - **ردیف تکراری:** اطلاعات جدیدی نمی‌دهد. اگر یک نسخه در train و نسخه دیگر در test بیفتد، نتیجه بیش از حد خوب نشان داده می‌شود.
- **نتیجه:**
  - از 48,182,782 به 44,302,493 ردیف و ۳۱۸ ستون؛
  - 3,879,410 ردیف تکراری حذف شد (تقریباً همه Benign)؛
  - داده پاک در Drive، مسیر `processed/clean`؛
  - `reports/cleaning_summary.csv`.

**قدم ۴: تقسیم داده و عدم توازن (`02_clean.ipynb`، مرحله ۷)**
- **کار:**
  - اول ۵٪ تصادفی از کل داده پاک به‌عنوان `test_natural` با همان نسبت واقعی (حدود ۸۹٪ Benign) کنار گذاشته شد: 2,213,358 ردیف.
  - از ۹۵٪ باقی‌مانده یک «مجموعه کاری» ساخته شد: Benign حدود ۱.۵ میلیون، HOIC و HULK هر کدام حدود ۳۰۰ هزار، و همه ردیف‌های کلاس‌های کوچک.
  - این مجموعه به نسبت ۷۰/۱۵/۱۵ به `train` (2,200,939)، `val` (471,219) و `test_balanced` (471,686) تقسیم شد.
- **دلیل:**
  - `test_natural` نرخ هشدار کاذب واقعی را اندازه می‌گیرد، چون در دنیای واقعی بیشتر ترافیک عادی است.
  - کم کردن Benign باعث می‌شود داده در حافظه Colab جا شود و Benign بر آموزش غالب نشود.
  - `val` برای انتخاب hyperparameter است، تا `test` تا فاز ۷ دست‌نخورده بماند.
  - SMOTE استفاده نشد، به این دلایل:
    - Spark پیاده‌سازی داخلی برای آن ندارد؛
    - نمونه مصنوعی در فضای حدود ۴۰ بعدی قابل اعتماد نیست؛
    - داده آن‌قدر بزرگ است که کم کردن Benign به‌همراه class weight کافی است.
- **نتیجه:** `processed/splits` در Drive (partition بر اساس `split`) و `reports/split_summary.csv`.

**قدم ۵: انتخاب ویژگی بر اساس دانش حوزه (فاز 4a، طاها)**
- **کار:** طاها ۴۲ ویژگی را بر اساس رفتار هر حمله انتخاب کرد، در ۱۴ خانواده ویژگی. در بازبینی ۱۰ دسامبر:
  - نام ۲۵ ستون به نام واقعی ستون‌های دیتاست اصلاح شد؛
  - توضیح کلاس‌ها با نتایج EDA هماهنگ شد؛
  - مثال‌های ساختگی با میانه‌های اندازه‌گیری‌شده جایگزین شد؛
  - ادعاهای تأییدنشده مقاله علامت خوردند.
- **دلیل:** یک مجموعه ویژگی قابل توضیح که هر ستونش دلیل امنیتی دارد.
- **نتیجه:**
  - `docs/PHASE_4A_FEATURE_SELECTION.md` و نسخه Word آن؛
  - `reports/features_domain42.csv`؛
  - ستون `fwd_init_win_bytes` به‌عنوان «اثر محیط آزمایشگاه» (lab artifact) علامت خورد.

**قدم ۶: دور اول مدل‌سازی (فاز ۶، Round 1، `04_models_*.ipynb`)**
- **کار:**
  - DT، RF و XGBoost روی ۴۲ ویژگی، برای هر دو کار binary و multi؛
  - برای هر مدل ۴ ترکیب hyperparameter؛
  - انتخاب بهترین ترکیب روی `val` با macro-F1؛
  - class weight برابر total/(k×count) که فقط از `train` محاسبه می‌شود؛
  - یک بار دیگر RF بدون `fwd_init_win_bytes` (۴۱ ویژگی).
- **دلیل:** macro-F1 به همه کلاس‌ها وزن برابر می‌دهد. اگر از accuracy یا weighted-F1 استفاده کنیم، Benign که بزرگ‌ترین کلاس است نتیجه را خوب نشان می‌دهد و ضعف کلاس‌های کوچک دیده نمی‌شود.
- **نتیجه (روی `val`):**

| کار | بهترین مدل | macro-F1 | کمترین Recall | Benign FPR |
|---|---|---|---|---|
| binary، ۴۲ ویژگی | XGBoost (depth 6، 400 درخت) | 0.9575 | 0.913 (Benign) | 8.7% |
| multi، ۴۲ ویژگی | XGBoost (depth 10، 400 درخت) | 0.8452 | 0.498 (HOIC) | 9.5% |
| binary، ۴۱ ویژگی (فقط RF) | RF (100 درخت، depth 20) | 0.9560 | 0.912 (Benign) | 8.8% |
| multi، ۴۱ ویژگی (فقط RF) | RF (100 درخت، depth 20) | 0.8240 | 0.498 (HOIC) | 10.5% |

  همه مدل‌ها و همه تنظیمات تقریباً به یک سقف می‌رسند. فایل‌ها: `reports/val_results_*.csv`، `rf_importance_*.csv` و `dt_rules_*.txt` (در Drive).

**قدم ۷: پیدا کردن علت سقف (`04b_ambiguity_check.ipynb`)**
- **کار:** شمردیم چند ردیف `train` دقیقاً همان مقدار ویژگی را دارند که ردیفی با برچسب دیگر.
- **دلیل:** وقتی همه مدل‌ها با هر تنظیمی به یک عدد می‌رسند، احتمالاً مشکل از داده است نه مدل.
- **نتیجه:**
  - روی ۴۲ ویژگی حدود نیمی از ردیف‌های DDoS_HOIC (0.499)، Brute_Force_SSH (0.499) و Bot (0.501) و ۹.۴٪ از Benign با کلاس‌های دیگر دقیقاً یکسان‌اند. این همان Recall حدود ۰.۵ و FPR حدود ۹٪ است.
  - حذف `fwd_init_win_bytes` هیچ فرقی نمی‌دهد.
  - روی همه ۳۱۶ ویژگی هیچ ردیف مبهمی وجود ندارد.
  - فایل‌ها: `reports/ambiguity_by_class.csv` و `ambiguity_pairs.csv`.

### تغییرات نسبت به برنامه اولیه (پروپوزال)

| تغییر | چرا منطقی است | ریسک |
|---|---|---|
| مدل‌ها اول روی ۴۲ ویژگی طاها، بعد روی مجموعه data-driven، و در فاز ۷ مقایسه | دو روش انتخاب ویژگی مستقیم مقایسه می‌شوند و این خودش یک نتیجه قابل گزارش است | زمان بیشتر. حالا می‌دانیم ۴۲ ویژگی سقف دارد، پس دور دوم باید ویژگی‌هایی را نگه دارد که ردیف‌های مبهم را جدا می‌کنند |
| اضافه شدن «همه ویژگی‌ها» به‌عنوان مجموعه سوم (Experiment B) | نشان می‌دهد انتخاب ویژگی چقدر دقت و زمان را عوض می‌کند | آموزش روی ۳۱۶ ستون کندتر است |
| دو کار binary و multi-class | پروپوزال فقط «تفکیک عادی از مخرب» را گفته بود؛ multi-class نوع حمله را هم می‌گوید | کار و گزارش دو برابر |
| حذف حملات وب و Infiltration (۱۰ کلاس) | تعداد نمونه خیلی کم؛ مقاله مرجع هم حذف کرده | پروپوزال این حمله‌ها را جزو پوشش نام برده بود؛ باید در گزارش توضیح داده شود. یافته‌های EDA اول ادغام آن‌ها در `Web_Attack` را پیشنهاد کرده بود که بعداً تغییر کرد |
| حذف IP، port و timestamp | جلوگیری از نشت داده | `dst_port` شاید اطلاعات مفید داشته باشد (Experiment A، فقط اگر وقت باشد) |
| دانلود از Hugging Face به‌جای Drive و استفاده از Spark 4.0 | داده کامل و بدون خطای کپی؛ سازگاری با Java 21 | وابستگی به در دسترس بودن Hugging Face |
| sentinel `-1e9` به‌جای حذف ردیف‌های ناقص | هیچ ردیفی از دست نمی‌رود و «گمشده بودن» خودش اطلاعات است | فقط برای مدل‌های درختی مناسب است |
| کم کردن Benign به‌همراه class weight، بدون SMOTE | جا شدن در حافظه؛ داده مصنوعی لازم نیست | `train` توزیع واقعی ندارد؛ برای همین `test_natural` جدا شد |
| XGBoost با `weight_col` به‌جای `scale_pos_weight` | یک روش وزن‌دهی برای هر دو کار؛ در binary همان اثر را دارد | در `PROJECT_PLAN.md` هنوز `scale_pos_weight` نوشته شده |
| حذف baseline `GBTClassifier` و استفاده نکردن از `CrossValidator` | کمبود وقت و حافظه | تنظیم hyperparameter محدود است (۴ ترکیب برای هر مدل) |
| آزمایش بدون `fwd_init_win_bytes` | این ستون احتمالاً اثر محیط آزمایشگاه است | در multi-class حذفش 0.015 از macro-F1 کم می‌کند (GoldenEye از F1 1.0 به 0.873) |

### کارهای باقی‌مانده

1. **فاز 4b (طاها):** اجرای `03_features.ipynb` و ساخت `reports/feature_report.csv`. باید چک شود ویژگی‌هایی که ردیف‌های مبهم را جدا می‌کنند در مجموعه نهایی هستند و نشت داده ندارند.
2. **Round 2:** آموزش هر سه مدل روی مجموعه data-driven، برای هر دو کار.
3. **مجموعه «همه ویژگی‌ها»:** آموزش برای Experiment B.
4. **فاز ۷:**
   - ارزیابی روی `test_balanced` و `test_natural` (اولین بار است که test لمس می‌شود)؛
   - confusion matrix، جدول مقایسه، PR-AUC برای binary؛
   - مقایسه با جدول ۶ مقاله. نوت‌بوک ارزیابی هنوز نوشته نشده است.
5. **فاز ۸:** تفسیر مدل‌ها (قوانین DT، نمودار feature importance، ارتباط ویژگی‌ها با رفتار حمله).
6. **فاز ۹:** گزارش، اسلاید، مرتب کردن repo.

---

## بخش ۲: کد ساده‌شده با توضیح کامل

کد اصلی در ۹ نوت‌بوک است. چهار نوت‌بوک مدل‌سازی (`04_models_*`) تقریباً یکی هستند و فقط تنظیمات بالایشان فرق دارد. کد زیر همان منطق را در بخش‌های مرتب می‌آورد. هر بخش در Colab یک نوت‌بوک جدا است، چون هر بخش در یک session جدا اجرا می‌شود؛ بخش ۰ بالای همه آن‌ها می‌آید.

```python
# === Step 0: Shared setup (top of every notebook) ===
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
```

**توضیح:** این بخش بالای هر نوت‌بوک می‌آید. Spark را به اندازه همان runtime تنظیم می‌کند (CPU یا L4)، تا نه حافظه هدر برود و نه خطای کمبود حافظه بگیریم. `load_split` هر split را یک بار از Drive به دیسک محلی Colab کپی می‌کند، چون خواندن مستقیم از Drive کند است. لیست ۴۲ ویژگی فقط یک بار اینجا تعریف شده، تا همه نوت‌بوک‌ها دقیقاً یک لیست را استفاده کنند.

```python
# === Step 1: Download the raw data and verify it (notebooks 01_eda and 02_clean) ===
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
# === Step 2: Exploratory data analysis (notebook 01_eda) ===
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
# === Step 3: Cleaning functions, tested on a 1% sample (notebook 02_clean, Steps 1-5) ===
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
# === Step 4: Clean all 48M rows and checkpoint to Drive (notebook 02_clean, Step 6; L4 runtime) ===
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
# === Step 5: Test sets and the balanced working set (notebook 02_clean, Step 7) ===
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
# === Step 6: Data-driven feature selection, Phase 4b (notebook 03_features; written, not run yet) ===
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

همه این محاسبات فقط روی `train` انجام می‌شود، تا `val` و `test` روی انتخاب ویژگی اثر نگذارند. خروجی یک جدول است که برای هر ستون وضعیت و دلیل را نوشته، به‌همراه دو نمودار. این بخش هنوز اجرا نشده است.

```python
# === Step 7: Modeling, DT -> RF -> XGBoost (one notebook replaces the four 04_models_* copies) ===
TASK = "multi"            # "binary" (Benign vs attack) or "multi" (10 classes)
FEATURE_SET = "domain42"  # "domain42" (Round 1) or "data" (Round 2, from feature_report.csv)
DROP_WIN = True           # True = without fwd_/bwd_init_win_bytes (possible lab artifacts)
MODELS = ["rf"]           # CPU runtime: ["dt", "rf"]; L4 GPU: ["xgb"]
SQRT_WEIGHTS = False      # True = square root of the class weights (softer)

spark, CORES = start_spark()
GPU = shutil.which("nvidia-smi") is not None and subprocess.run(["nvidia-smi"], capture_output=True).returncode == 0
train, val = load_split(spark, "train"), load_split(spark, "val")   # test sets are not touched here

# 7a: feature list and output paths
if FEATURE_SET == "domain42":
    FEATS = list(DOMAIN42)
else:
    feature_report = pd.read_csv(f"{BASE}/reports/feature_report.csv")
    FEATS = feature_report.loc[feature_report["status"] == "kept", "column"].tolist()
if DROP_WIN:   # both TCP initial-window columns are lab-specific values (Phase 4a/4b)
    FEATS = [c for c in FEATS if c not in ("fwd_init_win_bytes", "bwd_init_win_bytes")]
assert not [c for c in FEATS if c not in train.columns]
RUN = f"{FEATURE_SET}{'_nowin' if DROP_WIN else ''}{'_sqrtw' if SQRT_WEIGHTS else ''}"   # each setting combination gets its own files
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

```python
# === Step 8: Why do all models stop at the same score? (notebook 04b_ambiguity_check) ===
# A train row is "ambiguous" when the exact same feature values also appear with another label.
# No model can separate such rows, so their share is a ceiling on recall.
spark, CORES = start_spark()
train = load_split(spark, "train")
NUMERIC = {"int", "bigint", "double", "float", "smallint", "tinyint", "boolean"}
ALL_FEATS = [c for c, t in train.dtypes if t in NUMERIC and c != "is_attack"]
FEATURE_SETS = {"domain42": DOMAIN42,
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
```

**توضیح:** وقتی DT، RF و XGBoost با هر تنظیمی به یک عدد می‌رسند، مشکل احتمالاً از ویژگی‌هاست نه از مدل. این بخش می‌شمارد چند ردیف `train` دقیقاً مثل ردیفی با برچسب دیگر هستند. نتیجه نشان داد با ۴۲ ویژگی نیمی از HOIC، SSH و Bot از کلاس‌های دیگر قابل تشخیص نیستند، ولی با همه ۳۱۶ ویژگی هیچ ردیف مبهمی نیست. پس دور دوم باید ویژگی‌های جداکننده را نگه دارد.

### فهرست تغییرات نسبت به کد اصلی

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

### فهرست باگ‌ها و نشت احتمالی داده (اصلاح نشده‌اند)

1. **باگ، سلول Diagnostic در `04_models_*`:**
   - از `xgb.transform` استفاده می‌کند. وقتی `MODELS` شامل `"xgb"` نباشد، `NameError` می‌دهد (در اجرای RF-only همین اتفاق افتاد).
   - در multi-class، `prediction` (شماره کلاس) را با `is_attack` (۰/۱) مقایسه می‌کند. این مقایسه معنی ندارد.
   - روی نتایج ذخیره‌شده اثری ندارد.
2. **باگ، `SQRT_WEIGHTS` در نام اجرا نیست:**
   - `RUN` فقط از `FEATURE_SET` و `DROP_WIN` ساخته می‌شود.
   - اگر با `SQRT_WEIGHTS=True` اجرا شود، مدل روی همان مسیر `OUT` مدل قبلی ذخیره می‌شود.
   - در CSV، `drop_duplicates(["model", "params"], keep="last")` ردیف وزن عادی را با ردیف وزن جذری جایگزین می‌کند، چون params یکی است.
   - نتیجه: نتایج قبلی بی‌صدا پاک می‌شوند. هنوز اجرا نشده، پس داده‌ای از دست نرفته است.
   - **اصلاح شد (۱۲ دسامبر):** `_sqrtw` به نام اجرا اضافه شد، پس اجرای وزن جذری فایل و پوشه جدا دارد (مثلاً `val_results_domain42_nowin_sqrtw_multi.csv`). نام اجراهای قبلی تغییری نکرده است.
3. **نشت احتمالی، باید بررسی شود:**
   - روی همه ۳۱۶ ویژگی هیچ ردیف مبهمی نیست، ولی روی ۴۲ ویژگی نیمی از HOIC، SSH و Bot مبهم‌اند.
   - اگر ستونی که این ردیف‌ها را جدا می‌کند به زمان ضبط یا شناسه وابسته باشد (نه به رفتار حمله)، نتایج Round 2 و «همه ویژگی‌ها» بیش از حد خوب خواهند بود.
   - [نامشخص – باید بررسی شود] کدام ستون‌ها این ردیف‌ها را جدا می‌کنند.
4. **ریسک ارزیابی، بررسی نشده:**
   - حذف تکراری روی همه ۳۱۸ ستون انجام شد. پس روی زیرمجموعه ۴۲ ویژگی، ردیف‌های یکسان در train و val/test زیادند.
   - این نشت به معنی دقیق نیست (ردیف‌ها در ستون‌های دیگر فرق دارند)، ولی ممکن است عدد کلاس‌های تکراری مثل FTP و LOIC را بالا نشان دهد.
   - [نامشخص – باید بررسی شود] سهم این ردیف‌ها در `test_balanced`.
5. **جزئی:** EDA و چک sentinel روی کل داده (شامل ردیف‌های بعدی test) انجام شد. هیچ پارامتری که مدل یاد بگیرد از آن ساخته نشد (فقط تصمیم حذف `protocol` و انتخاب `-1e9`)، پس اثرش بسیار کم است. در گزارش یک خط کافی است.
6. **جزئی، `03_features`:** در فیلتر همبستگی، ستونی که در یک جفت «نگه داشته» شده ممکن است در جفت بعدی حذف شود. در آن صورت ستونی که به‌خاطرش حذف شده بود هم دیگر نماینده‌ای ندارد. اثرش [نامشخص – باید بررسی شود] بعد از اجرا.
7. **ناهماهنگی مستندات (باگ نیست):**
   - `PROJECT_PLAN.md` برای XGBoost binary `scale_pos_weight` و برای تنظیم `TrainValidationSplit` را می‌گوید. کد `weight_col` و یک حلقه دستی روی `val` دارد که همان ایده است.
   - متن یافته‌های `01_eda` هنوز ادغام حملات وب در `Web_Attack` را پیشنهاد می‌کند، در حالی که بعداً حذف شدند.

---

## بخش ۳: نقشه راه به‌روز

### جدول فازها (برنامه‌ریزی از ۲۹ دسامبر به عقب)

| فاز | وضعیت | خروجی | مسئول | تاریخ هدف |
|---|---|---|---|---|
| 0: آماده‌سازی محیط | انجام شده | Colab + Spark 4.0، repo در GitHub | Iman | ۲۸ نوامبر |
| 1: دریافت داده | انجام شده | دانلود از Hugging Face و چک ۴۸,۱۸۲,۷۸۲ ردیف | Iman | ۲۸ نوامبر |
| 2: EDA | انجام شده | `01_eda.ipynb`، ۴ CSV، ۸ نمودار | Taha (اجرای اول: Iman) | ۲ دسامبر |
| 3: پاک‌سازی | انجام شده | `processed/clean` (۴۴.۳M ردیف، ۳۱۸ ستون) | Iman | ۹ دسامبر |
| 5: تقسیم و عدم توازن | انجام شده | `processed/splits`، `split_summary.csv` | Iman | ۹ دسامبر |
| 4a: ویژگی حوزه‌ای | انجام شده | ۴۲ ویژگی، سند 4a | Taha | ۱۰ دسامبر |
| 6، Round 1 | انجام شده | `val_results_domain42*`، مدل‌ها در Drive | Both | ۱۲ دسامبر |
| بررسی سقف (ابهام) | انجام شده | `ambiguity_*.csv` | Iman | ۱۲ دسامبر |
| 4b: ویژگی data-driven | در حال انجام (کد آماده، اجرا نشده) | `feature_report.csv`، ۲ نمودار | Taha | ۱۶ دسامبر |
| 6، Round 2 + «همه ویژگی‌ها» | باقی‌مانده | `val_results_data*`، `val_results_all*` | Both (Iman: binary، Taha: multi) | ۲۰ دسامبر |
| 7: ارزیابی و مقایسه | باقی‌مانده | نوت‌بوک ارزیابی، جدول مقایسه، confusion matrix، PR-AUC | Iman | ۲۳ دسامبر |
| 8: تفسیر | باقی‌مانده | قوانین DT، نمودار importance | Taha | ۲۳ دسامبر |
| توقف کد (code freeze) | باقی‌مانده | repo تمیز و قابل اجرا | Both | ۲۴ دسامبر |
| 9: گزارش | باقی‌مانده | گزارش نهایی | Both | ۲۷ دسامبر |
| 9: اسلاید و تمرین ارائه | باقی‌مانده | اسلایدها، یک تمرین کامل | Both | ۲۸ دسامبر |
| تحویل و ارائه | باقی‌مانده | ارسال نهایی | Both | ۲۹ دسامبر |

### خروجی‌های نهایی (آنچه تحویل می‌دهیم)

1. **مدل‌های آموزش‌دیده** در Drive (`models/<run>/<task>/`): DT، RF و XGBoost برای binary و multi، روی سه مجموعه ویژگی (domain42، data-driven، all)، به‌همراه `label_indexer`.
2. **جدول مقایسه مجموعه ویژگی‌ها:** domain42 در برابر data-driven در برابر all. برای هر مدل: macro-F1، کمترین Recall، Benign FPR، زمان آموزش و تعداد ویژگی.
3. **معیارهای هر مدل** روی `test_balanced` و `test_natural`: Precision، Recall و F1 هر کلاس، macro-F1، weighted-F1، FPR، و برای binary ROC-AUC و PR-AUC.
4. **Confusion matrix** (نرمال‌شده در هر سطر) برای بهترین مدل binary و بهترین مدل multi.
5. **نمودارهای feature importance:** RF و XGBoost، `feature_importance.png` و `feature_attack_heatmap.png`.
6. **نتیجه آزمایش ابهام** و آزمایش `fwd_init_win_bytes`.
7. **مقایسه F1 هر کلاس با جدول ۶ مقاله.**
8. **گزارش نهایی** و **اسلایدهای ارائه**.
9. **repo تمیز در GitHub** (`IMMAN99/ml-nids`) با README و نوت‌بوک‌های قابل اجرا.

### جدول نتایج مورد انتظار

برای هر ترکیب مدل × مجموعه ویژگی، روی هر دو مجموعه test:

| مدل | مجموعه ویژگی | Precision هر کلاس | Recall هر کلاس | F1 هر کلاس | macro-F1 | FPR (Benign) | PR-AUC |
|---|---|---|---|---|---|---|---|
| Decision Tree | domain42 / data-driven / all | ✓ | ✓ | ✓ | ✓ | ✓ | binary: ✓ |
| Random Forest | domain42 / data-driven / all | ✓ | ✓ | ✓ | ✓ | ✓ | binary: ✓ |
| XGBoost | domain42 / data-driven / all | ✓ | ✓ | ✓ | ✓ | ✓ | binary: ✓ |

- PR-AUC در برنامه فقط برای binary آمده است. برای multi-class (one-vs-rest) [نامشخص – باید بررسی شود] که محاسبه شود یا نه.
- برای «all»، مدل‌ها هنوز آموزش داده نشده‌اند. زمان اجرای XGBoost روی ۳۱۶ ستون [نامشخص – باید بررسی شود].

**چرا Recall و FPR از همه مهم‌ترند:**
- **Recall هر کلاس حمله:** یعنی چند درصد از حمله‌ها واقعاً پیدا می‌شوند. حمله‌ای که دیده نشود (False Negative) یعنی نفوذ موفق بدون هشدار، و این گران‌ترین خطا در امنیت است. «کمترین Recall» نشان می‌دهد ضعیف‌ترین نقطه سیستم کجاست؛ در Round 1 این نقطه HOIC و SSH با حدود ۰.۵ بود.
- **FPR:** یعنی چند درصد ترافیک عادی اشتباهی حمله اعلام می‌شود. در شبکه واقعی حدود ۸۹٪ ترافیک عادی است، پس حتی FPR برابر ۹٪ یعنی هزاران هشدار کاذب در ساعت. تیم امنیت در این حالت هشدارها را نادیده می‌گیرد (alert fatigue). برای همین FPR روی `test_natural` اندازه‌گیری می‌شود، که توزیع واقعی دارد.
- **macro-F1:** خلاصه همه کلاس‌ها با وزن برابر است. accuracy در داده نامتوازن گمراه‌کننده است: مدلی که همه چیز را Benign بگوید روی `test_natural` حدود ۸۹٪ accuracy می‌گیرد.

### سه ریسک اصلی تا ددلاین

| ریسک | راه کاهش |
|---|---|
| ۱. فاز 4b دیر تمام شود یا ویژگی‌های جداکننده ردیف‌های مبهم را نداشته باشد؛ در این صورت Round 2 همان سقف Round 1 را می‌دهد | ۱۶ دسامبر ددلاین سخت است. در گزارش 4b چک شود سهم ردیف‌های مبهم با مجموعه جدید (با `04b`) نزدیک صفر است. اگر نبود، ستون‌های جداکننده دستی به مجموعه اضافه شوند |
| ۲. ستون‌های جداکننده نشت داده باشند (وابسته به زمان یا شناسه)، و نتایج Round 2 و «all» غیرواقعی خوب شوند | قبل از Round 2، ۵ ستون مهم‌تر جداکننده بررسی شوند و توضیح داده شود که رفتار حمله را نشان می‌دهند یا محیط ضبط را. ستون مشکوک مثل `fwd_init_win_bytes` با و بدون آن گزارش شود |
| ۳. کمبود زمان و منابع Colab (قطع session، تمام شدن compute unit، اجرای کند «all» با ۳۱۶ ستون) | هر مدل در همان سلول در Drive ذخیره می‌شود (این الان هم انجام می‌شود). اجرای «all» فقط با RF و XGBoost روی L4 و در شب انجام شود. ۲۴ دسامبر کد متوقف شود و ۲۵ تا ۲۸ دسامبر فقط گزارش و اسلاید |
