const assert = require('node:assert/strict');
const {open,wait} = require('./helpers.cjs');

const skipped = JSON.stringify({version:2,profile:{skipped:true}});
const optionsOf = (site, number) => [...site.d.querySelectorAll(`#question-${number} input[type=radio]`)].map(input => input.value);  // source index of each displayed option

const NONE_INDEX = require('./helpers.cjs') && JSON.parse(require('node:fs').readFileSync(require('node:path').join(__dirname,'..','archive/courses/ics/202/old_exams/232_final_mcq.json'),'utf8'))[10].options.findIndex(o => /None of the given answers/i.test(o));

(async () => {
  // Questions that point at other options by letter keep their printed order; "None of the given
  // answers" style options stay last while the other options are shuffled.
  const fixedSeen = new Set(), freeSeen = new Set();
  for (let run = 0; run < 12; run++) {
    const site = await open('courses/ics202/exam/index.html', {query:'?exam=232-final', storage:{'kfupm-user-data':skipped}});
    await wait(60);
    const fixed = optionsOf(site, 6);                       // (c) and (a) / (e) and (a)
    assert.deepEqual(fixed, ['0','1','2','3','4']);
    fixedSeen.add(fixed.join('|'));
    const pinned = optionsOf(site, 11);                     // ends with "None of the given answers is correct."
    assert.equal(pinned[pinned.length - 1], String(NONE_INDEX), 'the "None" option stays last');
    freeSeen.add(pinned.join('|'));
    site.close();
  }
  assert.equal(fixedSeen.size, 1, 'letter-referencing options are never shuffled');
  assert.ok(freeSeen.size > 1, 'the other options are still shuffled');
  console.log('PASS: no_shuffle and pinned "none of the given answers" options.');
})().catch(error => { console.error(error); process.exit(1); });
