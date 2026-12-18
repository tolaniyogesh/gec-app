# Grammar Error Correction Application: Technical Report

# Introduction and System Architecture

## 1. Problem definition
Learners of English often make grammatical mistakes such as *She go to college* or *I have seen him yesterday*. Grammatical error detection and correction (GED/GEC) is the NLP task of finding these mistakes automatically and correcting them without changing what the writer meant.

The task is harder than it looks:

- **Context matters.** *I have seen him* is correct, but *I have seen him yesterday* is not, because *yesterday* refers to a finished time.
- **Correct text must be left alone.** A system that rewrites correct sentences, or changes their meaning, misleads the user even if it fixes many errors.
- **Several kinds of error occur together,** and the user needs to know what was wrong, not only the corrected sentence.

This project builds a web application in which a user enters English sentences or paragraphs and receives, for every sentence, the corrected version, the highlighted errors, their categories and an explanation.

## 2. Objectives
| Objective | How it is met | Section |
|---|---|---|
| Web interface for entering text and viewing corrections | HTML/CSS/JavaScript page with highlighting, categories and explanations | Frontend |
| REST API for grammar correction | Flask endpoint `POST /correct` that accepts and returns JSON | Backend |
| Detect, classify and correct at least four error categories | Seven categories: subject-verb agreement, verb tense, articles/determiners, prepositions, pronoun agreement, word order, singular/plural nouns | NLP engine |
| Context-dependent correction | Rules on the dependency parse, for example present perfect with a finished time | NLP engine |
| Avoid unnecessary changes | Overcorrection guard based on the model's confidence | NLP engine, Analytical Questions (Q4) |
| Measure the results | Precision, recall, F0.5, exact match and overcorrection rate on 53 test sentences, 40 extra correct sentences and 69 BEA-2019 learner sentences | Evaluation |

## 3. System architecture
The application has three layers. The browser talks only to Flask, and Flask calls the NLP engine as a Python function.

![System architecture](diagrams/architecture.png)

| Layer | Technology | Files | Responsibility |
|---|---|---|---|
| 1. Frontend | HTML, CSS, JavaScript (no framework) | `frontend/index.html`, `style.css`, `script.js` | Input, sending the request with `fetch()`, checking the response, showing results and errors |
| 2. Backend | Python 3, Flask | `backend/app.py`, `backend/preprocess.py` | Serving the page, validating input, splitting text into sentences, returning JSON |
| 3. NLP engine | spaCy, pretrained T5 (`Unbabel/gec-t5_small`) with PyTorch and Hugging Face Transformers, ERRANT | `backend/engine.py`, `backend/rules.py`, `backend/categories.py` | Detecting, correcting and classifying errors, and preventing unnecessary changes |

### Request flow
1. The user types text and clicks **Check Grammar**. JavaScript checks that the text is not empty and sends `{"text": "..."}` to `POST /correct`.
2. Flask validates the body: it must be JSON with a non-empty string of at most 5,000 characters.
3. The text is cleaned and split into sentences.
4. For each sentence the engine runs the rules, the T5 model, ERRANT edit extraction, the overcorrection guard and the classification.
5. Flask returns `{"results": [...]}`, one item per sentence, with the original, the correction, the category, an explanation and the position of every error.
6. JavaScript builds the result cards without reloading the page.

Errors at any step return a JSON message with a suitable status code: 400 for invalid input, 413 for text that is too long, 503 if the NLP models are missing, and 500 for any other failure. The frontend shows that message.

The models are loaded once when the server starts and are shared by all requests. The API format is fixed in `docs/CONTRACT.md`, so the frontend, backend and evaluation can be developed and tested separately.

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

# Frontend (Member 3)

## 1. Structure
The frontend is plain HTML, CSS and JavaScript with no framework. Flask serves it from the same address as the API.

| File | Role |
|---|---|
| `frontend/index.html` | Page structure: text area, **Check Grammar** and **Clear** buttons, status line, results section |
| `frontend/style.css` | Layout and colours; below 640 px the two panels stack vertically |
| `frontend/script.js` | Sends the request, validates the response, and builds the results |

