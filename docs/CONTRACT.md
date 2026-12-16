# Shared contract (do not change without telling the team)

## REST API
`POST /correct`  `Content-Type: application/json`

Request: `{"text": "She go to college every day. They was playing cricket."}`

Response 200:
```json
{"results": [
  {"original": "She go to college every day.",
   "corrected": "She goes to college every day.",
   "error_category": "Subject-verb agreement",
   "error_span": "go",
   "explanation": "Use 'goes' instead of 'go'. The verb must agree in number and person with its subject.",
   "edits": [
     {"category": "Subject-verb agreement", "error_span": "go", "replacement": "goes",
      "start": 4, "end": 6, "corrected_start": 4, "corrected_end": 8, "explanation": "Use 'goes' instead of 'go'. ..."}
   ]}
]}
```
`edits` lists every error in the sentence, left to right. `start`/`end` are character offsets into `original` and
`corrected_start`/`corrected_end` into `corrected` (Unicode code points, not UTF-16 units); use them for highlighting, because a short span such as "a" can occur several times. `replacement` is "" when a word is removed.
`error_category` and `error_span` describe the first edit; `explanation` joins all of them.

Correct sentence: `corrected == original`, `error_category`, `error_span`, `explanation` = `null`, `edits` = `[]`.
Errors: 400 `{"error": "..."}` (bad/empty input), 413 (too long), 503 (NLP model not available), 500 (any other failure). All errors use the same JSON format.

## Error categories (exact strings)
Subject-verb agreement · Verb tense · Article/determiner error · Preposition error · Pronoun agreement · Word order · Singular/plural noun

## Python function (used by app + evaluation)
`engine.correct_sentence(sentence: str, use_guard: bool = True, mode: str = "hybrid") -> dict` (same keys as one result item)
`mode` is `"hybrid"`, `"rules"` or `"model"`.

## Test set format (`data/test_set.json`)
`[{"id", "input", "gold", "category"}]` - control sentences have `input == gold`, `category: null`.
