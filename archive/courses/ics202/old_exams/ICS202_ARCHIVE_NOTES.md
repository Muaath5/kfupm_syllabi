# ICS 202 archive notes

Converted the eight supplied PDFs into **191 MCQs, 13 written questions, and 10 programming questions**, in **15 JSON files**, plus 40 diagram images. Question and option order are retained within each MCQ paper. The 241 midterm exam and its separately uploaded solution were combined into one set for that term.

## Installation

Place the JSON files in `old_exams/ics_202/`. Extract `ics_202_assets.zip` **beside the JSON files**, so the result includes `old_exams/ics_202/assets/...`. Keep that directory structure when copying the archive to GitHub Pages. The assets ZIP contains images only; written/programming questions and their solutions are in their separate JSON files.

Markdown image URLs are relative to the JSON file. A website renderer should resolve each image URL against the URL of its source JSON file (for example, `new URL(imagePath, examJsonUrl)`), rather than against an unrelated exam-page URL. Math uses LaTeX delimiters `$...$` and `$$...$$`; Java uses fenced `java` blocks.

## Format

MCQ files use the agreed plain array of objects with `question_text`, `options`, and zero-based `correct_index`. There is no `question_id`. The optional `explanation` array is used for independently derived answers or corrections. `section` and `hints` are omitted because no reliable syllabus-section mapping or hints were supplied.

Written and programming files are separate plain arrays. Each object has exactly two fields: `question_text` and `solution`, both Markdown/LaTeX strings. Original problem headings are kept in question_text, because splitting categories changes array positions. The unnumbered 232 problem-solving tasks are labeled by their order of appearance. Mixed Q6 in the 242 midterm is split into programming Q6a and written Q6b.

## Files and original problem mapping

| File | Entries | Original questions / version |
| --- | ---: | --- |
| [231_final_mcq.json](231_final_mcq.json) | 24 | Version A, MCQs 1-24 |
| [231_midterm_mcq.json](231_midterm_mcq.json) | 30 | Version A, Part II MCQs 1-30 |
| [231_midterm_programming.json](231_midterm_programming.json) | 3 | Part I Q1, Q3, Q4 |
| [231_midterm_written.json](231_midterm_written.json) | 1 | Part I Q2 |
| [232_final_mcq.json](232_final_mcq.json) | 25 | Version A, MCQs 1-25 |
| [232_midterm_mcq.json](232_midterm_mcq.json) | 25 | Concept version, MCQs 1-25 (explicit per-question keys) |
| [232_midterm_programming.json](232_midterm_programming.json) | 1 | Problem-solving task 4 |
| [232_midterm_written.json](232_midterm_written.json) | 3 | Problem-solving tasks 1, 2, 3 |
| [241_final_mcq.json](241_final_mcq.json) | 37 | Version D, MCQs 1-37 |
| [241_midterm_mcq.json](241_midterm_mcq.json) | 25 | Version A, Part I MCQs 1-25 |
| [241_midterm_programming.json](241_midterm_programming.json) | 3 | Part II Q1, Q2, Q6 |
| [241_midterm_written.json](241_midterm_written.json) | 4 | Part II Q3, Q4, Q5, Q7 |
| [242_midterm_mcq.json](242_midterm_mcq.json) | 25 | Version A, Part I MCQs 1-25 |
| [242_midterm_programming.json](242_midterm_programming.json) | 3 | Part II Q3, Q6a, Q7 |
| [242_midterm_written.json](242_midterm_written.json) | 5 | Part II Q1, Q2, Q4, Q5, Q6b |

The three final-exam uploads contain MCQ booklets only. No written or programming final questions were supplied, so no corresponding final files were fabricated. The 231 final's answer table has a blank Q25 row, but the booklet contains only 24 actual questions.

## Source files

