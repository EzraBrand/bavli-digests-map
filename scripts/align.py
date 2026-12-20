"""Align three medieval digests of the Bavli to its segments: the Rif, Ein Yaakov and the Rosh.

Method (the same as the Ein Yaakov map, github.com/EzraBrand/ein-yaakov-bavli-map):
consonant-skeleton word 4-grams. For each Bavli segment (Sefaria, William Davidson Aramaic; the segments of
Koren/Steinsaltz and Bekiut), coverage = share of its 4-grams that occur in the digest's text for the same
tractate. A segment with coverage >= TH is assigned to the digest passage that shares the most 4-grams.

Also: 'cov_any' = coverage by the whole digest (all tractates), which catches text that the digest moved to
another tractate (the Rif's Halakhot Ketanot, Ein Yaakov's parallels).

Output (out/):
  bavli_segments.csv   one row per Bavli segment: words, coverage by each digest, the assigned passage, layer
  rif_passages.csv     one row per Rif comment: its Bavli ranges, its own (daf) marks, and whether they agree
Run: py -3.13 -I scripts\\align.py
"""
import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).resolve().parent.parent
SEF = HERE.parent / "corpora" / "sefaria"
OUT = HERE / "out"
OUT.mkdir(exist_ok=True)
N = 4
TH = 0.12  # lowest coverage at which a segment gets a passage (grade "partial")
# grades, set by hand checks of samples (20-Dec-2026): the Rif and the Rosh shorten and paraphrase, so their
# coverage is graded; Ein Yaakov copies whole blocks, so its coverage is bimodal (as in the Ein Yaakov map)
GRADE = {"rif": (0.3, 0.12), "rosh": (0.3, 0.12), "ey": (0.4, 0.15)}

FINALS = str.maketrans("ךםןףץ", "כמנפצ")
INLINE = re.compile(r"</?(?:b|i|big|small|strong|em|span|sup)\b[^>]*>")
TAG = re.compile(r"<[^>]+>")
NIKUD = re.compile(r"[\u0591-\u05C7]")
MAQAF = re.compile("[\u05BE\\-]")
PAREN = re.compile(r"\([^)]*\)")
DAFMARK = re.compile(r"\(דף ([א-ת\"'׳״]{1,5})([.:])\)")
ABBR = {"א\"ל": "אמר ליה", "א\"ר": "אמר רבי", "ת\"ר": "תנו רבנן", "ת\"ש": "תא שמע", "מ\"ט": "מאי טעמא",
        "הקב\"ה": "הקדוש ברוך הוא", "ר'": "רבי", "רשב\"י": "רבי שמעון בן יוחאי", "ריב\"ל": "רבי יהושע בן לוי",
        "רשב\"ג": "רבן שמעון בן גמליאל", "אע\"פ": "אף על פי", "א\"כ": "אם כן", "וכו'": "", "וגו'": "",
        "ע\"ז": "עבודה זרה", "ק\"ו": "קל וחומר", "כ\"ש": "כל שכן", "א\"צ": "אין צריך", "ה\"ז": "הרי זה",
        "ע\"י": "על ידי", "ב\"ה": "בית הלל", "ב\"ש": "בית שמאי", "ת\"ח": "תלמיד חכם", "ת\"ל": "תלמוד לומר",
        "ד\"א": "דבר אחר", "ר\"ל": "ריש לקיש", "ריב\"ז": "רבן יוחנן בן זכאי", "בר\"ה": "בראש השנה",
        "ר\"י": "רבי יוחנן", "ר\"ש": "רבי שמעון", "ר\"מ": "רבי מאיר", "ר\"א": "רבי אליעזר", "ר\"ע": "רבי עקיבא",
        "ש\"מ": "שמע מינה", "מ\"ש": "מאי שנא", "ה\"מ": "הני מילי", "ה\"נ": "הכי נמי", "אי\"ה": "",
        "ק\"ש": "קריאת שמע", "י\"ט": "יום טוב", "ר\"ה": "ראש השנה", "יוה\"כ": "יום הכפורים"}
ABBR_RE = re.compile(r"(?<![א-ת])(" + "|".join(re.escape(k).replace('\\"', "[\"״]").replace("'", "['׳]")
                                               for k in sorted(ABBR, key=len, reverse=True)) + r")(?![א-ת])")
