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
   "explanation": "Third-person singular subject needs 'goes'."}
]}
```
Correct sentence: `corrected == original`, `error_category`, `error_span`, `explanation` = `null`.
Errors: 400 `{"error": "..."}` (bad/empty input), 413 (too long).

## Error categories (exact strings)
Subject-verb agreement · Verb tense · Article/determiner error · Preposition error · Pronoun agreement · Word order · Singular/plural noun

## Python function (used by app + evaluation)
`engine.correct_sentence(sentence: str, use_guard: bool = True) -> dict` (same keys as one result item)

## Test set format (`data/test_set.json`)
`[{"id", "input", "gold", "category"}]` - control sentences have `input == gold`, `category: null`.
