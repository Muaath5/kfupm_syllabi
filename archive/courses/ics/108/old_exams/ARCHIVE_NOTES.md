# ICS 108 MCQ archive

215 questions from 10 unique exams, converted from the supplied PDFs. The two uploaded 232 final Version A PDFs are byte-for-byte identical and are represented once.

## Files

Place these JSON files in `old_exams/ics_108/`.

| JSON file | Questions | Source PDF |
| --- | ---: | --- |
| [222_midterm_mcq.json](222_midterm_mcq.json) | 15 | `222ICS108MidtermExamKey.pdf` |
| [231_midterm_mcq.json](231_midterm_mcq.json) | 15 | `231ICS108MidtermExamKey (1).pdf` |
| [231_final_mcq.json](231_final_mcq.json) | 50 | `231ICS108FinalExamKey.pdf` |
| [232_midterm_mcq.json](232_midterm_mcq.json) | 15 | `232ICS108MidtermExamMCQKey.pdf` |
| [232_final_mcq.json](232_final_mcq.json) | 20 | `232ICS108FinalExamMCQVersionAKey.pdf` |
| [241_midterm_mcq.json](241_midterm_mcq.json) | 20 | `241ICS108MidtermExamKey.pdf` |
| [241_final_mcq.json](241_final_mcq.json) | 20 | `241ICS108FinalExamMCQKey.pdf` |
| [242_major2_mcq.json](242_major2_mcq.json) | 20 | `242ICS108MidtermExamMCQ-Major2.pdf` |
| [242_final_mcq.json](242_final_mcq.json) | 20 | `242ICS108FinalExamMCQ.pdf` |
| [252_final_mcq.json](252_final_mcq.json) | 20 | `252ICS108FinalExamMCQKey.pdf` |

`232_final_mcq.json` contains **Version A**. `242_major2_mcq.json` retains the “Major2” designation from the supplied filename; the cover itself says Midterm Exam.

## Format

Every file is a plain array. Each object contains `question_text`, `options`, and a zero-based `correct_index`. `question_id` is omitted. `section` and `hints` are omitted because no reliable course-section mapping or hints were supplied. `explanation` is an optional array of strings, used here to explain derived answers and selected corrections.

Question position plus one is its original MCQ number. Question order and option order are preserved, including the five-option question in the 231 midterm. The five crossed-out questions in 242 Major 2 are retained in their original positions; their independently derived answers are explicitly identified in their explanations below.

Text is Markdown. Java appears in fenced `java` code blocks; multiline output uses fenced `text` blocks. Generic type notation and output requiring literal characters use inline code. Strings may include LaTeX in the future; JSON backslashes must be escaped (for example, `"$\\frac{1}{2}$"`). No LaTeX notation was needed to reproduce these particular exams.

Only the multiple-choice parts were converted. Written/programming tasks outside those parts remain in the original PDFs. No source PDFs were edited.

## Corrections and transcription notes

These are reviewed practice copies, with the corrections authorized in this conversation. This log identifies every content correction and context clarification. Routine reflow, indentation cleanup, removal of headers/footers and answer markings, and Markdown formatting are not semantic changes. Code fragments retain the exam convention that standard imports, surrounding methods, and separate source files for public classes may be assumed when appropriate; omitted implementations are placeholders, not complete runnable programs.

The 242 final has handwritten circled answers; those marks were transcribed as the supplied selections and checked alongside the question content. They are not asserted to be an official answer key.

