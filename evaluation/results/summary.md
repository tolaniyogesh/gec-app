# Evaluation results

## Test set (39 incorrect + 14 correct sentences)

| Configuration | TP | FP | FN | Precision | Recall | F0.5 | Exact match |
|---|---|---|---|---|---|---|---|
| Rules only | 12 | 0 | 29 | 1.000 | 0.293 | 0.674 | 26/53 (49.1%) |
| T5 only, no guard | 34 | 2 | 7 | 0.944 | 0.829 | 0.919 | 48/53 (90.6%) |
| T5 only + guard | 32 | 2 | 9 | 0.941 | 0.780 | 0.904 | 46/53 (86.8%) |
| Hybrid, no guard | 35 | 1 | 6 | 0.972 | 0.854 | 0.946 | 49/53 (92.5%) |
| Hybrid + guard (final) | 33 | 1 | 8 | 0.971 | 0.805 | 0.932 | 47/53 (88.7%) |

## Incorrect test sentences fixed exactly, by category

| Category | Rules only | T5 only, no guard | T5 only + guard | Hybrid, no guard | Hybrid + guard (final) |
|---|---|---|---|---|---|
| Subject-verb agreement | 4/9 | 8/9 | 8/9 | 9/9 | 9/9 |
| Verb tense | 2/5 | 5/5 | 4/5 | 5/5 | 4/5 |
| Article/determiner error | 2/4 | 3/4 | 3/4 | 3/4 | 3/4 |
| Preposition error | 4/6 | 6/6 | 6/6 | 6/6 | 6/6 |
| Pronoun agreement | 0/5 | 3/5 | 2/5 | 3/5 | 2/5 |
| Word order | 0/5 | 5/5 | 5/5 | 5/5 | 5/5 |
| Singular/plural noun | 0/5 | 4/5 | 4/5 | 4/5 | 4/5 |
| **All** | 12/39 | 34/39 | 32/39 | 35/39 | 33/39 |

Correct category label on the fixed sentences: Rules only: 12/12, T5 only, no guard: 33/34, T5 only + guard: 32/32, Hybrid, no guard: 34/35, Hybrid + guard (final): 33/33.

## Overcorrection: correct sentences that were changed

| Configuration | Test-set controls | Hard controls | BEA corrected sentences* |
|---|---|---|---|
| Rules only | 0/14 (0.0%) | 0/40 (0.0%) | 0/69 (0.0%) |
| T5 only, no guard | 0/14 (0.0%) | 1/40 (2.5%) | 10/69 (14.5%) |
| T5 only + guard | 0/14 (0.0%) | 0/40 (0.0%) | 1/69 (1.4%) |
| Hybrid, no guard | 0/14 (0.0%) | 1/40 (2.5%) | 10/69 (14.5%) |
| Hybrid + guard (final) | 0/14 (0.0%) | 0/40 (0.0%) | 1/69 (1.4%) |

## BEA-2019 reviewed samples* (69 incorrect sentences)

| Configuration | TP | FP | FN | Precision | Recall | F0.5 | Exact match |
|---|---|---|---|---|---|---|---|
| Rules only | 0 | 0 | 76 | 1.000 | 0.000 | 0.000 | 0/69 (0.0%) |
| T5 only, no guard | 42 | 15 | 34 | 0.737 | 0.553 | 0.691 | 34/69 (49.3%) |
| T5 only + guard | 34 | 8 | 42 | 0.810 | 0.447 | 0.697 | 32/69 (46.4%) |
| Hybrid, no guard | 42 | 15 | 34 | 0.737 | 0.553 | 0.691 | 34/69 (49.3%) |
| Hybrid + guard (final) | 34 | 8 | 42 | 0.810 | 0.447 | 0.697 | 32/69 (46.4%) |

\* The model and the guard threshold were chosen on the BEA samples, so those figures are slightly optimistic.
