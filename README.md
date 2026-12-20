# Bavli digests map: the Rif, Ein Yaakov and the Rosh against the Talmud

**Browse it:** https://ezrabrand.github.io/bavli-digests-map/ (each Bavli segment coloured by layer; click a
segment to see it beside the digest passage, with the shared words marked).

A companion to the [Ein Yaakov map](https://github.com/EzraBrand/ein-yaakov-bavli-map). December 2026.

Two medieval digests cut the Babylonian Talmud in opposite ways. The **Rif** (Isaac Alfasi, 11th c.) keeps the law
and drops the discussion and the aggada. **Ein Yaakov** (Jacob ibn Habib, 16th c.) keeps the aggada and drops the
law. This project maps both, segment by segment, onto the same Bavli text, and asks what each one kept and what
**neither** kept. The **Rosh** (Asher ben Jehiel, 14th c.), who builds on the Rif, is a third witness.

## Results (25 tractates that the Rif covers; 64,968 segments, 1.56 million words)

| layer | share of words |
|---|---:|
| in the Rif only | 20.0% |
| in Ein Yaakov only | 17.8% |
| in both | 2.9% |
| in neither | 59.2% |

- **The two digests nearly divide the text between them.** If their choices were independent, 4.8% of the words
  would be in both; 2.9% are. The overlap that there is, is mostly baraitot and passages with verses that have a
  legal point (Berakhot, Ta'anit, Mo'ed Katan, Rosh Hashanah).
- **Six tenths of the Bavli are in neither.** That layer is the give-and-take: segments that open with an
  objection, a refutation or an alternative answer are about twice as common in "neither" as in the Rif's layer
  (`out/layer_markers.csv`). The Rif's layer has the mishnah (8.4% of its segments open with מתני׳, against
  1.0% in "neither") and the rulings. Ein Yaakov's layer has the verses (27.5% of its segments cite one, against
  2.3% in the Rif's).
- **Tractates.** The Rif keeps most of the civil law: Bava Batra 37%, Nedarim 37%, Bava Metzia 35%, Ketubot 33%
  ("Rif only"). He keeps little where his text covers only part of the tractate (Yoma: only chapter 8; Sanhedrin,
  Menachot = Halakhot Ketanot, Pesachim). Ein Yaakov is the mirror: Ta'anit 50%, Sanhedrin 45%, Berakhot 39%.
- **The Rosh keeps the Rif's text.** 79.6% of the words that are in the Rif are also in the Rosh; the Rosh's own
  share (23.3%) is nearly the Rif's (23.0%).
- Another 10.8% of the words are "partial" in the Rif: one phrase of the segment, or a paraphrase.

Full tables: `out/summary.md`, `out/layers_by_tractate.csv`.

## Files

| file | content |
|---|---|
| `out/bavli_segments.csv` | one row per Bavli segment (all 37 tractates, 81,793 rows): `ref` (Sefaria / Koren-Steinsaltz / Bekiut segment), `words`, and for each digest (`rif_`, `ey_`, `rosh_`): `cov` (share of the segment's 4-grams in that digest's text of the same tractate), `cov_any` (in the whole digest: text the digest moved to another tractate), `ref` (the passage that shares most), `grade` (in / partial / out) |
| `out/rif_passages.csv` | one row per Rif comment (10,061): its first and last Bavli segment, its own "(דף …)" marks, and whether they agree with the match |
| `out/layers_by_tractate.csv`, `out/layer_markers.csv`, `out/summary.md` | the results above |
| `scripts/align.py` | the alignment (about 30 seconds for all three digests) |
| `scripts/summarize.py` | the layers and the tables |
| `scripts/peek.py` | hand checks: `py -3.13 -I scripts\peek.py 0.25 0.32 6 11` prints 6 segments in that coverage band with the matched stretch of the Rif |
| `scripts/build_page.py`, `scripts/page_template.html` | the browse page (`docs/`, GitHub Pages); `docs/data/<tractate>.js` holds each tractate's segments and passages |

## Method

The same as the Ein Yaakov map: both texts are reduced to consonant skeletons (no points, no inner or final
ו/י/א, final letters normalised, common abbreviations written out, text in parentheses removed), and a Bavli
segment's coverage is the share of its word 4-grams that occur in the digest's text of the same tractate.

Texts, all from Sefaria's public export (`gs://sefaria-export/json/`, the Hebrew `merged.json` of each work):
Bavli = William Davidson vocalized Aramaic (CC-BY-NC); Rif = Vilna edition (25 files; Halakhot Ketanot is counted
under Menachot; public domain); Rosh = Vilna edition (27 files; public domain); Ein Yaakov = Daat (public domain).
The scripts expect them in `../corpora/sefaria/` (`Bavli/<Tractate>.json`, `Bavli commentary/Rif <Tractate>.json`,
`Bavli commentary/Rosh on <Tractate>.json`, `Midrash Aggadah/Ein Yaakov.json`); change `SEF` in `scripts/align.py`
for another place.

**Grades.** Ein Yaakov copies whole blocks, so its coverage is bimodal; "in" = 0.4 or more, as in the Ein Yaakov
map. The Rif and the Rosh shorten, paraphrase and add a word of explanation inside a quotation, so their
coverage is graded. Hand checks of samples (20-Dec-2026) gave: 0.4–0.5 all in; 0.25–0.4 mostly in (4 of 6 at
0.25–0.32; the other two shared one clause, or only a sage's name); 0.15–0.25 mixed; below 0.15 mostly another
text. So for the Rif and the Rosh: "in" = 0.3 or more, "partial" = 0.12 to 0.3.

**Check against the Rif's own marks.** The Vilna Rif prints the Bavli leaf in the text, "(דף ח:)". Of 2,763 Rif
comments that have such a mark and a match, the matched segments lie within one side of a leaf of the mark in
93.4% (mean per comment). The disagreements that I read come from the Rif's arrangement, not from false
matches: a mishnah given ahead of its Gemara, a quotation from another chapter, a passage that the Rif moved.

## Limits

- The Rif's coverage is a measure of shared wording. Where the Rif states a ruling in his own words, the segment
  that he rules on can be "out" or "partial". The "Rif" layer is what he quotes, not all that he uses.
- Same tractate only for the layers. `cov_any` shows text that a digest has in another tractate (4,165 segments
  more for the Rif in his own tractates, and 1,203 in tractates that have no Rif, such as Niddah and Arakhin); it
  is not counted in the layers.
- Sefaria's Rif is the Vilna edition, with its glosses in the text marked by `*` and parentheses; the
  parentheses are removed, the starred glosses are not.
- The formula test (`layer_markers.csv`) looks only at the first words of a segment. It is a rough measure.
- Sefaria texts: one edition of each work.

## Licence

Code: MIT (`LICENSE`). The page and the CSV files contain text of the William Davidson Bavli (Sefaria, CC-BY-NC), so
they are under CC-BY-NC too; the Rif, the Rosh and Ein Yaakov texts are public domain.

## Run

```
py -3.13 -I scripts\align.py
py -3.13 -I scripts\summarize.py
py -3.13 -I scripts\build_page.py
```

## Next

- The "neither" layer by tractate and chapter: which whole sugyot no digest kept.
- Halakhot Ketanot and the Rif's moved passages: use `cov_any` to place them.
- The Rosh against the Rif: what the Rosh adds from the Bavli that the Rif left out.
