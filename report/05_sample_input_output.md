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
