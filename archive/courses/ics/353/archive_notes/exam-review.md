# ICS353 exam coverage and source notes

| Exam | Interactive MCQs | Written output | Printed duration | Key |
| --- | ---: | ---: | ---: | --- |
| Final (181) | 15 | 9 | 150 min | derived |
| Quiz 1 (221) | 7 | 3 | Fall 2022-23 | printed |
| Quiz 2 (221) | 5 | 2 | Fall 2022-23 | printed |
| Quiz 3 (221) | 7 | 3 | Fall 2022-23 | printed |
| Quiz 4 (221) | 5 | 2 | Fall 2022-23 | printed |
| Quiz 5 (221) | 6 | 2 | Fall 2022-23 | printed |
| Quiz 6 (221) | 7 | 2 | Fall 2022-23 | printed |
| Quiz 1 (201) | 5 | 3 | Fall 2020-21 | printed |
| Quiz 2 (201) | 6 | 3 | Fall 2020-21 | printed |
| Quiz 3 (201) | 5 | 2 | Fall 2020-21 | printed |
| Quiz 4 (201) | 6 | 2 | Fall 2020-21 | printed |
| Quiz 5 (201) | 5 | 2 | Fall 2020-21 | printed |

**Printed** means the supplied PDF includes the official key and is archived as the **Solution PDF**. **Derived** means the supplied PDF has no key, so the answers were worked out by the transcriber and each one says so. The paper is archived as the **Source PDF**.

- **Final (181)**: No key in the supplied paper; answers by the transcriber.

Method and caveats:

- The original multi-answer multiple-choice questions allow more than one correct choice. In the interactive version each becomes a single-answer question with the correct combination as one choice.
- The true/false questions in the paper ask for a correction of each false statement. The interactive version keeps only the true/false decision and the corrections appear in the explanations.
- Dynamic programming, activity selection, Prim's algorithm, the NP-completeness questions and the Turing machine trace are in the written output. All solutions are derived by the transcriber, because the paper has no key.
- The statements for Q2 parts (c), (d) and (g) are garbled in the PDF text layer. They are read as $2^n$ for (c) and (d) and as class P for the intended answer of (g). Part (b) is true as a lower bound.

## Quizzes (201 and 221)

- The quizzes are archived as exam type **Quiz N** (files `<term>_quizN_mcq.json` and `<term>_quizN_written.json`). The original PDFs and images stay in the **Old quizzes** tab.
- **221 quizzes** (Fall 2022-23, six quizzes) have typed questions with a typed and handwritten key. The written file holds every question with its key. Where a question asked for a drawing, the key's answer is given as a table or list.
- **201 quizzes** (Fall 2020-21, five quizzes) have the question statements in image files and handwritten solutions as scanned PDFs. They were transcribed by hand from those images.
- The interactive multiple-choice questions are derived by the transcriber from each quiz question, using the key's result as the correct answer and plausible wrong results as choices. Where a result could be checked by running the algorithm (insertion sort, heap insert and delete, knapsack, LCS, Floyd, radix sort, Horner, the parallel rank sort, SAT assignments), it was recomputed and agrees with the key.
- Quiz 3 (201) quick sort: the key's intermediate arrays are copied as printed. The order inside a partition depends on the split procedure, so the multiple-choice questions ask only about the first split and about which elements end up on each side of a pivot.
- Quiz 4 (221) LCS: the longest common subsequence is not unique. The key gives `zyzyx` and the multiple-choice question offers only strings that are not common subsequences of length 5 as wrong choices.
- Graph drawings in the key (vertex cover graphs in the 201 and 221 NP-completeness quizzes, the Floyd graph) are described in text or tables instead of reproduced.