The start page, with the text area and the **Check Grammar** and **Clear** buttons:

![Start page](screenshots/01_home.png)

## 2. What the user sees
Each sentence gets its own card:

- **Original** (red panel) and **Corrected** (green panel), side by side.
- The exact wrong words are struck through in red, and their replacements are marked in green. The positions come from the character offsets in the API's `edits` list, so the right occurrence of a short word such as *a* is marked.
- Every error is listed with its change (`go → goes`), its category and an explanation.
- A correct sentence shows "No errors found" and is displayed unchanged.

![Errors corrected](screenshots/02_errors_corrected.png)
![Correct sentences](screenshots/03_correct_sentences.png)

## 3. Error handling
| Situation | What the user sees |
|---|---|
| Empty input | "Enter some text to check." No request is sent. |
| Backend not running | "Cannot reach the backend. Check that the Flask server is running, then try again." |
| Response is not JSON, or has the wrong structure | "The server sent an invalid response." |
| Backend returns an error (400, 413, 500, 503) | The message from the backend |

Old results are hidden when a new check starts, so they are never shown next to an error message. **Clear** also cancels a request in progress. User text is inserted as plain text and never as HTML, so typed tags cannot run as code.

![Empty input](screenshots/04_empty_input.png)
![Invalid response](screenshots/05_invalid_response.png)
![Backend offline](screenshots/06_backend_offline.png)

## 4. Testing
Each state above was tested in Google Chrome, along with a 375 px wide phone layout, text containing emoji and HTML tags, and clearing during a request. The page never reloaded and no JavaScript errors occurred. The invalid response was simulated; for the offline case the Flask server was actually stopped.

# Evaluation and Error Analysis (Member 4)

All figures come from `python evaluation/evaluate.py`. The full tables are in `evaluation/results/summary.md`, and the output for every sentence is in `evaluation/results/per_sentence.csv`.

## 1. Test data
| Set | Contents | Purpose |
|---|---|---|
| `data/test_set.json` | 39 incorrect + 14 correct sentences, 7 categories | Main evaluation |
| `data/hard_controls.json` | 40 correct sentences with difficult structures (subjunctive, inversion, collective nouns) | Overcorrection |
| `data/bea_samples_reviewed.json` | 69 real learner sentences and their corrected versions | Realistic text |

The hard controls were written before any configuration was run on them. The BEA samples were used to choose the model and the guard threshold, so results on them are slightly optimistic. Some of our rules also cover common textbook mistakes that occur in the test set, such as *I have seen him yesterday*, so the test set favours the rules.

## 2. Metrics and why we chose them
ERRANT converts each correction into edits. A proposed edit is correct only if both its position and its replacement match the gold edit.

- **Precision** = TP / (TP + FP): how many of the proposed edits are right.
- **Recall** = TP / (TP + FN): how many of the real errors are fixed.
- **F0.5** combines them and weights precision twice as much as recall. A wrong correction misleads the user, while a missed error leaves the text as it was. F0.5 is also the main metric of the BEA-2019 shared task.
- **Exact match**: the share of whole sentences identical to the gold sentence. It is strict, because a sentence may have several valid corrections.
- **Overcorrection rate**: the share of correct sentences that were changed. Plain accuracy would hide this problem.

## 3. Comparison of configurations
Test set, 53 sentences:

| Configuration | Precision | Recall | F0.5 | Exact match |
|---|---|---|---|---|
| Rules only | 1.000 | 0.293 | 0.674 | 26/53 (49.1%) |
| T5 only, no guard | 0.944 | 0.829 | 0.919 | 48/53 (90.6%) |
| T5 only + guard | 0.941 | 0.780 | 0.904 | 46/53 (86.8%) |
| Hybrid, no guard | 0.972 | 0.854 | **0.946** | 49/53 (92.5%) |
| **Hybrid + guard (final)** | 0.971 | 0.805 | 0.932 | 47/53 (88.7%) |

BEA learner sentences, 69 incorrect sentences:

