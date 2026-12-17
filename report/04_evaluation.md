# Evaluation and Error Analysis (Member 4)

All figures come from `python evaluation/evaluate.py`. The full tables are in `evaluation/results/summary.md`, and the output for every sentence is in `evaluation/results/per_sentence.csv`.

## 1. Test data
| Set | Contents | Purpose |
|---|---|---|
| `data/test_set.json` | 39 incorrect + 14 correct sentences, 7 categories | Main evaluation |
| `data/hard_controls.json` | 40 correct sentences with difficult structures (subjunctive, inversion, collective nouns) | Overcorrection |
| `data/bea_samples_reviewed.json` | 69 real learner sentences and their corrected versions | Realistic text |

The hard controls were written before any configuration was run on them. The BEA samples were used to choose the model and the guard threshold, so results on them are slightly optimistic. Some of our rules also cover common textbook mistakes that occur in the test set, such as *interested on*, so the test set favours the rules.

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

## Q5. Three limitations and how to improve them
**1. Pronoun errors are often missed (2 of 5 fixed).** The model sees mistakes such as *between you and I* often enough to accept them, and some cases depend on who the pronoun refers to.
*Improvement:* add rules for pronoun case after prepositions and in joined subjects, and use coreference resolution across sentences.

**2. The guard trades recall for precision.** It removed almost all unnecessary changes, but recall fell from 0.553 to 0.447 on BEA sentences. Some correct edits are lost to one fixed threshold, and others, such as *met* to *meet*, because of their ERRANT label.
*Improvement:* tune a threshold per category on a larger development set, and classify verb-form edits ourselves where ERRANT's label is too general.

**3. Performance drops on real learner text (F0.5 of 0.697 against 0.932).** Learner sentences are longer, sound less natural around the error, and include spelling and word-choice problems that we do not handle. We use a small pretrained model without fine-tuning.
*Improvement:* fine-tune on the BEA-2019 training set, try a larger model, and add a spelling step before grammar correction.
