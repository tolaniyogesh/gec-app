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