| Configuration | Precision | Recall | F0.5 |
|---|---|---|---|
| Rules only | 1.000 (no edits proposed) | 0.000 | 0.000 |
| Hybrid, no guard | 0.737 | 0.553 | 0.691 |
| **Hybrid + guard (final)** | 0.810 | 0.447 | **0.697** |

T5 alone gives the same figures as the hybrid on the BEA sentences, because no rule applies to them.

**Observations**
- **Rules against model:** the rules never made a wrong edit but fix only 12 of 39 test errors. T5 fixes 34. Most of the correction comes from the model.
- **Hybrid:** adding the rules to T5 fixes one more test sentence, with or without the guard.
- **Guard:** on the short test sentences the guard costs two fixes and brings no gain. On real learner text it raises precision from 0.737 to 0.810 but lowers recall, so F0.5 is almost the same. We keep it because the assignment asks us to avoid unnecessary changes.
- **Realistic text is harder:** F0.5 falls from 0.932 on our test set to 0.697 on BEA sentences. The second figure is closer to what a user would experience.

The sets are small, so differences of one or two sentences are not strong evidence.

### Sentences fixed by category (final system)
| Category | Fixed |
|---|---|
| Subject-verb agreement | 9/9 |
| Preposition | 6/6 |
| Word order | 5/5 |
| Verb tense | 4/5 |
| Singular/plural noun | 4/5 |
| Article/determiner | 3/4 |
| Pronoun agreement | 2/5 |

All 33 fixed sentences also received the correct category label.

## 4. Failure cases
*Gain* is how much an edit raises the model's log-probability. The guard requires at least 1.0.

| Type | Input | Output | Expected | Likely reason |
|---|---|---|---|---|
| Error not detected | Between you and I, the exam was easy. | unchanged | Between you and **me** ... | The model prefers the wrong form (gain -0.91). *Between you and I* is common in real English, and we have no rule for it. |
| Error not detected | The girls forgot her umbrellas. | unchanged | ... **their** umbrellas. | The model proposed the fix but with low confidence (0.61), so the guard rejected it. *Her* could refer to another person, so the sentence is ambiguous. |
| Error not detected | We will met him tomorrow. | unchanged | We will **meet** him ... | The model was very confident (8.85), but spaCy misread *met* as a base form, so ERRANT labelled the edit as a change of verb (`R:VERB`) and not of verb form. That is not one of our categories, so the guard rejected it. |
| Incorrect, meaning-changing | We went in car and it was about 8 hours long. | We went in **the** car ... | We went **by** car ... | The model repairs the missing article and not the preposition. *In the car* suggests one particular car, while *by car* is the means of transport. The wrong edit scored higher (4.07 against 2.33). |
| Unnecessary change | Computers have had **a** most significant impact on people ... | ... **the** most significant impact ... | unchanged | *A most significant* means "a very significant"; *the most significant* is a superlative. The model favours the more common pattern (1.67). |

In addition, *I need an advice* became *I need some advice*. This is correct English but counts as an error because the gold sentence is *I need advice*. A single gold answer therefore slightly underestimates the system.

### A confident wrong edit: *married with two children*
We found this case by testing the app by hand. It is not in the evaluation sets, so it is not counted in the figures of this report.

*She is married with two children* is correct: she is married and has two children. The system changes it to *She is married **to** two children*, which changes the meaning.

| Sentence | Rule suggests | Gain | T5 alone | Final result |
|---|---|---|---|---|
| She is married with a doctor. | with → to | 6.21 | with → to | corrected, right |
| She is married with two children. | with → to | 2.51 | with → to | **changed, wrong** |
| She was interested at first. | at → in | -9.28 | unchanged | unchanged, right |

**Why it happens.** The first two sentences have the same structure. Only the meaning shows that a doctor can be a spouse and two children cannot. Both the preposition rule and T5 prefer *married to*.

**Why the guard does not stop it.** The guard uses T5's own score, so it can reject an edit that T5 doubts, as in the third sentence, but not one that T5 is confidently wrong about. It measures confidence, not whether the meaning is kept.

