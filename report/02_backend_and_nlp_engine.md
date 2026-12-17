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
4. **Overcorrection guard** accepts or rejects each edit (see Q4).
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

## Q1. How does a Flask application communicate with an NLP model?
The model runs inside the same Python process as Flask, so the communication is a function call.

1. The browser sends `POST /correct` with `{"text": "..."}`.
2. Flask routes the request to `correct()`, which parses and validates the JSON.
3. The text is split into sentences, and each one is passed to `correct_sentence()`.
4. The engine tokenises the sentence into subword ids, runs T5, and decodes the output ids back to text.
5. The guard and classifier turn the model's output into checked, labelled edits.
6. Flask converts the Python dictionaries to JSON and returns them with a status code.

Loading the model is slow, so it is done once at start-up and not per request. A lock lets only one request use the models at a time.

## Q3. How does a pretrained Transformer perform grammatical error correction?
T5 is an encoder-decoder Transformer. It treats correction as **sequence-to-sequence learning**, in effect translating incorrect English into correct English.

- **Pretraining** on a large corpus with masked spans teaches general English. The authors of our model then trained it on pairs of incorrect and corrected sentences.
- **Contextual embeddings:** encoder self-attention gives each token a vector that depends on the whole sentence. In *The results of the experiment is significant*, the vector for *is* can draw on *results*, the true subject, and not only on the nearer *experiment*. Static word embeddings could not do this.
- **Decoding:** the decoder generates the output one token at a time, using the tokens produced so far and cross-attention over the encoder output. Beam search keeps the five best partial outputs.

The output can differ in length from the input, so one model can replace, insert, delete and reorder words. The drawback is that it may also rewrite text that was already correct, which is why we added a guard.

## Q4. How does the application recognise sentences that need no correction?
1. **The model can copy its input.** If T5 returns the same sentence and no rule applies, nothing is changed.
2. **Category filter.** Edits outside our seven grammar categories, such as replacing *practice* with *go*, are rejected.
3. **Confidence test.** For each remaining edit we compare the model's log-probability of the output with and without that edit. The edit is kept only if it gains at least 1.0, which means the model finds the sentence at least e (about 2.7) times more likely with the edit. The weakest edit is removed first and the rest are scored again.
4. **Conservative rules.** Rules check the grammatical structure, so *If she were here* and *Does she have* are not touched. The preposition rule is checked with the confidence test as well: *interested at first* stays the same, while *interested on cars* becomes *interested in cars*.

On the BEA control sentences this reduced unnecessary changes from 10/69 to 1/69. For example, the bare model changes *I see all this during my morning walk* to *saw*; the guard rejects that edit.
