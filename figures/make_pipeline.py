"""Draw the ML-NIDS pipeline diagram (figures/pipeline.svg and figures/pipeline.png)."""
import cairosvg
from xml.sax.saxutils import escape

W, H = 1400, 2060
C = {  # fill, stroke
    "data": ("#E3EEFB", "#2F6FB5"), "prep": ("#E2F3F0", "#23857A"), "feat": ("#E2F3F0", "#23857A"),
    "check": ("#F1E9F7", "#7A4A9E"), "eval": ("#F1E9F7", "#7A4A9E"), "result": ("#E5F4E3", "#3C8A35"),
    "future": ("#F4F4F4", "#9A9A9A"), "leak": ("#FBEAEA", "#B83232"), "test": ("#FFF6E5", "#B7791F"),
}
out = []


def box(x, y, w, h, kind, title, lines=(), bold=False, dashed=False, size=15, tsize=19):
    fill, stroke = C[kind]
    dash = ' stroke-dasharray="8 6"' if dashed else ""
    sw = 3.5 if bold else 2
    out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{dash}/>')
    out.append(f'<text x="{x + 18}" y="{y + 30}" font-size="{tsize}" font-weight="bold" fill="#1F2933">{escape(title)}</text>')
    for i, line in enumerate(lines):
        out.append(f'<text x="{x + 18}" y="{y + 58 + i * 22}" font-size="{size}" fill="#334155">{escape(line)}</text>')


def arrow(points, color="#334155", dashed=False, label=None, lx=0, ly=0):
    d = "M " + " L ".join(f"{px} {py}" for px, py in points)
    dash = ' stroke-dasharray="9 7"' if dashed else ""
    mk = {"#334155": "a", "#7A4A9E": "p", "#B7791F": "o", "#B83232": "r"}[color]
    out.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="2.5"{dash} marker-end="url(#{mk})"/>')
    if label:
        out.append(f'<text x="{lx}" y="{ly}" font-size="14" fill="{color}" font-style="italic">{escape(label)}</text>')


# title and legend
out.append('<text x="60" y="58" font-size="30" font-weight="bold" fill="#1F2933">ML-NIDS pipeline</text>')
out.append('<text x="60" y="88" font-size="16" fill="#52606D">BCCC-CSE-CIC-IDS2018 · PySpark 4.0 MLlib + XGBoost on Google Colab</text>')
lg = [("#334155", False, "data flow"), ("#7A4A9E", True, "diagnosis feeds back"), ("#B7791F", True, "test sets held out until evaluation"), ("#B83232", True, "leak fix (v2)")]
for i, (col, dsh, txt) in enumerate(lg):
    y = 40 + i * 26
    arrow([(900, y), (950, y)], col, dsh)
    out.append(f'<text x="962" y="{y + 5}" font-size="15" fill="#334155">{txt}</text>')

X, BW = 260, 520  # main column
box(X, 120, BW, 82, "data", "Hugging Face Parquet", ["48,182,782 flows · 323 columns · 14 labels"])
box(X, 242, BW, 82, "prep", "1 · Ingestion", ["PySpark 4.0; row count checked against file footers"])
box(X, 364, BW, 104, "prep", "2 · EDA", ["severe class imbalance (~89% Benign)", "18 numeric columns stored as text · incomplete handshakes"])
box(X, 508, BW, 222, "prep", "3 · Cleaning → 44.3M flows, 318 columns", [
    "44,302,493 flows remain:",
    "drop ID columns: flow_id, timestamp, IPs, ports (leakage)",
    "exclude 4 classes under 1,000 flows (879 rows) → 10 classes",
    "incomplete_handshake flag, then text → numbers",
    "missing / NaN / inf → -1e9",
    "drop protocol (100% TCP) · remove 3,879,410 duplicates",
])
box(X, 770, BW, 150, "prep", "4 · Split", [
    "test_natural: 5%, real mix (2,213,358 flows)",
    "working set: Benign 1.5M, HOIC / HULK 300k",
    "split 70 / 15 / 15:",
    "train 2,200,939 · val 471,219 · test_balanced 471,686",
])
box(860, 793, 440, 104, "test", "Test sets", ["test_balanced · test_natural", "not read until step 6"], dashed=True)