**Why we did not raise the threshold.** The scores of right and wrong edits overlap. *Married with a young son* (correct) gains 4.21, while the real error *discussed about the new policy* gains 4.33. A threshold that protects the first is very close to rejecting the second, and would reject real errors with a lower gain, such as *afraid from the dark* (1.93).

**Possible improvement.** An exception for *married with* would fix only this phrase. A more general option is a second, independent model that must agree with each edit. We have not tested this.

## 5. Overcorrection analysis
Correct sentences that were changed:

| Configuration | Test controls | Hard controls | BEA corrected sentences |
|---|---|---|---|
| Rules only | 0/14 | 0/40 | 0/69 |
| Hybrid, no guard | 0/14 | 1/40 (2.5%) | 10/69 (14.5%) |
| **Hybrid + guard** | 0/14 | 0/40 | 1/69 (1.4%) |

Over all 123 correct sentences, the guard reduces unnecessary changes from 11 to 1 (8.9% to 0.8%). The 8.9% is an upper estimate: a few of those changes were reasonable spelling or hyphen fixes, such as *costumer care* to *customer care*, because the BEA corrections are not perfect. Others were clearly harmful:

- *I see all this during my morning walk* became *I saw ...* (gain 0.52)
- *I would rather you came tomorrow* became *... you come tomorrow* (gain 0.56)
- *I started to practice swimming* became *I started to go swimming*

**Ways to reduce overcorrection further**
1. Raise the guard threshold. A margin of 2 gave 0/69 on BEA but fixed only 26 sentences, compared with 32.
2. Use a separate threshold for each category, stricter for tense and articles, where a wrong edit changes the meaning.
3. Accept an edit only when a second model or tool agrees.
4. Fine-tune the model on data with many correct sentences, so that it learns to copy them.
5. Show low-confidence edits as suggestions and let the user decide.

# Sample Input and Output

## 1. Illustrative test cases from the assignment
All ten cases were sent to the API as one paragraph. The output below is what the application returned.

| No. | Input | Output | Category | Explanation shown to the user |
|---|---|---|---|---|
| 1 | She go to college every day. | She **goes** to college every day. | Subject-verb agreement | Use 'goes' instead of 'go'. The verb must agree in number and person with its subject. |
| 2 | He have completed the assignment. | He **has** completed the assignment. | Subject-verb agreement | 'He' takes a singular verb: use 'has', not 'have'. |
| 3 | They was playing cricket. | They **were** playing cricket. | Subject-verb agreement | 'They' takes a plural verb: use 'were', not 'was'. |
| 4 | I am interested on NLP. | I am interested **in** NLP. | Preposition error | 'interested' is followed by 'in', not 'on'. |
| 5 | Each student have submitted the report. | Each student **has** submitted the report. | Subject-verb agreement | Each/every student takes a singular verb: use 'has', not 'have'. |
| 6 | The results of the experiment is significant. | The results of the experiment **are** significant. | Subject-verb agreement | Use 'are' instead of 'is'. The verb must agree in number and person with its subject. |
| 7 | She discussed about the research proposal. | She discussed the research proposal. | Preposition error | 'discussed' takes a direct object, so 'about' is not needed. |
| 8 | He bought an university book. | He bought **a** university book. | Article/determiner error | Use 'a' because 'university' starts with a consonant sound. |
| 9 | I have seen him yesterday. | I **saw** him yesterday. | Verb tense | 'yesterday' refers to a finished time, so use the simple past 'saw' instead of the present perfect 'have seen'. |
| 10 | The students completed their assignments. | unchanged | none | No errors found |

All ten outputs match the expected corrections, and the correct control sentence (10) was not changed. These sentences are also part of the test set, so they are included in the evaluation figures.

## 2. API request and response
Request, as in the assignment:

```json
{"text": "She go to college every day. They was playing cricket."}
```

Response (shortened: the second result has the same fields as the first):

