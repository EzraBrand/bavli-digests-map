"""Four layers of the Bavli from out/bavli_segments.csv: in the Rif and in Ein Yaakov, in one only, in neither.

Only the 25 tractates that the Rif covers (Halakhot Ketanot counts as Menachot). A segment is "in" a digest at
its grade "in" (align.py, GRADE). Shares are by words (Aramaic words of the segment).
Also: how often the segments of each layer open with a formula of the Talmud's dialectic or of a ruling.

Output: out/layers_by_tractate.csv, out/layer_markers.csv, out/summary.md (printed too)
Run: py -3.13 -I scripts\\summarize.py
"""
import re
import sys
from pathlib import Path

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parent))
from align import NIKUD, OUT, SEF, TAG, load  # noqa: E402

def md(df):
    cols = [df.index.name or ""] + [str(c) for c in df.columns]
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for i, row in df.iterrows():
        out.append("| " + " | ".join([str(i)] + [f"{int(v):,}" if c == "words" else str(v) for c, v in row.items()]) + " |")
    return "\n".join(out)


s = pd.read_csv(OUT / "bavli_segments.csv", encoding="utf-8-sig")
r = s[s.rif_tractate == "yes"].copy()
R, E = r.rif_grade == "in", r.ey_grade == "in"
r["layer"] = "neither"
r.loc[R & E, "layer"] = "both"
r.loc[R & ~E, "layer"] = "Rif only"
r.loc[~R & E, "layer"] = "Ein Yaakov only"
ORDER = ["Rif only", "Ein Yaakov only", "both", "neither"]

tot = r.groupby("layer")["words"].sum().reindex(ORDER)
pr, pe = (r.words * R).sum() / r.words.sum(), (r.words * E).sum() / r.words.sum()
lines = ["# Rif and Ein Yaakov: four layers of the Bavli", "",
         f"25 tractates with a Rif; {len(r):,} segments, {r.words.sum():,} words.", "",
         "| layer | words | share | segments |", "|---|---:|---:|---:|"]
for k in ORDER:
    lines.append(f"| {k} | {tot[k]:,} | {tot[k] / tot.sum():.1%} | {(r.layer == k).sum():,} |")
lines += ["", f"In the Rif: {pr:.1%} of the words; in Ein Yaakov: {pe:.1%}. If the two choices were independent, "
          f"'both' would be {pr * pe:.1%}; it is {tot['both'] / tot.sum():.1%}.",
          f"Rif 'partial' (one phrase or a paraphrase): {(r.words * (r.rif_grade == 'partial')).sum() / r.words.sum():.1%} "
          f"more of the words.",
          f"Rosh 'in': {(r.words * (r.rosh_grade == 'in')).sum() / r.words.sum():.1%}; of the Rif's words, the Rosh also "
          f"has {(r.words * R * (r.rosh_grade == 'in')).sum() / (r.words * R).sum():.1%}."]

t = r.pivot_table(index="tractate", columns="layer", values="words", aggfunc="sum", fill_value=0).reindex(columns=ORDER, fill_value=0)
words = t.sum(axis=1)
t = (t.div(words, axis=0) * 100).round(1)
t.insert(0, "words", words.astype(int))
t["Rif partial"] = (r.assign(w=r.words * (r.rif_grade == "partial")).groupby("tractate").w.sum() / words * 100).round(1)
t = t.sort_values("Rif only", ascending=False)
t.to_csv(OUT / "layers_by_tractate.csv", encoding="utf-8-sig")
lines += ["", "## By tractate (% of words)", "", md(t)]

# opening formulas: dialectic (question, objection, refutation, alternatives) against rulings
MARK = {
    "objection (מיתיבי / איתיביה / והתניא / והא)": r"^(מיתיבי|איתיביה|איתיבי|והתניא|והתנן|והא )",
    "question (איבעיא להו / בעי / מאי / למה לי)": r"^(איבעיא להו|בעי |מאי |למה לי|היכי דמי)",
    "refutation (תיובתא / קשיא)": r"(תיובתא|קשיא)\W*$",
    "alternative (אלא / ואיבעית אימא / לא קשיא)": r"^(אלא |ואיבעית אימא|ואי בעית אימא|לא קשיא)",
    "ruling (הלכה / והלכתא / אמר רב ... הלכה)": r"(הלכה|הלכתא)",
    "baraita (תנו רבנן / תניא)": r"^(תנו רבנן|תניא|דתניא)",
    "mishnah (מתני׳)": r"^מתני",
    "verse (שנאמר / דכתיב / ״…״)": r"(שנאמר|דכתיב|שנא׳)",
}
txt = {}
for tr in r.tractate.unique():
    he = load(SEF / "Bavli" / f"{tr}.json")
    for ai, a in enumerate(he):
        for si, seg in enumerate(a or []):
            txt[f"{tr} {ai // 2 + 1}{'ab'[ai % 2]}:{si + 1}"] = re.sub(r"\s+", " ", NIKUD.sub("", TAG.sub("", seg))).strip()
r["text"] = r.ref.map(txt).fillna("")
rows = []
for name, pat in MARK.items():
    hit = r.text.str.contains(pat.replace("(", "(?:"), regex=True)
    rows.append({"marker": name, **{k: round(hit[r.layer == k].mean() * 100, 1) for k in ORDER}})
m = pd.DataFrame(rows).set_index("marker")
m.to_csv(OUT / "layer_markers.csv", encoding="utf-8-sig")
lines += ["", "## Share of segments with each formula (%)", "", md(m)]
out = "\n".join(lines)
(OUT / "summary.md").write_text(out + "\n", encoding="utf-8")
print(out)
