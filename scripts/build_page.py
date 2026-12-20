"""Browse page of the digests map: docs/index.html + docs/data/<tractate>.js (loaded by <script>, so the page
works from file:// with no server).

Each tractate file holds its Bavli segments (text without points, layer, coverages, passage refs) and the texts of
the Rif and Ein Yaakov passages that its segments point to.
Run after align.py and summarize.py:  py -3.13 -I scripts\\build_page.py
"""
import json
import sys
from pathlib import Path

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parent))
from align import SEF, ey_passages, load, plain, rif_passages, rosh_passages  # noqa: E402

HERE = Path(__file__).resolve().parent.parent
SITE = HERE / "docs"
(SITE / "data").mkdir(parents=True, exist_ok=True)

s = pd.read_csv(HERE / "out" / "bavli_segments.csv", encoding="utf-8-sig", keep_default_na=False)
summary_md = (HERE / "out" / "summary.md").read_text(encoding="utf-8")


def layer(r):
    if r["rif_tractate"] != "yes":
        return "norif"
    R, E = r["rif_grade"] == "in", r["ey_grade"] == "in"
    return "both" if R and E else "rif" if R else "ey" if E else ("partial" if r["rif_grade"] == "partial" else "neither")


s["layer"] = s.apply(layer, axis=1)
texts = {}
for d, ps in (("rif", rif_passages()), ("ey", ey_passages()), ("rosh", rosh_passages())):
    for tr, lst in ps.items():
        for ref, t in lst:
            texts[ref] = plain(t) if d != "rif" else plain(t).replace("*", "")

index = []
for tr in sorted(s.tractate.unique()):
    he = load(SEF / "Bavli" / f"{tr}.json")
    d = s[s.tractate == tr]
    segs, need = [], set()
    for _, r in d.iterrows():
        ai = (int(r.amud[:-1]) - 1) * 2 + (r.amud[-1] == "b")
        txt = plain(he[ai][int(r.seg) - 1])
        segs.append([r.amud, int(r.seg), int(r.words), r.layer,
                     r.rif_cov, r.ey_cov, r.rosh_cov, r.rif_ref, r.ey_ref, r.rosh_ref, r.rif_grade, txt])
        need.update(x for x in (r.rif_ref, r.ey_ref, r.rosh_ref) if x)
    payload = {"tractate": tr, "rif": bool((d.rif_tractate == "yes").any()), "segs": segs,
               "passages": {k: texts.get(k, "") for k in sorted(need)}}
    fn = tr.replace(" ", "_")
    (SITE / "data" / f"{fn}.js").write_text(
        f"window.RIFMAP=window.RIFMAP||{{}};window.RIFMAP[{json.dumps(tr)}]=" + json.dumps(payload, ensure_ascii=False)
        + ";\n", encoding="utf-8")
    w = d.groupby("layer").words.sum()
    index.append({"tractate": tr, "file": fn, "rif": payload["rif"], "words": int(d.words.sum()),
                  "layers": {k: int(v) for k, v in w.items()}})
    print(f"{tr}: {len(segs)} segments", flush=True)

page = (HERE / "scripts" / "page_template.html").read_text(encoding="utf-8")
page = page.replace("/*INDEX*/[]", json.dumps(index, ensure_ascii=False)).replace(
    "/*SUMMARY*/\"\"", json.dumps(summary_md, ensure_ascii=False))
(SITE / "index.html").write_text(page, encoding="utf-8")
print("wrote", SITE / "index.html")