```json
{
  "results": [
    {
      "original": "She go to college every day.",
      "corrected": "She goes to college every day.",
      "error_category": "Subject-verb agreement",
      "error_span": "go",
      "explanation": "Use 'goes' instead of 'go'. The verb must agree in number and person with its subject.",
      "edits": [
        {"category": "Subject-verb agreement", "error_span": "go", "replacement": "goes",
         "start": 4, "end": 6, "corrected_start": 4, "corrected_end": 8,
         "explanation": "Use 'goes' instead of 'go'. The verb must agree in number and person with its subject."}
      ]
    },
    {
      "original": "They was playing cricket.",
      "corrected": "They were playing cricket.",
      "error_category": "Subject-verb agreement",
      "error_span": "was",
      "explanation": "'They' takes a plural verb: use 'were', not 'was'.",
      "edits": ["..."]
    }
  ]
}
```

The fields `original`, `error_category` and `corrected` follow the structure given in the assignment. The other fields are used by the frontend: `edits` lists every error with its character positions, so the exact words can be highlighted.

## 3. The application
The Frontend section shows the same kind of output in the web page: a paragraph with several errors, where each wrong word is struck through and its correction highlighted, and correct sentences shown unchanged with "No errors found". It also shows the empty-input, invalid-response and backend-offline screenshots.

# Limitations and Future Improvements

The figures below come from the evaluation section. The test sets are small, so they show tendencies rather than precise rates.

## 1. Limitations
| Limitation | Evidence |
|---|---|
| **Lower performance on real learner text.** Learner sentences are longer, contain several errors, and include spelling and word-choice problems. | F0.5 is 0.932 on the test set but 0.697 on 69 BEA-2019 sentences. |
| **The guard trades recall for precision.** One fixed threshold rejects some correct edits. | On BEA sentences, recall falls from 0.553 to 0.447 with the guard, while precision rises from 0.737 to 0.810. |
| **The guard measures confidence, not meaning.** It cannot stop an edit that the model is confidently wrong about. | *She is married with two children* becomes *married to two children* (gain 2.51; the threshold is 1.0). |
| **Pronoun errors are often missed.** Some depend on who the pronoun refers to, and some wrong forms are common in real English. | 2 of 5 pronoun errors fixed; *Between you and I* is not corrected. |
| **Errors outside the seven categories are not corrected.** Spelling, punctuation and word choice are filtered out by the guard. | For example, *practice* → *go* is rejected as a word-choice change. |
| **ERRANT labels can be wrong.** A wrong label can make the guard reject a correct edit. | *We will met him* is not corrected, because spaCy misreads *met* and ERRANT labels the edit as a change of verb. |
| **Each sentence is checked on its own.** Errors that depend on an earlier sentence are missed. | Design limitation; not measured. |
| **The rules cover few patterns.** They work only on general patterns and a short list of word-preposition pairs. | Rules alone fix 12 of 39 test errors and none of the BEA errors. |
| **A small pretrained model, used without fine-tuning.** | `Unbabel/gec-t5_small`, 242 MB, inference only. |

## 2. Future improvements
1. **Fine-tune the model** on the BEA-2019 training data, including many correct sentences, so that it learns both to correct errors and to copy correct text.
2. **Try a larger model** and compare it on the same data. The comparison in the backend section showed that a larger model is not automatically better, so this must be measured.
3. **Add an independent check of each edit,** for example a second model that must agree, to catch confident but wrong edits such as *married to two children*.
4. **Use a separate guard threshold for each category,** tuned on a larger development set.
5. **Classify verb-form edits directly** instead of relying on ERRANT's label, so that edits such as *met* → *meet* are not lost.
6. **Add rules for pronoun case,** for example after prepositions and in joined subjects, and use coreference resolution across sentences.
7. **Add a spelling step** before grammar correction, since spelling errors confuse the model.
8. **Show low-confidence edits as suggestions** that the user can accept or reject, instead of applying them.
9. **Evaluate on more data,** with more than one correct answer per sentence, because a single gold answer slightly underestimates the system.

# Answers to the Mandatory Analytical Questions

The questions are answered in the order of the assignment. The figures come from the evaluation section.

## Q1. How does a Flask application communicate with an NLP model?
The model runs inside the same Python process as Flask, so the communication is a function call.

