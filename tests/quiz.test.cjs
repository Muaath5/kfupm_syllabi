const assert = require('node:assert/strict');
const {open,wait} = require('./helpers.cjs');

const skipped = JSON.stringify({version:2,profile:{skipped:true}});

(async () => {
  // Numbered quizzes are one "Quiz" type in Infinite Questions.
  let site = await open('courses/ics353/exam/index.html', {query:'?mode=infinite', storage:{'kfupm-user-data':skipped}});
  await wait(100);
  const types = [...site.d.querySelectorAll('#infinite-types label')].map(label => [label.textContent.trim(), label.querySelector('input').value]);
  assert.deepEqual(types, [['Final','final'],['Quiz','quiz']]);
  site.close();

  // The course page keeps every quiz in its own tab, apart from the old exams.
  site = await open('courses/ics353/index.html', {storage:{'kfupm-user-data':skipped}});
  const rows = [...site.d.querySelectorAll('.exam-row')].filter(row => row.dataset.assessment === 'quiz');
  assert.equal(rows.length, 11);
  assert.ok(rows.every(row => row.closest('#quizzes')));
  assert.equal(site.d.querySelector('#exams .exam-row[data-assessment=quiz]'), null);
  assert.match(rows[0].querySelector('h3').textContent, /^Quiz \d \(\d{3}\)$/);
  site.close();

  // ICS202 term 261 quizzes are linked as one merged PDF per quiz.
  site = await open('courses/ics202/index.html', {storage:{'kfupm-user-data':skipped}});
  const links = [...site.d.querySelectorAll('a')].map(link => link.getAttribute('href') || '').filter(href => /261_Quiz\d\.pdf/.test(href));
  assert.equal(new Set(links).size, 5);
  assert.match(site.d.body.textContent, /Qasim Umer/);
  site.close();
  console.log('PASS: numbered quizzes, Quiz exam type and ICS202 quiz PDFs.');
})().catch(error => { console.error(error); process.exit(1); });