GEMATRIA = dict(zip("אבגדהוזחטיכלמנסעפצקרשת", [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 20, 30, 40, 50, 60, 70, 80, 90,
                                                100, 200, 300, 400]))


def _expand(m):
    return ABBR.get(m.group(0).replace("״", '"').replace("׳", "'"), m.group(0))


def skel_words(s):
    s = INLINE.sub("", s)
    s = TAG.sub(" ", s)
    s = MAQAF.sub(" ", s)
    s = NIKUD.sub("", s)
    s = PAREN.sub(" ", s)
    s = re.sub(r"\[([^\]]*)\]", r"\1", s)
    s = ABBR_RE.sub(_expand, s)
    s = re.sub(r"[^א-ת\s]", " ", s).translate(FINALS)
    out = []
    for w in s.split():
        k = re.sub(r"(?<=.)[ויא]", "", w)
        if k:
            out.append(k)
    return out


def plain(s):
    return re.sub(r"\s+", " ", NIKUD.sub("", TAG.sub(" ", INLINE.sub("", s)))).strip()


def grams(ws):
    return [" ".join(ws[i:i + N]) for i in range(len(ws) - N + 1)]


def flat(x):
    if isinstance(x, str):
        yield x
    elif isinstance(x, list):
        for y in x:
            yield from flat(y)


def amud(ai):
    return f"{ai // 2 + 1}{'ab'[ai % 2]}"


def gval(tok):
    tok = re.sub("[\"'׳״]", "", tok)
    if not tok or any(c not in GEMATRIA for c in tok):
        return None
    return sum(GEMATRIA[c] for c in tok)


# ---- the texts -------------------------------------------------------------------------------------------
BAVLI = sorted(p.stem for p in (SEF / "Bavli").glob("*.json"))
RIF_NAMES = {"Ta'anit": "Taanit", "Halakhot Ketanot (Menachot)": "Menachot"}
EY_NAMES = {"Eiruvin": "Eruvin", "Pesakhim": "Pesachim", "Khagigah": "Chagigah", "Ketubbot": "Ketubot",
            "Zevakhim": "Zevachim", "Menakhot": "Menachot", "Khullin": "Chullin"}


def load(p):
    return json.load(open(p, encoding="utf-8"))["text"]


def rif_passages():
    """{bavli tractate: [(ref, text)]}; ref = 'Rif <title> <rif daf>:<comment>' (Sefaria's Rif pagination)."""
    out = defaultdict(list)
    for p in sorted((SEF / "Bavli commentary").glob("Rif *.json")):
        title = p.stem[4:]
        tr = RIF_NAMES.get(title, title)
        for di, daf in enumerate(load(p)):
            for ci, c in enumerate(daf or []):
                t = " ".join(flat(c))
                if t.strip():
                    out[tr].append((f"Rif {title} {amud(di)}:{ci + 1}", t))
    return out


def ey_passages():
    out = defaultdict(list)
    for name, chapters in load(SEF / "Midrash Aggadah" / "Ein Yaakov.json").items():
        tr = EY_NAMES.get(name, name)
        for ci, ch in enumerate(chapters):
            for pi, p in enumerate(ch if isinstance(ch, list) else [ch]):
                t = " ".join(flat(p))
                if t.strip():
                    out[tr].append((f"Ein Yaakov, {name} {ci + 1}:{pi + 1}", t))
    return out


def rosh_passages():
    out = defaultdict(list)
    for p in sorted((SEF / "Bavli commentary").glob("Rosh on *.json")):
        tr = p.stem[8:]
        for ci, ch in enumerate(load(p)):
            for hi, h in enumerate(ch or []):
                t = " ".join(flat(h))
                if t.strip():
                    out[tr].append((f"Rosh, {tr} {ci + 1}:{hi + 1}", t))
    return out