| Upload | Use |
| --- | --- |
| `231ICS202Final_MCQ_Exam_with_Key.pdf` | 231 final MCQs and Version A key |
| `231ICS202Midterm-Solution(1).pdf` | 231 midterm questions, solutions, and marked MCQs |
| `232ICS202Final_MCQ_Exam_with_Key.pdf` | 232 final Version A questions and the matching column of the multi-version key |
| `232ICS202Midterm-Solution.pdf` | 232 problem-solving tasks and concept-version MCQs with explicit keys |
| `241ICS202Final_MCQ_Exam_with_Key.pdf` | **Version D** final questions and matching cover key |
| `241ICS202Midterm-Exam(1).pdf` | 241 midterm question paper |
| `241ICS202Midterm-Solution.pdf` | Matching 241 Version A MCQ key and written/programming solutions |
| `242ICS202Midterm-Solution.pdf` | 242 Version A questions, highlighted MCQs, and problem-solving solutions |

## Corrections and clarifications

These are reviewed practice copies. The original PDFs were left unchanged. The following table distinguishes transcription/layout work, extra assumptions needed for standalone practice, and changes to defective source answers or solutions. Source questions may follow course-specific data-structure conventions; stated conventions are included in the relevant question rather than silently assumed.

| File / exam | Original question | Change |
| --- | --- | --- |
| `231_midterm_mcq` | 2 | Corrected the marked C to A; stated the usual nonnegative-cost assumption. B and C are valid lower bounds for a sum of nonnegative cost functions. |
| `231_midterm_mcq` | 5 | Declared the loop variables i and j and stated n is a power of two, matching the exact summation options. |
| `231_midterm_mcq` | 6 | Corrected E to D after tracing the two assignments against the diagram. |
| `231_midterm_mcq` | 8 | Corrected A to B by tracing the queue-to-stack and stack-to-queue transfers. |
| `231_midterm_mcq` | 13 | Corrected B to E and clarified repeated deletions, including reference maintenance; one extra cached predecessor does not solve arbitrary repeated tail deletion. |
| `231_midterm_mcq` | 15 | Completed the missing semicolon/declaration for i in the image snippet; traversal logic is unchanged. |
| `231_midterm_mcq` | 24 | Clarified option B from "any single statement" to a dominant basic statement; an arbitrary non-dominant statement cannot establish the whole algorithm complexity. E remains the intended answer. |
| `231_midterm_mcq` | 29 | No marked option was found. Independently derived D by tracing the two-stack permutations. |
| `232_midterm_mcq` | 20 | Added braces around the outer loop so its print statement has access to i; the source image places it outside i's scope. The auxiliary-space answer remains Theta(m). |
| `232_midterm_mcq` | 23 | Declared val1, val2, and val3 as local ints in the transcribed image snippet. The recurrence counts two additions, matching C. |
| `232_midterm_mcq` | 12 | Stated the queue indexing convention needed for the supplied front=1, rear=3 answer. The original question omits the initial index convention. |
| `241_midterm_mcq` | 15 | Restored the code punctuation from the visual listing and stated the power-of-two assumption used by the exact summation options. |
| `241_midterm_mcq` | 12 | Changed A from an unconditional "have less code" claim to "can express some problems with less code"; recursion is not guaranteed to use fewer lines for every problem. |
| `242_midterm_mcq` | 7-8 | Repeated the shared tree in both questions so either can be practiced independently. |
| `242_midterm_mcq` | 9 | Replaced the redundant pointer-box image with the exact stated node order and last reference; completed the missing semicolon/declaration for i. |
| `242_midterm_mcq` | 13 | Replaced the arrow-only position marker with an explicit description of the same opening bracket; added bottom-first stack order. |
| `242_midterm_mcq` | 17 | Corrected A from most-significant to least-significant digit and clarified B does not change the digit-loading order. Corrected the highlighted B to A for the usual column-addition algorithm. |
| `231_final_mcq` | 9 | Restored hidden text of a visually blanked-out question. Independently derived D; no source key is supplied. |
| `231_final_mcq` | 10 | Removed the incorrect "not" from E, which otherwise made both A and E false. The source-keyed A remains the single false statement. |
| `231_final_mcq` | 15 | The original D states the true per-level 2^h formula, despite being keyed as incorrect. Replaced D with the false total-node claim 2^h so the intended keyed answer is unambiguous; the actual total is 2^(h+1)-1. |
| `231_final_mcq` | 17 | Reconstructed the visually blanked-out B+ tree from its recoverable text and structure. Stated the usual minimum leaf occupancy. Derived A independently (8 nodes become 7). |
| `232_final_mcq` | 1 | Requested a bound solely in n to distinguish the keyed Theta(n^2) from the equivalent Theta(n^2+m) for a simple graph. |
| `232_final_mcq` | 2-3 | Repeated the shared hash-table diagram in both questions. |
| `232_final_mcq` | 4 | Clarified A to exclude propagation above the leaf. The original "or" overlapped E's "and/or" wording; E remains the general deletion outcome. |
| `241_final_mcq` | 26-27 | Repeated the shared table and hash/probe rules. Stated the duplicate-checking insertion convention required by the source answers (7 inspected positions, insertion at 7). |
| `231_midterm_programming` | 3 | Reflowed the supplied case-by-case removeEven solution into equivalent link updates, and stated the access assumption required by the supplied DLL reference sheet. |
| `232_midterm_written` | 3 | Corrected the exact result from n log n to n+n log n, using the supplied base case T(1)=1. |
| `241_midterm_programming` | 1 | The question says to remove odd values, but its name, example and solutions retain odd values. Corrected the wording to match them. Repaired the supplied solutions' NULL spelling, missing syntax, unconditional advances, and premature return, which could skip consecutive even nodes or dereference null. |
| `241_midterm_programming` | 2 | Made the terminal-dummy convention explicit because Homework 2 is not supplied. Restored the missing parameter type and semicolon in the source solution; the dummy is excluded. |
| `242_midterm_written` | 1 | Recreated the source expression tree as a clean diagram. Distinguished an inorder token sequence from a fully parenthesized expression so the tree meaning is preserved. |
| `242_midterm_written` | 5 | Stated n>=2 for part (b). The source says a power of two but n=1 is odd and does not execute Statement 1. |
| `242_midterm_written` | 6b | Corrected the source stack trace (12-5=7, not 5) and final result (22, not 20). The infix expression is unchanged. |
| `242_midterm_programming` | 7 | Rewrote the source algorithm equivalently to handle the tail in the same loop, normalized NULL to null, and corrected the inconsistent CLLNode/DLLNode type spelling in the supplied node declaration. |
| `231_final_mcq` | 14 | Stated right-height minus left-height, the sign convention used by the source key D (+1). The opposite convention would give C (-1). |
| `231_final_mcq` | 6 | Stated that the graph is connected so Kruskal produces a spanning tree rather than a spanning forest. |
| `241_final_mcq` | 21 | Clarified that the question asks for the source-removal criterion in Kahn's algorithm. The original broad necessary-condition wording also admits the existence of a sink in every remaining DAG. |
| `241_final_mcq` | 16 | Specified unsorted lists, duplicate checks, and worst-case costs. Without these conventions, the original claim about matrix insertion being more efficient is ambiguous. |
| `231_final_mcq` | 23 | Specified longest proper border. A, AA, and AAA are all proper borders; the keyed C is the longest one. |
| `231_final_mcq` | 18 | Specified the shifted next[0]=-1 convention, which differs from the conventional zero-based lps array despite the source using both names. |
| `232_final_mcq` | 11 | Specified the shifted next[0]=-1 convention, which differs from the conventional zero-based lps array despite the source using both names. |
| `241_final_mcq` | 36 | Specified the shifted next[0]=-1 convention, which differs from the conventional zero-based lps array despite the source using both names. |
| `241_final_mcq` | 31 | Specified lower-frequency child on the left. Labeling left/right edges alone does not fix Huffman codewords without the merge child-order convention; i remains 11 under this convention. |
| `231_midterm_mcq` | 3 | Used tight Theta costs in place of overlapping Big-O upper bounds; O(1) is also O(n), so literal source wording admitted extra true options. |
| `231_final_mcq` | all | The answer table has a blank row 25, but the supplied booklet ends at Q24. Archived all 24 actual questions; no Q25 was invented. |
| `241_final_mcq` | all | The supplied booklet is Version D, despite the generic filename. Used its matching cover key; all choices are A except Q10 (D). |