# feature sets
out.append(f'<rect x="60" y="962" width="740" height="196" rx="14" fill="#F7FBFA" stroke="#23857A" stroke-width="2"/>')
out.append('<text x="80" y="992" font-size="19" font-weight="bold" fill="#1F2933">Feature sets (chosen on train only)</text>')
box(80, 1008, 200, 132, "feat", "Domain 42", ["Round 1: 42 columns", "chosen per attack", "from domain knowledge"], size=14, tsize=17)
box(320, 1008, 210, 132, "feat", "Domain 50", ["Round 2: domain 42", "+ 8 columns that split", "the confused classes"], size=14, tsize=17)
box(570, 1008, 215, 132, "feat", "Leak-safe 46", ["Round 3 (main):", "domain 50 minus 4", "time-gap columns"], bold=True, size=14, tsize=17)
arrow([(282, 1074), (316, 1074)])
arrow([(532, 1074), (566, 1074)])

box(X, 1200, BW, 130, "prep", "5 · Training and tuning", [
    "StringIndexer · class weights from train",
    "Decision Tree · Random Forest · XGBoost (L4 GPU)",
    "best settings picked on val by macro-F1",
])
box(860, 1180, 440, 190, "check", "Ambiguity check", [
    "Round 1 hit a ceiling (macro-F1 0.957 / 0.845):",
    "16.5% of train rows identical to another class",
    "→ add 8 columns; domain 50: 0%",
    "leak-safe 46: SlowHTTP / FTP ~100%,",
    "Bot / HOIC / SSH ~50% → multi ceiling",
])
box(860, 1400, 440, 104, "check", "Overlap check", ["test rows whose features appear in train:", "domain 50: ~0% · leak-safe 46: 36% / 32%"])
box(X, 1380, BW, 150, "eval", "6 · Evaluation on both test sets", [
    "macro-F1 · Benign false-alarm rate · PR-AUC",
    "per-class precision / recall · confusion matrices",
    "comparison with Shafi et al. 2025, Table 6",
])
box(X, 1570, BW, 128, "result", "Main model: XGBoost on leak-safe 46", [
    "binary macro-F1 0.9993 / 0.9987  (balanced / natural)",
    "multi macro-F1 0.8263 / 0.8068",
    "(leaky domain 50: multi 0.9926 / 0.9315)",
], bold=True)
box(X, 1738, BW, 114, "prep", "7 · Interpretation", ["Decision Tree rules · feature importance per attack",
    "found Unix capture dates in tree thresholds"])
box(860, 1820, 440, 196, "leak", "Leak check (v2)", [
    "18 time-gap columns hold the row's",
    "capture time when no gap exists;",
    "attacks ran on separate days → label leak",
    "drop them (4 were in domain 50)",
    "day test: 0.35 → 0.20 (chance 0.10)",
])
box(860, 1570, 440, 160, "future", "Future work (not built)", [
    "model registry and deployment",
    "real-time inference on live traffic",
    "test on a second network",
    "    (window / header columns may be lab-specific)",
], dashed=True)

# main flow arrows
cx = X + BW // 2
for y1, y2 in [(202, 242), (324, 364), (468, 508), (730, 770), (920, 962), (1158, 1200), (1330, 1380), (1530, 1570), (1698, 1738)]:
    arrow([(cx, y1), (cx, y2 - 4)])
# test sets held out
arrow([(X + BW, 845), (856, 845)], "#B7791F", True)
arrow([(1300, 845), (1340, 845), (1340, 1510), (X + BW + 4, 1510)], "#B7791F", True)
# diagnosis loop: training -> ambiguity check -> new feature set
arrow([(X + BW, 1265), (856, 1265)], "#7A4A9E", True)
arrow([(1080, 1180), (1080, 1060), (804, 1060)], "#7A4A9E", True, "add separating columns", 870, 1052)
# evaluation -> overlap check
arrow([(X + BW, 1442), (856, 1442)], "#7A4A9E", True)
# leak found in interpretation -> leak check -> leak-safe feature set
arrow([(X + BW, 1795), (830, 1795), (830, 1900), (856, 1900)], "#B83232", True)
arrow([(1300, 1918), (1370, 1918), (1370, 1120), (789, 1120)], "#B83232", True, "drop date columns", 1150, 1112)

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="DejaVu Sans, Arial, sans-serif">'
       '<defs>' + "".join(
           f'<marker id="{k}" markerUnits="userSpaceOnUse" markerWidth="12" markerHeight="12" refX="10" refY="6" orient="auto"><path d="M0,0 L12,6 L0,12 z" fill="{c}"/></marker>'
           for k, c in [("a", "#334155"), ("p", "#7A4A9E"), ("o", "#B7791F"), ("r", "#B83232")]) +
       f'</defs><rect width="{W}" height="{H}" fill="white"/>' + "".join(out) + "</svg>")
open("figures/pipeline.svg", "w").write(svg)
cairosvg.svg2png(bytestring=svg.encode(), write_to="figures/pipeline.png", output_width=W * 2)
print("ok")
