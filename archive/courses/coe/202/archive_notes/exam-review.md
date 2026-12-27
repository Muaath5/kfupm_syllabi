# COE202 transcription notes and answer review

Source papers: nine COE202 exams (terms 231–261) supplied as PDFs. `241_major1_source.pdf` is a blank paper; the other eight include answers or partial answers and are labelled solution PDFs.

## How they were converted

- Parts with one definite answer are auto-graded multiple-choice questions. Printed choices are kept where the paper has them; **for free-response parts the wrong options were written for this archive** and are not from the exam. Some long items were split into several questions.
- Drawing, K-map design, circuit design and Verilog-writing parts are in the written sets, with worked solutions.
- Where the paper has no key for a part (all of Term 241 Major 1, parts of others), the answer was derived for this archive and has not been checked by an instructor.
- Sections are chapter numbers of Marcovitz, *Introduction to Logic Design*, 3rd ed. (the Term 261 textbook). Older terms may have used a different book or order. Verilog items are tagged with the chapter of the circuit they model.

## Where the archive differs from a printed key

| Exam | Item | Printed key | Archive answer |
|---|---|---|---|
| 242 Final | Q1.1, reset the latch | X=0, Y=1, Z=1 (this sets it) | X=1, Y=1, Z=0 |
| 242 Final | Q1.2, universal register after 2 cycles | 0101 | 0000 |
| 242 Final | Q1.8, OCLK frequency | 16 MHz | None of the above (the counter divides by 6: about 13.33 MHz) |
| 232 Final | Q1.13, minimum states of the even-parity detector | 9 | 7 (Mealy) |
| 232 Final | Q5a, state diagram | arcs from state 00 are swapped | follows the question's state table |
| 261 Major 1 | Q2e, third byte | 6B (read as K) | 4B |
| 261 Major 1 | Q5b, NAND redraw | uses C′ as an input | 7 gates from C (6 if C′ is given) |

## Unresolved, not auto-graded (please check)

- **242 Final Q1.3**, non-overlapping 0100 detector: 4 states (Mealy) or 5 (Moore). The question names neither; the key says 5.
- **242 Final Q1.11**, flip-flops for the six-state FSM: the key says 3, but the states merge in pairs to 3 states, which needs 2.
- **232 Major 2 Q1d**, what the AND-OR circuit can implement: the key does not select "some 4-variable functions", which also appears to be true.

## Other wording and answer notes

- 241 Final Q4a: the stem now says "valid states of the state machine", because one other printed option describes the valid sensor inputs.
- 241 Final Q3b(iii): one distractor, X(F1⊕F0), also fits every specified row, so it was replaced.
- 241 Final Q3b(iv): Y = X − 1 holds when Y is read after each clock edge.
- 241 Major 1 Q5d: three XNOR gates give the complement of the 4-input XOR, so a fourth inversion is needed.
- 242 Major 1 Q3c: two sum-of-products forms are equally minimal.
- 232 Major 2 Q7: the printed drawings are unclear in places; the written solutions were redone.
- 232 Final: the serial-adder item appears twice on the paper (Q1.6 and Q1.9) and is included once.
