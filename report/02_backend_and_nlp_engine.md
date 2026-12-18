# Flask Backend and NLP Engine (Member 2)

## 1. Flask API
`backend/app.py` serves the frontend and one REST endpoint, `POST /correct`.

| Step | What happens | On failure |
|---|---|---|
| Validate | Body must be JSON with a string field `text`; not empty; at most 5,000 characters | 400 or 413 with `{"error": ...}` |
| Split | `split_sentences()` normalises whitespace and splits into sentences | - |
| Correct | `correct_sentence()` runs on each sentence | 503 if the NLP models are not installed, 500 for any other failure |
| Respond | `{"results": [...]}`, one item per sentence | - |

Each result holds the original, the corrected sentence, the category, the error span, an explanation, and an `edits` list with the category, replacement and character offsets of every error. Models are loaded once at start-up and shared by all requests.

## 2. NLP engine: a hybrid approach
1. **Rules** (`backend/rules.py`) work on the spaCy dependency parse: finished time with present perfect, `since` with present continuous, a/an by sound, be/have agreement, and common verb/adjective + preposition pairs. The preposition edits must also pass the guard, because that rule sees only one word and its preposition.
2. **Pretrained T5** (`Unbabel/gec-t5_small`) proposes a corrected sentence using beam search (5 beams).
3. **ERRANT** aligns the input with the proposal and splits the difference into typed edits. A deletion and insertion of the same words is merged into one word-order edit.
4. **Overcorrection guard** accepts or rejects each edit (see Q4 in the Analytical Questions section).
5. **Classification** maps ERRANT types to our seven categories and attaches an explanation.

**Inference, not training.** We use the published weights of T5 as they are. We did not train or fine-tune any model. Our own work is the rules, the edit extraction, the guard, the classification and the explanations.

### Choosing the model
Both models were run without rules or guard on the 69 reviewed BEA-2019 pairs: the incorrect sentences, and the 69 corrected versions as control sentences.

| Model | Size | Fixed exactly | Correct sentences left unchanged | Time per sentence (Apple M3 CPU) |
|---|---|---|---|---|
| **Unbabel/gec-t5_small** | 242 MB | **34/69** | 59/69 | **0.17 s** |
| vennify/t5-base-grammar-correction | 892 MB | 17/69 | 61/69 | 0.52 s |

### Choosing the guard threshold
Produced by `tools/tune_guard.py` on the same BEA samples. `data/test_set.json` was not used for tuning.

| Configuration | Fixed exactly | Correct sentences modified |
|---|---|---|
| Hybrid, no guard | 34/69 | 10/69 |
| Guard, margin 0 | 35/69 | 4/69 |
| Guard, margin 0.5 | 34/69 | 3/69 |
| **Guard, margin 1 (chosen)** | **32/69** | **1/69** |
| Guard, margin 2 | 26/69 | 0/69 |

Because the threshold was chosen on these samples, the figures are slightly optimistic. The rules alone fix 0 of the 69 BEA pairs: they target specific classroom-style errors, and most of the correction comes from T5.

### Context-dependent correction
The same words are corrected or left alone depending on the sentence:

| Input | Output | Reason |
|---|---|---|
| I have seen him yesterday. | I **saw** him yesterday. | *yesterday* is a finished time and modifies *seen* |
| I have seen him before. | unchanged | no finished time |
| I have read the book you gave me yesterday. | unchanged | *yesterday* modifies *gave*, not *read* |

### Limitations
- Spelling, punctuation and word choice are out of scope, so the guard rejects those edits.
- Sentences are checked one at a time, so errors that depend on an earlier sentence are missed.
- Some pronoun errors are missed, for example *Between you and I*.
- The rules depend on the spaCy parse, so a wrong parse can hide an error.
- The guard measures the model's confidence, not whether the meaning is kept. *She is married with two children* is correct, but the model changes it to *married to two children* with a gain of 2.51. Raising the threshold is not a solution: *married with a young son* (also correct) gains 4.21, almost the same as the real error *discussed about the new policy* (4.33).
- A very long sentence (over 200 T5 tokens) is checked by the rules only.
