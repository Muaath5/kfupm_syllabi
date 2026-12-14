# ICS 108 term 241 midterm supplement

The newly uploaded `241ICS108MidtermExamKey(1).pdf` is byte-identical to the previously supplied `241ICS108MidtermExamKey.pdf` (SHA-256 `7e5cfb2a984c558f70c7f2ebd6d019612b9a618f38b4441b1b5747e0643ee5c7`). Its 20 MCQs are already in the existing MCQ file; no duplicate exam is added.

The new programming array contains the three programming questions on pages 7-9: Q2 Computer, Q3 Laptop, and Q4 averagePrice/printComputers. Each object has question_text and solution strings in Markdown, with Java code fences. No separate non-programming written questions appear in this PDF.

Q3 includes its shared Computer definition so it can be practiced independently. Q4 includes the given main method and the contract needed from Computer; the source's omitted createComputers method is intentionally not implemented. The nonempty-list assumption for averaging is stated.

The source compareTo subtracts two int prices, which can overflow. The archived solution uses Integer.compare instead. All other solution behavior follows the supplied key. A focused Java 21 check compiled the actual classes/methods and verified pricing, updating speed, string output, sorting, averaging, below-target printing, and comparison of extreme int values. The original PDF is unchanged.
