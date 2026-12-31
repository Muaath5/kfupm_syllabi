window.MathJax = {
  tex: {inlineMath: [['$', '$'], ['\\(', '\\)']], displayMath: [['$$', '$$'], ['\\[', '\\]']], packages: ['base', 'ams']},
  svg: {fontCache: 'local'},
  options: {enableMenu: false},
  // Exam pages typeset each question themselves; the printed question pages have no script of their own.
  startup: {typeset: document.body.dataset.page === 'exam-static'},
};