Routine reflow, removal of cover/header/footer material and answer markings, font normalization, and Markdown/LaTeX transcription are not listed individually. Some source code fragments have printed line numbers, omitted class bodies, course-specific stack/queue types, or surrounding imports; those are exam context, not a claim that every fragment is a complete Java program. Standard imports and surrounding class definitions are assumed where needed. Separate public classes are assumed to be in separate files.

Trees and graphs were extracted from the supplied PDF images or rendered from their original page regions. Image-only Java snippets were transcribed into editable code. The cancelled 231 Q17 B+ tree and the written solution trees were reconstructed from their recoverable keys/structure to make them legible; their contents were checked against the supplied material. The two visually blanked-out 231 questions have no source key; their explanations clearly identify the restored material and independently derived answers.

## Verification

- Parsed and schema-checked all 15 JSON arrays; required fields, allowed fields, string/array types, and expected entry counts pass.
- Checked every MCQ's zero-based answer index and its four or five options. 232 final Q23 genuinely has four options in the source.
- Verified balanced Markdown fences and math delimiters and checked all 40 image references against the asset files.
- Opened the generated asset contact sheet to review diagrams and checked problematic crops individually, including the Huffman alternatives and AVL nodes.
- Compiled and ran all 10 programming solutions in Java 21, supplying only the surrounding course-style classes/public operations. Focused checks covered empty/single-node lists, adjacent even nodes, head/tail and prev/next integrity, both successful and unsuccessful stack searches, repeated reversal, dummy-tail size, binomial values, and exchanges with unequal stack/queue sizes.
- Independently checked the exact loop-count/recurrence formulas for powers of two and evaluated the corrected postfix expression. Source-key errors and convention-sensitive questions were reviewed explicitly as documented above.
- Verified the assets ZIP integrity and that it contains exactly the 40 referenced PNG files under `assets/`.