1. The browser sends `POST /correct` with `{"text": "..."}`.
2. Flask routes the request to `correct()`, which parses and validates the JSON.
3. The text is split into sentences, and each one is passed to `correct_sentence()`.
4. The engine tokenises the sentence into subword ids, runs T5, and decodes the output ids back to text.
5. The guard and classifier turn the model's output into checked, labelled edits.
6. Flask converts the Python dictionaries to JSON and returns them with a status code.

Loading the model is slow, so it is done once at start-up and not per request. A lock lets only one request use the models at a time.

## Q2. What is the role of `fetch()`, and why is JSON used?
`fetch()` is the browser's built-in function for sending HTTP requests from JavaScript. In our application:

1. Clicking **Check Grammar** runs `onCheck()`, which stops the form's normal page reload.
2. `fetch("/correct", ...)` sends a `POST` request with the header `Content-Type: application/json` and the body `{"text": "..."}`.
3. `fetch()` returns a promise. With `await`, the page stays responsive while the model runs.
4. The code parses the response, checks the status and structure, and updates only the results section.

`fetch()` fails only when no response arrives, for example when the server is down. A 400 or 503 response still counts as a completed request, so the code checks `res.ok` separately.

**Why JSON:**
- Both sides support it directly: `JSON.stringify()` and `res.json()` in JavaScript, `request.get_json()` and `jsonify()` in Flask.
- It represents nested data well. Our response is a list of sentences, each with its own list of errors.
- It keeps types: `null` for "no error" stays different from an empty string.
- It is independent of language and readable, so the frontend and backend can be developed and tested separately using one agreed format.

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

## Q5. Three limitations and how to improve them
**1. Pronoun errors are often missed (2 of 5 fixed).** The model sees mistakes such as *between you and I* often enough to accept them, and some cases depend on who the pronoun refers to.
*Improvement:* add rules for pronoun case after prepositions and in joined subjects, and use coreference resolution across sentences.

**2. The guard trades recall for precision.** It removed almost all unnecessary changes, but recall fell from 0.553 to 0.447 on BEA sentences. Some correct edits are lost to one fixed threshold, and others, such as *met* to *meet*, because of their ERRANT label.
*Improvement:* tune a threshold per category on a larger development set, and classify verb-form edits ourselves where ERRANT's label is too general.

**3. Performance drops on real learner text (F0.5 of 0.697 against 0.932).** Learner sentences are longer, sound less natural around the error, and include spelling and word-choice problems that we do not handle. We use a small pretrained model without fine-tuning.
*Improvement:* fine-tune on the BEA-2019 training set, try a larger model, and add a spelling step before grammar correction.

# Appendix: Installation and Running

Requires Python 3.10 or later. From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -c "import nltk; nltk.download('punkt_tab')"
python -m spacy download en_core_web_sm
python backend/app.py              # then open http://localhost:5000
```

The first run downloads the T5 model (about 250 MB). Tests: `python -m pytest tests`. Evaluation: `python evaluation/evaluate.py`. Full instructions are in `README.md`.

## Running the application in the Prayogshala lab
The application was also installed and run on a Linux machine in the BITS Pilani Prayogshala virtual lab, following the steps above. The session link in the browser address bar is hidden in these screenshots.

**1. Installing the dependencies.** `pip install -r requirements.txt` completes, the NLTK sentence tokenizer data is present, and the spaCy model `en_core_web_sm` is downloaded and installed.

![Installing dependencies in Prayogshala](screenshots/prayogshala/01_dependency_installation.png)

**2. Starting the server.** `python backend/app.py` loads the NLP models and Flask starts on http://127.0.0.1:5000. The CUDA warnings come from PyTorch: the lab's GPU driver is too old, so the model runs on the CPU. The application does not need a GPU.

![Starting the Flask server in Prayogshala](screenshots/prayogshala/02_run_app.png)

**3. Using the application.** In Firefox on the lab machine, *She go to college every day.* is corrected to *She goes to college every day.*, with the error highlighted and labelled as subject-verb agreement.

![The application running in Prayogshala](screenshots/prayogshala/03_running_app_in_prayogshala.png)