| Exam | MCQ | Change or review note |
| --- | ---: | --- |
| `222_midterm_mcq` | 5 | Clarified that instance members cannot be used directly without an instance reference. Static methods can access instance members through an explicit object reference; D remains the answer. |
| `222_midterm_mcq` | 15 | Changed the overbroad claim in A from "must implement comparable to compare its objects" to "can implement Comparable to define a natural ordering". This leaves the keyed C as the single false statement. |
| `231_final_mcq` | 3 | Restored the omitted final class brace; List<int> still produces the intended compilation error. |
| `231_final_mcq` | 22 | Expanded the keyed answer D from "infinite" to the precise behavior: unbounded recursion eventually causes StackOverflowError. No answer-index change. |
| `231_final_mcq` | 29 | Removed quotation marks around string elements in output options A-C. ArrayList.toString() prints string contents without quotation marks; A remains the answer. |
| `231_final_mcq` | 33 | The PDF highlights both C and D and supplies no call. Clarified that e is non-negative and the result fits in int; C (index 2) is then the single answer. Options remain unchanged. |
| `231_final_mcq` | 40 | No source option matches the output and no key is marked. Replaced D (originally "3 1 2 1 3 2 1") with "1 2 1 3 1 2 1"; correct_index is 3. |
| `231_final_mcq` | 42 | Clarified that the options count stars and ignore line breaks. The actual program prints rows of 1, 2, and 3 stars; D (six stars total) remains correct. |
| `231_final_mcq` | 43 | Reassembled the numbers in the source table into their original option rows. No answer or content change. |
| `231_final_mcq` | 47 | Clarified that map entry order is ignored because HashMap does not guarantee it. B remains the answer. |
| `231_midterm_mcq` | 12 | Restored the missing final closing brace of NetworkExample. The keyed output remains A (index 0). |
| `231_midterm_mcq` | 13 | Repeated the shared class definitions so the question works alone. Corrected the source key from D (index 3) to A (index 0); Firewall inherits Router.shutdown(). |
| `231_midterm_mcq` | 14 | Repeated the shared class definitions from Q12 so this question works independently. No answer change. |
| `231_midterm_mcq` | 15 | Transcribed the three side-by-side samples into separate code blocks. Stated the exam-era constructor rule explicitly so later Java language changes do not alter the intended answer. |
| `232_final_mcq` | 5 | Clarified that the question asks for the conventional base class for a checked exception, Exception. Throwable and Error can also be subclassed, so the original wording was overly broad. B remains the intended answer. |
| `232_final_mcq` | 6 | Removed one extra closing brace at the end of the program so the intended no-output answer C is valid. |
| `232_midterm_mcq` | 7 | Transcribed the three side-by-side samples into separate code blocks. No content or answer change. |
| `232_midterm_mcq` | 8 | Removed sentence-ending periods from output options A-C; the code prints no periods. No answer change. |
| `241_final_mcq` | 3 | Moved printed code line labels into end-of-line comments; original line numbers are preserved. |
| `241_final_mcq` | 11 | Removed two unmatched closing braces from the TreeSet statement fragment. No answer change. |
| `241_midterm_mcq` | 11 | Moved printed code line labels into end-of-line comments; original line numbers are preserved. |
| `241_midterm_mcq` | 14 | Replaced the imprecise term "default constructor" with "public no-argument constructor" to distinguish A from the private constructor in D. The compiler-generated default constructor has the accessibility of its class. |
| `242_final_mcq` | 6 | Clarified that set element order is ignored because HashSet does not guarantee iteration order. B remains the answer. |
| `242_final_mcq` | 12 | The PDF labels both the first and fourth options "a". Preserved their order as indices 0 through 3; the keyed third option remains index 2. |
| `242_major2_mcq` | 1 | Clarified the constructor requirement (public, no arguments, initializes the instance field to 10000). The original broad wording also allowed other constructors; B remains the intended answer. |
| `242_major2_mcq` | 5 | The source crosses out this question and provides no marked key. Retained its position and independently derived A (index 0). |
| `242_major2_mcq` | 6 | The source crosses out this question and provides no marked key. Retained its position and independently derived C (index 2). |
| `242_major2_mcq` | 7 | Clarified C to say an array reference is passed by value. The original phrasing could be mistaken for Java having pass-by-reference parameters. The source crosses out this question and provides no marked key. Retained its position and independently derived C (index 2). |
| `242_major2_mcq` | 8 | The source crosses out this question and provides no marked key. Retained its position and independently derived A (index 0). |
| `242_major2_mcq` | 13 | Added the missing void return type on setID and rendered its omitted body as a comment. Among the numbered lines, line 3 is the only access error. Moved printed code line labels into end-of-line comments; original line numbers are preserved. |
| `242_major2_mcq` | 14 | Clarified that the hexadecimal hash in the Object.toString output is illustrative and may vary. No option or answer change. |
| `242_major2_mcq` | 18 | Added the missing int return type on getID and clarified that the getter must be used. Direct private-field access in B is otherwise legal inside Student itself; C remains the intended answer. |
| `242_major2_mcq` | 20 | The source crosses out this question and provides no marked key. Retained its position and independently derived A (index 0). |

## Validation

All 10 files were parsed and checked for the agreed field types, absence of additional fields, expected question/option counts, nonempty text, in-range zero-based answer indices, and balanced Markdown code fences. MCQ pages were visually checked against the source layouts, including multi-column code samples and multiline answer choices.

The final automated pass checked 78 suitable Java examples using Java 21 in isolated working folders: 63 exact output matches, 9 reviewed descriptive answers, 3 expected compilation errors, and 3 expected runtime errors. Standard imports, stated context, and simple wrappers were supplied only in the verification harness. Additional focused checks confirmed the corrected 231 midterm Q13 answer and the derived 242 Major 2 array, array-dimension, overload, and variable-scope answers. These checks cover suitable self-contained examples; they do not imply that every source fragment is a complete runnable program. Conceptual questions, algorithms, and answers requiring omitted context were reviewed separately.

## Source integrity

SHA-256 hashes identify the original attachments used for this conversion.

| Source PDF | SHA-256 |
| --- | --- |
| `222ICS108MidtermExamKey.pdf` | `7b2e4a3fe43d5d818456ef5d57a1064b87e9eac4bad067af5493839f9b786ffa` |
| `231ICS108MidtermExamKey (1).pdf` | `d045a029259d7b37cf6c9a9df80f693993b2f440859fa0fa0a707612ce18fed7` |
| `231ICS108FinalExamKey.pdf` | `c97824f4660b5135e1bcef02c5be3354630c4fe845f0e7c0dae9828b5eda2656` |
| `232ICS108MidtermExamMCQKey.pdf` | `ddbe6ee064c71966a5b5ec7e6029ebb4a61ba92ddf3809e8ccecb9afb1e4fed6` |
| `232ICS108FinalExamMCQVersionAKey.pdf` | `e2ed3a2042090c44e2deb01328888cde777b9ac2c5c3aaf18d7326bffcf463ca` |
| `241ICS108MidtermExamKey.pdf` | `7e5cfb2a984c558f70c7f2ebd6d019612b9a618f38b4441b1b5747e0643ee5c7` |
| `241ICS108FinalExamMCQKey.pdf` | `ce63d681908da5827600c018bbdd0bf95147233e408484a0292a95974d63b927` |
| `242ICS108MidtermExamMCQ-Major2.pdf` | `c9df7b49fbf67032e44c8a2cf862334de6a56d6d2ad2596f7fa81d08e03e4d6f` |
| `242ICS108FinalExamMCQ.pdf` | `e5b8925b2f8ec66bd8d122d657d19d53d084b5adc77a459a3c570b7db32b5fdc` |
| `252ICS108FinalExamMCQKey.pdf` | `88fc3f4afc220e22cb8abea946da7aa6ef5194a195652aae88924b70ab9f7870` |
