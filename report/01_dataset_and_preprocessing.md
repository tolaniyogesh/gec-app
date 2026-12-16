# Dataset and Preprocessing (Member 1)

## 1. Dataset: BEA-2019 (Write & Improve + LOCNESS)
- **Source:** BEA-2019 Shared Task on Grammatical Error Correction (Bryant et al., 2019), `wi+locness_v2.1.bea19.tar.gz` from https://www.cl.cam.ac.uk/research/nl/bea2019st/ (the same data used by the doc-gec repository linked in the assignment).
- **Content:** essays by English learners (Write & Improve, CEFR levels A/B/C) and by native students (LOCNESS, level N), manually corrected by annotators. Edits are labelled with ERRANT error types (e.g. `R:VERB:SVA`, `R:PREP`, `M:DET`).
- **Format used:** M2 files (`S` = tokenised source sentence; `A start end|||type|||replacement|||...` = one annotated edit).
- **Subset analysed:** development set `ABCN.dev.gold.bea19.m2` - 4,384 sentences, of which 2,856 (65%) contain at least one error; 7,632 edits in total (annotator 0).
- **How it is used:** to analyse error types, to extract example sentence pairs, to choose between two pretrained models and set the guard threshold (Member 2's section), and as a second, more realistic evaluation set (Member 4's section). **No model was trained or fine-tuned on it**; the correction engine uses a pretrained model for inference. Licence: non-commercial research/educational use.

### Error-category coverage in the dev set (edit counts, via ERRANT labels)
| Our category | ERRANT label(s) | Edits | Single-error sentences available |
|---|---|---|---|
| Subject-verb agreement | `R:VERB:SVA` | 148 | 5 |
| Verb tense | `R:VERB:TENSE` | 371 | 34 |
| Article/determiner | `*:DET` | 796 | 96 |
| Preposition | `*:PREP` | 740 | 90 |
| Pronoun | `*:PRON` | 178 | 15 |
| Word order | `R:WO` | 95 | 19 |
| Singular/plural noun | `R:NOUN:NUM` | 251 | 23 |

Articles/determiners and prepositions are the most frequent grammatical errors; punctuation (`M:PUNCT`, 1,090), `R:OTHER` (842) and spelling (387) are frequent but outside our scope. Pronoun-agreement and SVA counts are small, so they are under-represented in naturally occurring data - one reason our own hand-written test set (`data/test_set.json`) targets them explicitly.

### Extracted samples (`data/bea_samples.json`)
`tools/extract_bea_samples.py` (seed 42) selects sentences with **exactly one** annotated edit of the target type and 5-25 tokens, so each pair isolates a single error category: 95 raw pairs (up to 15 per category; only 5 clean SVA sentences exist in dev). Statistics: `data/bea_stats.json`.
**Manual review:** all 95 pairs were read and 26 removed (`tools/review_bea_samples.py`) because the "correction" was a stylistic or lexical rewrite (e.g. *the* → *this*), changed the meaning, was a truncated fragment, or carried an ERRANT label that did not match our category. 69 reviewed pairs remain in `data/bea_samples_reviewed.json` (SVA 5, tense 11, article 9, preposition 13, pronoun 7, word order 13, plural 11).
*Caveat:* ERRANT labels are automatic and BEA corrections are sometimes stylistic or non-minimal even after review, so scores on these samples are reported separately from our main test set. They are also slightly optimistic, because the model and guard threshold were chosen on the same samples.

## 2. Evaluation test set (`data/test_set.json`)
53 sentences: 39 with errors (SVA 9, preposition 6, tense 5, pronoun 5, word order 5, plural 5, article 4) and 14 grammatically correct controls (for the overcorrection analysis). 10 come from the assignment's illustrative cases (9 incorrect and 1 correct); the other 43 were written for this project. None of the 53 were used to choose the model or tune the guard threshold. Format: `id, input, gold, category`.

**Harder controls (`data/hard_controls.json`):** 40 more correct sentences, in the same format, with structures that often confuse grammar checkers (subjunctive, inversion, collective nouns). They are used only to measure overcorrection and were written before any configuration was run on them.

## 3. Preprocessing (`backend/preprocess.py`)
1. **Whitespace normalisation only** (collapse spaces/tabs/newlines, non-breaking spaces, trim).
2. **Sentence tokenisation** with NLTK `punkt` (falls back to a regex splitter that protects abbreviations such as "Dr.", "e.g.", and handles `? !` and closing quotes). Punkt wrongly splits after "e.g." mid-sentence, so lowercase fragments following an abbreviation are re-joined.
3. **Deliberately not done:** lowercasing, stemming/lemmatisation, stop-word removal, punctuation stripping. Each of these destroys grammatical information the task depends on - tense and number are encoded in word endings (`goes`/`go`, `was`/`were`), articles and prepositions are stop words, and word order is the signal for ordering errors. The text therefore reaches the model in its original form; the model's own subword tokenizer is applied downstream.
4. **Validation:** `tests/test_data_and_preprocess.py` checks that cleaning preserves words and case, sentence splitting (incl. abbreviations, empty input) and the validity of the test set.

5. **Category mapping:** `backend/categories.py` defines the 7 categories and maps ERRANT labels (e.g. `R:VERB:SVA`) to them, shared by the engine (classification) and the evaluation (per-category breakdown).
