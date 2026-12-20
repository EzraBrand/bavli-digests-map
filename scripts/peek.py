"""Print sample Bavli segments in a coverage band with the best-sharing Rif passage (for hand checks).
py -3.13 -I scripts/peek.py LO HI [N] [SEED] [DIGEST]"""
import sys, pandas as pd
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, __import__("os").path.dirname(__file__))
from align import plain, SEF, load, rif_passages, skel_words, grams
lo, hi = float(sys.argv[1]), float(sys.argv[2])
n = int(sys.argv[3]) if len(sys.argv) > 3 else 6
seed = int(sys.argv[4]) if len(sys.argv) > 4 else 1
s = pd.read_csv("out/bavli_segments.csv", encoding="utf-8-sig")
rif = rif_passages()
bav = {}
def btext(tr, a, seg):
    ai = (int(a[:-1]) - 1) * 2 + (a[-1] == "b")
    if tr not in bav:
        bav[tr] = load(SEF / "Bavli" / f"{tr}.json")
    return plain(bav[tr][ai][seg - 1])
r = s[(s.rif_tractate == "yes") & (s.words >= 20) & (s.rif_cov >= lo) & (s.rif_cov < hi)].sample(n, random_state=seed)
for _, x in r.iterrows():
    bt = btext(x.tractate, x.amud, x.seg)
    g = set(grams(skel_words(bt)))
    ref, t = max(rif[x.tractate], key=lambda p: len(g & set(grams(skel_words(p[1])))))
    ws = skel_words(t); pw = plain(t).split()
    print(f"=== {x.ref} cov={x.rif_cov} words={x.words} ey={x.ey_cov} -> {ref}")
    print("BAVLI:", bt[:300])
    rg = grams(ws)
    hit = [i for i, x in enumerate(rg) if x in g]
    a, b = (max(hit[0] - 5, 0), min(hit[-1] + 9, len(ws))) if hit else (0, 40)
    print("RIF  :", " ".join(ws[a:b])[:420], f"[skeleton, {len(hit)} shared 4-grams]")
    print()
