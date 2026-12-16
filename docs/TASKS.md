# Task checklists

## Member 1 - Data & preprocessing (Task 1, 1 mark)
- [x] Download BEA-2019 (https://github.com/chrisjbryant/doc-gec) and describe it (size, format, error types)
- [x] Pick >=4 categories; extract sample sentence pairs per category into `data/`
- [x] Replace regex splitter in `backend/preprocess.py` with nltk/spaCy; keep tense/articles/number/word order intact
- [x] Expand `data/test_set.json` to **30+** sentences: unseen errors across categories + >=8 correct controls
- [x] Write report: dataset description + preprocessing section
- [x] Support Member 2 with category mapping / rules

## Member 2 - NLP engine & backend (Task 2, 3 marks)
- [x] Choose approach (suggest hybrid: LanguageTool + T5/Gramformer + rules); document limits
- [x] Implement real `engine.correct_sentence` (detect, classify >=4 categories, correct)
- [x] Overcorrection guard (`use_guard`): e.g. only accept edits when detector flags error / LM-score or edit-distance threshold
- [x] Context-dependent fix (e.g. "I have seen him yesterday" -> "I saw him yesterday")
- [x] Harden `POST /correct` validation; state clearly: pretrained inference vs fine-tuning
- [x] Report: Flask API, NLP model, Q1, Q3, Q4

## Member 3 - Frontend (Task 3, 3 marks) + report assembly
- [x] Polish UI: input, Check Grammar, Clear, original/corrected/category/explanation
- [x] Word-level highlighting of wrong vs corrected parts (diff)
- [x] Error handling: empty input, invalid JSON, backend down (partly stubbed already)
- [x] Responsive layout; develop with `USE_MOCK = true` if backend not ready
- [x] Take full application screenshots (incl. correct-sentence and error states)
- [x] Report: frontend section, Q2
- [ ] Assemble final report (incl. problem definition, architecture diagram)

## Member 4 - Evaluation (Task 4, 2 marks)
- [ ] Add ERRANT P / R / F0.5 + GLEU (or exact match); justify metric choice
- [ ] Compare >=2 configs (guard on/off, LanguageTool vs T5, rules vs model); results table
- [ ] Overcorrection rate on control sentences; suggest mitigations
- [ ] >=3 failure cases: missed error, meaning-changing fix, unnecessary correction, with reasons
- [ ] Report: evaluation, failure analysis, limitations, Q5