def align(name, passages, segs_by_tr):
    """Coverage of each Bavli segment by one digest. Returns {(tr, k): (cov, cov_any, passage_ref, share)},
    and {passage_ref: [(tr, k), ...]}."""
    pas_grams = {tr: [(ref, set(grams(skel_words(t)))) for ref, t in ps] for tr, ps in passages.items()}
    all_grams = set().union(*(g for ps in pas_grams.values() for _, g in ps))
    res, assigned = {}, defaultdict(list)
    for tr, segs in segs_by_tr.items():
        ps = pas_grams.get(tr, [])
        idx = defaultdict(set)
        for pi, (_, g) in enumerate(ps):
            for x in g:
                idx[x].add(pi)
        for k, (ai, si, g, _) in enumerate(segs):
            if not g:
                res[(tr, k)] = (None, None, "", None)
                continue
            cov = sum(x in idx for x in g) / len(g)
            cov_any = sum(x in all_grams for x in g) / len(g)
            ref, share = "", None
            if cov >= TH:
                c = Counter(p for x in g for p in idx.get(x, ()))
                best, n = c.most_common(1)[0]
                ref, share = ps[best][0], n / len(g)
                assigned[ref].append((tr, k))
            res[(tr, k)] = (cov, cov_any, ref, share)
    print(f"{name}: {sum(len(v) for v in passages.values())} passages, "
          f"{sum(1 for v in res.values() if v[0] is not None and v[0] >= GRADE[name][0])} segments in, "
          f"{sum(1 for v in res.values() if v[0] is not None and GRADE[name][1] <= v[0] < GRADE[name][0])} partial",
          flush=True)
    return res, assigned


def main():
    segs_by_tr = {}
    for tr in BAVLI:
        he = load(SEF / "Bavli" / f"{tr}.json")
        segs_by_tr[tr] = [(ai, si, grams(skel_words(s)), len(plain(s).split()))
                          for ai, a in enumerate(he) for si, s in enumerate(a or [])]
    rif = rif_passages()
    digests = {"rif": rif, "ey": ey_passages(), "rosh": rosh_passages()}
    results = {d: align(d, p, segs_by_tr) for d, p in digests.items()}

    rows = []
    for tr, segs in segs_by_tr.items():
        for k, (ai, si, g, nw) in enumerate(segs):
            r = {"ref": f"{tr} {amud(ai)}:{si + 1}", "tractate": tr, "amud": amud(ai), "seg": si + 1, "words": nw,
                 "rif_tractate": "yes" if tr in rif else "no"}
            for d in digests:
                cov, cov_any, ref, share = results[d][0][(tr, k)]
                r[f"{d}_cov"] = "" if cov is None else round(cov, 3)
                r[f"{d}_cov_any"] = "" if cov_any is None else round(cov_any, 3)
                r[f"{d}_ref"] = ref
                hi, lo = GRADE[d]
                r[f"{d}_grade"] = "" if cov is None else ("in" if cov >= hi else "partial" if cov >= lo else "out")
            rows.append(r)
    with open(OUT / "bavli_segments.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    # Rif passages: Bavli ranges + check against the Rif's own (daf) marks
    seg_amud = {tr: [ai for ai, _, _, _ in segs] for tr, segs in segs_by_tr.items()}
    prow = []
    for tr, ps in rif.items():
        for ref, t in ps:
            ks = [k for _, k in results["rif"][1].get(ref, [])]
            marks = []
            for m in DAFMARK.finditer(t):
                v = gval(m.group(1))
                if v:
                    marks.append((v - 1) * 2 + (0 if m.group(2) == "." else 1))
            amuds = sorted({seg_amud[tr][k] for k in ks})
            agree = ""
            if marks and amuds:
                # a mark agrees if a matched segment lies within one amud of it
                agree = round(sum(any(abs(m - a) <= 1 for a in amuds) for m in marks) / len(marks), 3)
            prow.append({"rif_ref": ref, "tractate": tr, "rif_words": len(plain(t).split()),
                         "n_bavli_segments": len(ks),
                         "bavli_first": f"{tr} {amud(segs_by_tr[tr][min(ks)][0])}:{segs_by_tr[tr][min(ks)][1] + 1}" if ks else "",
                         "bavli_last": f"{tr} {amud(segs_by_tr[tr][max(ks)][0])}:{segs_by_tr[tr][max(ks)][1] + 1}" if ks else "",
                         "daf_marks": " ".join(amud(m) for m in marks), "marks_agree": agree,
                         "rif_start": plain(PAREN.sub("", t))[:90]})
    with open(OUT / "rif_passages.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, list(prow[0]))
        w.writeheader()
        w.writerows(prow)
    checked = [p for p in prow if p["marks_agree"] != ""]
    print(f"Rif passages: {len(prow)}, with a Bavli match: {sum(1 for p in prow if p['n_bavli_segments'])}; "
          f"with (daf) marks and a match: {len(checked)}, mean agreement "
          f"{sum(p['marks_agree'] for p in checked) / max(len(checked), 1):.3f}")


if __name__ == "__main__":
    main()