## Original source SHA-256 hashes

| File | SHA-256 |
| --- | --- |
| `231ICS202Final_MCQ_Exam_with_Key.pdf` | `b3ebd7352d9877d7766c67eff6cc5fdfbd291ed776f00b4a7bfeaf2a7aa1278e` |
| `231ICS202Midterm-Solution(1).pdf` | `899676cd577b09c1738cec0e89013dd53e8f21e0ee3fe236da7f7e7eb8af84cf` |
| `232ICS202Final_MCQ_Exam_with_Key.pdf` | `515f895efd1690ad89e3d2bf5b7cee29d6093c3e1f99d64505da6ab5d41e5863` |
| `232ICS202Midterm-Solution.pdf` | `42c6522cddcf40182c71672aa2c1baa14d94cbc03d7eb3d243e93d639df95bfe` |
| `241ICS202Final_MCQ_Exam_with_Key.pdf` | `32cc282db06bc4aa2debdd868842fef39bd7794ce9affd434b79008d8d5082b4` |
| `241ICS202Midterm-Exam(1).pdf` | `b30990d2434fef9dd79b3143420cbbc5423682503a77255a9250d78a370c067f` |
| `241ICS202Midterm-Solution.pdf` | `1d2f39773d9fcb1f0409a800ab92e3c96bd2b18700fe9d7936e1793733613ef5` |
| `242ICS202Midterm-Solution.pdf` | `cc298cc59fb1b1c2a244769c31e67911b7862f1b4d5cd9a226881546a8e6beab` |
