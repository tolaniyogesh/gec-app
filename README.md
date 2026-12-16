# Grammar Error Correction (GEC) Web Application

A web app that detects, classifies and corrects English grammar errors.
**Frontend:** HTML/CSS/JavaScript · **Backend:** Python Flask REST API · **NLP engine:** hybrid (context-aware rules + pretrained T5 + overcorrection guard) - see "Approach" below.

## Features
- Enter sentences or paragraphs, click **Check Grammar**, view original vs corrected text
- Error highlighting, error category, correction + explanation
- Overcorrection prevention (correct sentences are left unchanged)
- Evaluation on 30+ sentences (precision, recall, F0.5, GLEU / exact match)

## Project structure
```
gec-app/
├── backend/
│   ├── app.py            # Flask app, POST /correct, serves frontend
│   ├── engine.py         # NLP correction engine: correct_sentence()
│   ├── rules.py          # context-aware grammar rules (spaCy parse)
│   ├── preprocess.py     # cleaning + sentence tokenization
│   └── categories.py     # 7 error categories + ERRANT-label mapping
├── frontend/             # index.html, style.css, script.js
├── data/                 # test_set.json (53 sentences incl. controls), 40 hard controls, BEA-2019 samples + stats
├── tools/                # BEA-2019 sample extraction + review, guard tuning
├── tests/                # dataset, preprocessing, engine and API tests
├── evaluation/evaluate.py
├── docs/CONTRACT.md      # API + data contract (shared by everyone)
├── docs/TASKS.md         # per-member checklists
├── report/               # technical report + screenshots
└── requirements.txt
```

## Installation
Requires Python 3.10+ (tested on 3.12, macOS).
```bash
git clone <repo-url> && cd gec-app
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -c "import nltk; nltk.download('punkt_tab')"   # once, for the nltk sentence tokenizer
python -m spacy download en_core_web_sm                # once, for the rules and ERRANT
```
The first run downloads the T5 model (about 250 MB) from Hugging Face, so it needs internet once.

## Run
```bash
python backend/app.py
```
Open http://localhost:5000. On macOS, AirPlay Receiver often occupies port 5000; use another port instead:
```bash
PORT=5001 python backend/app.py
```

## API
`POST /correct` with `Content-Type: application/json`
```bash
curl -X POST http://localhost:5000/correct \
  -H "Content-Type: application/json" \
  -d '{"text": "She go to college every day. They was playing cricket."}'
```
Response:
```json
{"results": [
  {"original": "She go to college every day.", "corrected": "She goes to college every day.",
   "error_category": "Subject-verb agreement", "error_span": "go",
   "explanation": "Use 'goes' instead of 'go'. The verb must agree in number and person with its subject.",
   "edits": [{"category": "Subject-verb agreement", "error_span": "go", "replacement": "goes",
              "start": 4, "end": 6, "corrected_start": 4, "corrected_end": 8, "explanation": "..."}]}
]}
```
Errors return `{"error": "..."}` with status 400 (empty/invalid), 413 (too long) or 503 (NLP model not installed). Full contract: [docs/CONTRACT.md](docs/CONTRACT.md).

## Tests and data tools
```bash
python -m pytest tests
python tools/tune_guard.py        # how the guard threshold was chosen (BEA samples only)
# regenerate BEA-2019 samples (download wi+locness_v2.1.bea19.tar.gz from cl.cam.ac.uk/research/nl/bea2019st first)
python -I tools/extract_bea_samples.py <path>/wi+locness/m2/ABCN.dev.gold.bea19.m2
python -I tools/review_bea_samples.py
```

## Evaluation
```bash
python evaluation/evaluate.py
```
Compares five configurations (rules, T5 and hybrid, with and without the guard) and writes `evaluation/results/summary.md` and
`evaluation/results/per_sentence.csv`. It takes about three minutes on an Apple M3. Final system (hybrid + guard):

| Data | Precision | Recall | F0.5 |
|---|---|---|---|
| Our test set (53 sentences) | 0.971 | 0.805 | 0.932 |
| BEA-2019 learner sentences (69) | 0.810 | 0.447 | 0.697 |

It changed 1 of 123 correct sentences. Analysis: [report/04_evaluation.md](report/04_evaluation.md).

## Approach
- **Model / libraries:** `Unbabel/gec-t5_small` (T5, Apache-2.0), spaCy, ERRANT, and our own rules in `backend/rules.py`.
- **Pretrained inference only.** We did not train or fine-tune any model. BEA-2019 samples were used only to choose the model and the guard threshold.
- **Overcorrection guard:** keeps a model edit only if it belongs to one of the 7 categories and raises the model's log-probability by at least `GUARD_MARGIN`.
- **Limitations:** spelling, punctuation and word choice are out of scope; each sentence is checked on its own; some pronoun errors are missed. Details: [report/02_backend_and_nlp_engine.md](report/02_backend_and_nlp_engine.md).

## Team & ownership
| Member | Area | Files | Report sections |
|---|---|---|---|
| 1 | Dataset & preprocessing | `data/`, `backend/preprocess.py` | Dataset, preprocessing |
| 2 | Backend & NLP engine | `backend/app.py`, `backend/engine.py`, `backend/rules.py` | Flask API, NLP model, Q1, Q3, Q4 |
| 3 | Frontend & integration | `frontend/` | Frontend, Q2, final report assembly |
| 4 | Evaluation & analysis | `evaluation/` | Evaluation, failure cases, limitations, Q5 |

Checklists: [docs/TASKS.md](docs/TASKS.md).

### Working agreements
- Don't change the API/data contract without telling everyone.
- Each member works on their own files on their own git branch; open a PR into `main`.
- Frontend can use `USE_MOCK = true` in `frontend/script.js` until the backend is ready.
- Evaluation calls `engine.correct_sentence(sentence, use_guard=True)` - keep that signature. `mode="rules"`, `"model"` or `"hybrid"` (default) selects the configuration to compare.

## Submission checklist
- [x] Flask backend source
- [x] HTML/CSS/JS frontend
- [x] Application screenshots (error, correct-sentence, empty-input and backend-down states)
- [x] Evaluation results for 30+ sentences (with comparison table)
- [ ] Technical report (all sections + Q1-Q5)
- [ ] This README with install/run instructions
