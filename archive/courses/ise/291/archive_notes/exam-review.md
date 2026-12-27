# ISE291 exam transcription notes and answer review

Source: one 93-page student compilation of photos and screenshots of old final exams. It is not an official document. Each exam's source PDF is cut from it; phone toolbars, the cover page, repeated screenshots, one student's handwritten name and one student's score were left out.

## What is here

| Exam | Multiple choice | Written | Not included |
|---|---|---|---|
| 213 Final | 26 | – | Q18 and Q21: their figures are blank in the source |
| 222 Final (code 002) | 48 | – | Q48 and Q49: that page is missing |
| 231 Final (code 001) | 41 | – | Q42–Q50: only the graded answer letters are in the source, not the questions |
| 232 Final (version B) | 49 | – | Q25: the correct value, 5.1, is not among the choices |
| Undated final, model 1 (code 001) | 22 | 10 | – |
| Undated final, model 2 (code 002) | 30 | 8 | – |

- The term of the two undated finals is not shown in the source, so none was guessed.
- Undated model 1 merges photos of two differently numbered copies; each question appears once, so the numbering is the archive's.
- The data files of the written (notebook) problems are not available. Their solutions give the code and method, without numeric results, and the code has not been run.
- Durations are left unset. The undated papers state Part 1 + Part 2 times of 35 + 85 minutes (model 1) and 45 + 75 minutes (model 2).
- Sections are topic numbers of the Term 261 course outline; older terms may have ordered topics differently.
- **No answer key here is official**, apart from the graded key screenshots of 231. Marks on the photos are by students and were checked question by question.

## Where the archive differs from the marked answer

| Exam | Question | Marked in source | Archive answer |
|---|---|---|---|
| 213 | Q3, another name for the slope of Y on X | regression coefficient of X on Y | regression coefficient of Y on X |
| 222 | Q27, line that performs PCA | `pca.fit(num_columns)` | `pc = pca.fit_transform(df[num_columns])` |
| 231 | Q38, precision | graded key also accepts 90% (that is recall) | 78.2% only |
| 232 | Q22, best MISO coefficients | without an intercept column | with a column of ones |
| 232 | Q23, gradient descent `if` | `<=`, then update and stop | `>=`, keep old values and stop |
| 232 | Q31, decision tree | normal and sunny → No | not normal and not sunny → Yes |
| 232 | Q48, predict test clusters | fit and predict on test data | fit on training data, predict test data |
| Undated 1 | Exam performance, two-dimensional plot | mechanistic analysis (one copy) | principal component analysis |
| Undated 2 | Q10, principal components | each corresponds to one variable | PC1 may capture less than 50% |
| Undated 2 | Q11, uncorrelated, relevant inputs | LASSO / Ridge | OLS |
| Undated 2 | Q13, mean squared error | zero | 4.8 |
| Undated 2 | Q14, Ridge as α increases | coefficients increase | coefficients decrease |
| Undated 2 | Q15, NOT true about entropy | low probability implies low entropy | high probability implies high entropy |

Where the source itself shows a crossed-out answer with a correction (several 232 questions), the correction was checked and used.

## Questions worth a second look

- 222 Q9 (memory limit with big data): the marked answer, batch gradient descent, is kept; the closed-form solution is also arguable.
- 222 Q40: the paper prints two identical choices; one was removed.
- 222 Q45: the printed code needs `.loc` to run.
- 231 Q24: the paper prints `reg.alpha`; the attribute is `reg.alpha_`.
- Undated 2 Q8 (which can be true about correlation): the choice "it depicts how x is related to y" is also defensible.
- Undated 2 Q11 and Q15 depend on how the course states the rule; see the table above.
