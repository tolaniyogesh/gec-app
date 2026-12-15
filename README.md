# Grammar Error Correction (GEC) Web Application

A web app that detects, classifies and corrects English grammar errors.
**Frontend:** HTML/CSS/JavaScript · **Backend:** Python Flask REST API · **NLP engine:** hybrid (rule-based + pretrained model) - see "Approach" below (to be finalised by Member 2).

> Status: scaffold. `backend/engine.py` is currently a small rule-based stub so the app runs end to end. Replace it with the real engine.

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
│   ├── preprocess.py     # cleaning + sentence tokenization
│   └── categories.py     # 7 error categories + ERRANT-label mapping
├── frontend/             # index.html, style.css, script.js
├── data/                 # test_set.json (53 sentences incl. controls), BEA-2019 samples + stats
├── tools/                # BEA-2019 sample extraction + review scripts
├── tests/                # preprocessing + dataset tests
├── evaluation/evaluate.py
├── docs/CONTRACT.md      # API + data contract (shared by everyone)
├── docs/TASKS.md         # per-member checklists
├── report/               # technical report + screenshots
└── requirements.txt
```

## Installation
Requires Python 3.10+.
```bash
git clone <repo-url> && cd gec-app
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -c "import nltk; nltk.download('punkt_tab')"   # once, for the nltk sentence tokenizer
```
Extra setup added by the engine (e.g. LanguageTool needs Java; T5/transformers downloads model weights on first run) is listed in `requirements.txt` comments - update this section when you add it.

## Run
```bash
python backend/app.py
```
Open http://localhost:5000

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
   "explanation": "Third-person singular subject needs 'goes'."}
]}
```
Errors return `{"error": "..."}` with status 400 (empty/invalid) or 413 (too long). Full contract: [docs/CONTRACT.md](docs/CONTRACT.md).

## Tests and data tools
```bash
python tests/test_data_and_preprocess.py
# regenerate BEA-2019 samples (download wi+locness_v2.1.bea19.tar.gz from cl.cam.ac.uk/research/nl/bea2019st first)
python -I tools/extract_bea_samples.py <path>/wi+locness/m2/ABCN.dev.gold.bea19.m2
python -I tools/review_bea_samples.py
```

## Evaluation
```bash
python evaluation/evaluate.py
```
Reports metrics on `data/test_set.json` for each configuration (e.g. overcorrection guard on/off). Results and analysis go in `report/`.

## Approach (fill in)
- Model / library used: _TBD (Member 2)_
- **Pretrained inference only or fine-tuned?** _State explicitly._
- Overcorrection guard: _TBD_
- Limitations: _TBD_

## Team & ownership
| Member | Area | Files | Report sections |
|---|---|---|---|
| 1 | Dataset & preprocessing | `data/`, `backend/preprocess.py` | Dataset, preprocessing |
| 2 | Backend & NLP engine | `backend/app.py`, `backend/engine.py` | Flask API, NLP model, Q1, Q3, Q4 |
| 3 | Frontend & integration | `frontend/` | Frontend, Q2, final report assembly |
| 4 | Evaluation & analysis | `evaluation/` | Evaluation, failure cases, limitations, Q5 |

Checklists: [docs/TASKS.md](docs/TASKS.md).

### Working agreements
- Don't change the API/data contract without telling everyone.
- Each member works on their own files on their own git branch; open a PR into `main`.
- Frontend can use `USE_MOCK = true` in `frontend/script.js` until the backend is ready.
- Evaluation calls `engine.correct_sentence(sentence, use_guard=True)` - keep that signature.

## Submission checklist
- [ ] Flask backend source
- [ ] HTML/CSS/JS frontend
- [ ] Application screenshots (error, correct-sentence, empty-input and backend-down states)
- [ ] Evaluation results for 30+ sentences (with comparison table)
- [ ] Technical report (all sections + Q1-Q5)
- [ ] This README with install/run instructions
