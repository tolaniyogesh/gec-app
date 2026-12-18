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
