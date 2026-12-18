# Limitations and Future Improvements

The figures below come from the evaluation section. The test sets are small, so they show tendencies rather than precise rates.

## 1. Limitations
| Limitation | Evidence |
|---|---|
| **Lower performance on real learner text.** Learner sentences are longer, contain several errors, and include spelling and word-choice problems. | F0.5 is 0.932 on the test set but 0.697 on 69 BEA-2019 sentences. |
| **The guard trades recall for precision.** One fixed threshold rejects some correct edits. | On BEA sentences, recall falls from 0.553 to 0.447 with the guard, while precision rises from 0.737 to 0.810. |
| **The guard measures confidence, not meaning.** It cannot stop an edit that the model is confidently wrong about. | *She is married with two children* becomes *married to two children* (gain 2.51; the threshold is 1.0). |
| **Pronoun errors are often missed.** Some depend on who the pronoun refers to, and some wrong forms are common in real English. | 2 of 5 pronoun errors fixed; *Between you and I* is not corrected. |
| **Errors outside the seven categories are not corrected.** Spelling, punctuation and word choice are filtered out by the guard. | For example, *practice* → *go* is rejected as a word-choice change. |
| **ERRANT labels can be wrong.** A wrong label can make the guard reject a correct edit. | *We will met him* is not corrected, because spaCy misreads *met* and ERRANT labels the edit as a change of verb. |
| **Each sentence is checked on its own.** Errors that depend on an earlier sentence are missed. | Design limitation; not measured. |
| **The rules cover few patterns.** They work only on general patterns and a short list of word-preposition pairs. | Rules alone fix 12 of 39 test errors and none of the BEA errors. |
| **A small pretrained model, used without fine-tuning.** | `Unbabel/gec-t5_small`, 242 MB, inference only. |

## 2. Future improvements
1. **Fine-tune the model** on the BEA-2019 training data, including many correct sentences, so that it learns both to correct errors and to copy correct text.
2. **Try a larger model** and compare it on the same data. The comparison in the backend section showed that a larger model is not automatically better, so this must be measured.
3. **Add an independent check of each edit,** for example a second model that must agree, to catch confident but wrong edits such as *married to two children*.
4. **Use a separate guard threshold for each category,** tuned on a larger development set.
5. **Classify verb-form edits directly** instead of relying on ERRANT's label, so that edits such as *met* → *meet* are not lost.
6. **Add rules for pronoun case,** for example after prepositions and in joined subjects, and use coreference resolution across sentences.
7. **Add a spelling step** before grammar correction, since spelling errors confuse the model.
8. **Show low-confidence edits as suggestions** that the user can accept or reject, instead of applying them.
9. **Evaluate on more data,** with more than one correct answer per sentence, because a single gold answer slightly underestimates the system.
