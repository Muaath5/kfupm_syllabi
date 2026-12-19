const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {JSDOM} = require('jsdom');
const ROOT = path.resolve(__dirname,'../dist');
const wait = (ms=35)=>new Promise(resolve=>setTimeout(resolve,ms));

async function open(page,{query='',storage={},modify,questionData,random,cookie}={}) {
  const dom=new JSDOM(fs.readFileSync(path.join(ROOT,page),'utf8'),{url:`https://archive.test/kfupm_syllabi/${page}${query}`,runScripts:'outside-only',pretendToBeVisual:true});
  const w=dom.window, d=w.document;
  if (random) w.Math.random=random;
  w.scrollTo=()=>{};
  w.print=()=>{w.didPrint=true};
  w.HTMLElement.prototype.scrollIntoView=()=>{};
  w.fetch=async address=>{
    const u=new URL(address);
    assert.equal(u.origin,'https://archive.test');
    const local=decodeURIComponent(u.pathname.replace('/kfupm_syllabi/',''));
    const json=questionData?.(local)??JSON.parse(fs.readFileSync(path.join(ROOT,local),'utf8'));
    return {ok:true,json:async()=>json};
  };
  if (cookie) d.cookie=cookie;
  Object.entries(storage).forEach(([key,value])=>w.localStorage.setItem(key,value));
  if (modify) {
    const script=d.getElementById('catalog-data');
    script.textContent=JSON.stringify(modify(JSON.parse(script.textContent)));
  }
  const assets = [...d.querySelectorAll('script[src]')].map(script=>new URL(script.src, w.location.href));
  const files = assets.filter(asset=>asset.origin===w.location.origin).map(asset=>asset.pathname.replace('/kfupm_syllabi/',''));
  assert.ok(files.some(file=>/^assets\/app\.[a-f0-9]{16}\.js$/.test(file)));
  assert.match(d.querySelector('link[rel=stylesheet]').href,/\/assets\/style\.[a-f0-9]{16}\.css$/);
  for (const file of files) w.eval(fs.readFileSync(path.join(ROOT,file),'utf8'));
  if (w.MathJax?.startup?.promise) await w.MathJax.startup.promise;
  await wait();
  return {w,d,close:()=>w.close()};
}
function change(w,element,value,event='change') {
  element.value=value;
  element.dispatchEvent(new w.Event(event,{bubbles:true}));
}
const key='kfupm-exams:ics108';
const old={query:'?exam=241-midterm'};
const practicePage='courses/ics108/exam/index.html';

(async()=>{
  let site=await open('index.html');
  assert.ok(site.d.querySelector('.main-nav a[href="saved/"]'));
  assert.ok(!site.d.querySelector('.main-nav a[href="cses/"]'));
  assert.equal(site.d.querySelector('.main-nav a[href="completion/"]').textContent,'Completion');
  assert.ok(site.d.querySelector('.brand img[src="assets/kfupm-seal.png"]'));
  const redirect=new JSDOM(fs.readFileSync(path.join(ROOT,'cses/index.html'),'utf8'));
  assert.equal(redirect.window.document.querySelector('meta[http-equiv="refresh"]').content,'0;url=https://cses.fi/');
  redirect.window.close();
  const catalogSyllabus=site.d.querySelector('[data-course=ics108] a[download]');
  assert.equal(catalogSyllabus.download,'ICS108_261.pdf');
  assert.equal(catalogSyllabus.textContent,'Syllabus (261)');
  assert.ok(site.d.querySelector('[data-course=ics480]'));
  assert.ok(site.d.querySelectorAll('.course-card').length>=58);
  assert.ok(!site.d.querySelector('[data-course=ics399], [data-course=aisc412], [data-course=coe485], [data-course=ae398]'));
  assert.ok(site.d.querySelector('[data-course=coe413]'));
  const numbers=[...site.d.querySelectorAll('.course-card .course-code')].map(a=>Number(a.textContent.slice(-3)));
  assert.deepEqual(numbers,[...numbers].sort((a,b)=>a-b));
  change(site.w,site.d.getElementById('search'),'ICS 108 midterm','input');
  assert.equal(site.d.querySelectorAll('.course-card:not([hidden])').length,1);
  assert.match(site.d.querySelector('#resource-results a').href,/courses\/ics108\/#exam-/);
  change(site.w,site.d.getElementById('search'),'','input');
  change(site.w,site.d.getElementById('major-filter'),'cs');
  assert.equal(site.d.querySelector('[data-course=ics104]').hidden,false);
  assert.equal(site.d.querySelector('[data-course=ics355]').hidden,true);
  change(site.w,site.d.getElementById('major-filter'),'all');
  assert.equal(site.d.querySelector('[data-course=ics355]').hidden,false);
  site.close();

  site=await open('courses/ics104/exam/index.html',{query:'?exam=243-final'});
  assert.equal(site.d.querySelectorAll('.exam-question').length,40);
  assert.equal(site.d.getElementById('exam-clock').textContent,'Untimed');
  assert.ok(site.d.querySelector('.exam-prompt pre code.language-python'));
  site.close();

  site=await open('courses/ias111/index.html');
  assert.equal(site.d.querySelector('a[download="IAS111_261.pdf"]').textContent,'Syllabus (261)');
  assert.equal(site.d.querySelectorAll('#exams article.filter-row').length,14);
  assert.equal(site.d.querySelectorAll('#exams article.filter-row .exam-primary > .primary').length,14);
  assert.ok([...site.d.querySelectorAll('#exams article .meta')].every(p=>p.textContent.includes('45 min')));
  assert.equal(site.d.querySelector('#exam-232-midterm .exam-downloads a[download]').textContent,'Solution PDF');
  assert.ok(site.d.querySelector('#exam-232-midterm a[href$="232_midterm_solution.pdf"]'));
  assert.ok(site.d.querySelector('#exam-252-final a[href$="252_final_solution.pdf"]'));
  assert.ok(site.d.querySelector('#materials a[href="https://ibnaljawzi.com/QdmgQgv"]'));
  assert.ok(site.d.querySelector('#materials a[download][href$="/books/mithaq.pdf"]'));
  site.close();

  site=await open('courses/ias121/index.html');
  assert.equal(site.d.querySelector('a[download="IAS121_261.pdf"]').textContent,'Syllabus (261)');
  assert.equal(site.d.querySelectorAll('#exams article.filter-row').length,32);
  assert.equal(site.d.querySelectorAll('#exams article.filter-row .exam-primary > .primary').length,32);
  assert.ok([...site.d.querySelectorAll('#exams article .meta')].every(p=>p.textContent.includes('45 min')));
  assert.ok(site.d.querySelector('#exams select option[value="undated"]'));
  const examRow=site.d.querySelector('#exam-252-midterm');
  const [written, practice, pdf, untimed, save]=examRow.querySelectorAll('.exam-actions a, .exam-actions button');
  assert.equal(untimed.textContent,'Untimed practice');
  assert.equal(written.textContent,'Written');
  assert.match(written.href,/format=written/);
  assert.match(practice.href,/format=mcq/);
  assert.equal(pdf.textContent,'Original PDF');
  assert.ok(!pdf.classList.contains('button'));
  assert.ok(pdf.closest('.exam-primary'));
  assert.ok(save.classList.contains('resource-save'));
  assert.doesNotMatch(examRow.textContent,/Written JSON/);
  assert.equal(site.d.querySelectorAll('#exams a[download][href$="_source.pdf"]').length,27);
  assert.ok(site.d.querySelector('#exam-261-midterm a[href^="exam/?exam=261-midterm"]'));
  assert.ok(site.d.querySelector('#materials a[href="https://www.jarir.com/arabic-books-421938.html"]'));
  assert.ok(site.d.querySelector('#materials a[download][href$="/books/maharat-lughawiyah-selected-pages.pdf"]'));
  assert.match(site.d.querySelector('#materials').textContent,/صفحات مختارة/);
  assert.ok(site.d.querySelector('#archive-notes a[href$="midterm-collection-191-233.pdf"]'));
  assert.ok(site.d.querySelector('#archive-notes a[href$="final-collection-231-251.pdf"]'));
  assert.ok(site.d.querySelector('#exam-242-final a[href^="exam/?exam=242-final"]'));
  assert.ok(site.d.querySelector('#exam-191-midterm a[href$="191_midterm_solution.pdf"]'));
  assert.ok(site.d.querySelector('#archive-notes a[href$="undated-midterm-answer-keys.pdf"]'));
  site.close();
  site=await open('courses/ias111/exam/index.html',{query:'?exam=232-final'});
  assert.equal(site.d.querySelectorAll('.exam-question').length,35);
  assert.ok(site.d.querySelector('#question-12 .option-content img[src*="/paper-crops/"]'));
  assert.match(site.d.getElementById('exam-clock').textContent,/^(44:59|45:00)$/);
  assert.deepEqual([...site.d.querySelectorAll('#question-12 input')].map(option=>option.value),['0','1','2']);
  const file=JSON.parse(fs.readFileSync(path.join(ROOT,'courses/ias111/old_exams/232_final_mcq.json'),'utf8'));
  site.d.querySelector(`#question-12 input[value="${file[11].correct_index}"]`).click();
  site.d.getElementById('submit-exam').click();
  assert.match(site.d.getElementById('score').textContent,/1 \/ 35/);
  site.close();
  site=await open('courses/ias121/exam/index.html',{query:'?exam=undated-model5'});
  assert.equal(site.d.querySelectorAll('.exam-question').length,30);
  site.close();
  site=await open('courses/ias121/exam/index.html',{query:'?exam=242-final'});
  assert.equal(site.d.querySelectorAll('.exam-question').length,35);
  const maryQuestion=site.d.getElementById('question-17');
  assert.equal(maryQuestion.querySelector('.exam-prompt').dir,'auto');
  const maryOption=[...maryQuestion.querySelectorAll('.exam-option')]
    .find(row=>row.querySelector('.option-content').textContent.trim()==='العلمية والتأنيث');
  assert.equal(maryOption.querySelector('.option-content').dir,'auto');
  maryOption.querySelector('input').click();
  site.d.getElementById('submit-exam').click();
  assert.match(site.d.getElementById('score').textContent,/1 \/ 35/);
  site.d.getElementById('print-solution').click();
  await wait();
  assert.ok(site.w.didPrint);
  assert.equal(site.d.querySelectorAll('#print-area .print-question')[16].querySelector('li:first-child .markdown').textContent.trim(),'العلمية والتأنيث');
  site.close();
  site=await open('courses/ias121/exam/index.html',{query:'?exam=252-midterm&format=written'});
  assert.equal(site.d.querySelectorAll('.exam-question').length,3);
  assert.match(site.d.querySelector('.solution .markdown[dir=auto]').textContent,/أباكَ/);
  site.close();

  site=await open('courses/ics108/index.html');
  assert.match(site.d.querySelector('#exam-241-midterm').textContent,/120 min/);
  assert.ok(site.d.querySelector('#exam-241-midterm a[href^="exam/?exam=241-midterm"]'));
  assert.match(site.d.querySelector('.exam-entry a[href$=chapter]').textContent,/Exam by Chapter/);
  assert.match(site.d.querySelector('.exam-entry a[href$=infinite]').textContent,/Infinite Questions/);
  assert.match(site.d.querySelector('#materials').textContent,/Absolute Java/);
  assert.ok(site.d.querySelector('a[href="statistics/"]'));
  assert.ok(site.d.querySelector('.course-overview-grid > #overview'));
  assert.ok(site.d.querySelector('.course-overview-grid > #syllabus-history'));
  assert.equal(site.d.querySelector('#syllabus-252 a[download]').download,'ICS108_252.pdf');
  assert.ok(site.d.querySelector('#archive-notes .file-row'));
  assert.equal(site.d.querySelector('#course-resource-nav a[href="#exams"]').getAttribute('aria-current'),'location');
  assert.equal(site.d.querySelector('#course-resource-nav a[href="#quizzes"], #quizzes'),null);
  assert.doesNotMatch(site.d.querySelector('#materials').textContent,/Syllabus reference/);
  assert.doesNotMatch(site.d.querySelector('#exams').textContent,/MCQ JSON/);
  const bookmark=site.d.querySelector('#exam-241-midterm .resource-save');
  assert.ok(bookmark.querySelector('svg'));
  bookmark.click();
  assert.equal(bookmark.getAttribute('aria-pressed'),'true');
  const bookmarks=site.w.localStorage.getItem('kfupm-archive-preferences');
  assert.match(bookmarks,/courses\/ics108\/#exam-241-midterm/);
  change(site.w,site.d.querySelector('.assessment-filter select'),'final');
  assert.ok(site.d.querySelector('#exam-241-midterm').hidden);
  assert.ok(!site.d.querySelector('#exam-241-final').hidden);
  change(site.w,site.d.querySelector('#exams .term-filter select'),'241');
  assert.equal(site.d.querySelectorAll('#exams .filter-row:not([hidden])').length,1);
  change(site.w,site.d.querySelector('#exams .term-filter select'),'222');
  assert.deepEqual([...site.d.querySelector('.assessment-filter select').options].map(option=>option.value),['all','midterm']);
  assert.equal(site.d.querySelector('#exams .filter-row:not([hidden])').id,'exam-222-midterm');
  site.close();
  for (const [code,term,sheet,examCount] of [
    ['phys101',252,'physics-101-unified-formula-sheet.pdf',3],
    ['phys102',261,'phys102-unified-formula-sheet-241.pdf',6],
  ]) {
    site=await open('courses/'+code+'/index.html');
    const types=site.d.querySelector('.assessment-filter select');
    assert.deepEqual([...types.options].map(option=>option.textContent),['All exam types','Major 1','Major 2','Final']);
    assert.equal(site.d.querySelectorAll('#exams a[href$="'+sheet+'"]').length,examCount);
    assert.ok([...site.d.querySelectorAll('#exams .exam-row .meta')].every(meta=>meta.textContent.includes('120 min')));
    change(site.w,site.d.querySelector('#exams .term-filter select'),String(term));
    change(site.w,types,'major2');
    assert.deepEqual([...site.d.querySelectorAll('#exams .exam-row:not([hidden])')].map(row=>row.id),['exam-'+term+'-major2']);
    site.close();
  }

  site=await open('courses/phys101/exam/index.html',{query:'?exam=252-major1',random:()=>0});
  assert.equal(site.d.querySelectorAll('.exam-question').length,20);
  assert.ok(site.d.querySelector('#question-3 .exam-prompt a img').src.endsWith('q03-prompt1.webp'));
  assert.deepEqual([...site.d.querySelectorAll('#question-1 input')].map(input=>input.value),['1','2','3','4','0']);
  assert.deepEqual([...site.d.querySelectorAll('#question-3 input')].map(input=>input.value),['1','2','3','4','0']);
  const sheetToggle=site.d.querySelector('.formula-toggle');
  sheetToggle.click();
  assert.equal(sheetToggle.getAttribute('aria-expanded'),'true');
  assert.ok(!site.d.getElementById('formula-panel').hidden);
  assert.match(site.d.querySelector('#formula-panel img').src,/phys101\/materials\/physics-101-unified-formula-sheet\.webp$/);
  site.d.querySelector('#question-3 input[value="0"]').click();
  site.d.getElementById('submit-exam').click();
  assert.match(site.d.getElementById('score').textContent,/1 \/ 20/);
  assert.ok(!site.d.getElementById('formula-panel').hidden);
  site.close();

  for (const assessment of ['major1','major2','final']) {
    site=await open('courses/phys102/exam/index.html',{query:'?exam=261-'+assessment,random:()=>0});
    assert.equal(site.d.querySelectorAll('.exam-question').length,20);
    assert.match(site.d.getElementById('exam-clock').textContent,/^(01:59:5\d|02:00:00)$/);
    assert.deepEqual([...site.d.querySelectorAll('#question-1 input')].map(input=>input.value),['1','2','3','4','0']);
    assert.ok(site.d.querySelector('#question-1 .exam-prompt img'));
    assert.ok(site.d.querySelector('.formula-mobile[href$="phys102-unified-formula-sheet-241.pdf"]'));
    site.close();
  }

  site=await open('saved/index.html',{storage:{'kfupm-archive-preferences':bookmarks}});
  assert.match(site.d.querySelector('#saved-resources a').href,/courses\/ics108\/#exam-241-midterm/);
  site.d.querySelector('#saved-resources button').click();
  assert.match(site.d.querySelector('#saved-resources').textContent,/bookmark icon/);
  site.close();
  site=await open('index.html',{storage:{'kfupm-archive-preferences':bookmarks}});
  assert.ok(site.d.getElementById('resource-results').hidden);
  site.close();

  site=await open('courses/coe202/index.html');
  const labSyllabus=site.d.querySelector('.course-intro .card-actions a[download="COE203_261.pdf"]');
  assert.equal(labSyllabus.textContent,'Linked Course Syllabus (261)');
  assert.match(labSyllabus.href,/courses\/coe203\/syllabi\/261\.pdf$/);
  assert.ok(site.d.querySelector('#overview a[href="../../courses/coe203/"]'));
  site.close();

  site=await open('courses/coe203/index.html');
  assert.equal(site.d.querySelector('.course-intro a[download="COE203_261.pdf"]').textContent,'Syllabus (261)');
  assert.ok(site.d.querySelector('#overview a[href="../../courses/coe202/"]'));
  site.close();

  site=await open('completion/index.html');
  const totals=[...site.d.querySelectorAll('.completion-summary dd')].map(cell=>Number(cell.textContent.replaceAll(',','')));
  const departmentTotals=[...site.d.querySelectorAll('.completion-breakdown tbody tr')].reduce((sums,row)=>
    sums.map((sum,index)=>sum+Number(row.cells[index+1].textContent)),[0,0,0]);
  assert.deepEqual(totals,departmentTotals);
  assert.ok(totals[0]>totals[1] && totals[1]>0 && totals[2]>0);
  site.close();

  // Developer mode: completion page, its nav link, and archive notes are developer-only.
  site=await open('completion/index.html');
  assert.ok(site.d.querySelector('.main-nav a[href="../completion/"][data-dev-only]'));
  assert.ok(site.d.querySelector('[data-non-dev]') && site.d.querySelector('.completion-summary').closest('[data-dev-only]'));
  assert.ok(!site.d.querySelector('meta[http-equiv=refresh]') && site.d.querySelector('meta[name=robots]').content.includes('noindex'));
  assert.equal(site.d.documentElement.dataset.dev,undefined);
  site.close();
  site=await open('courses/math102/index.html');
  assert.ok(site.d.querySelector('section#archive-notes[data-dev-only]') && site.d.querySelector('#course-resource-nav a[data-dev-only][href="#archive-notes"]'));
  assert.ok(!site.d.querySelector('#exams[data-dev-only]'));
  site.close();
  site=await open('index.html');
  const reset=site.d.getElementById('reset-filters');
  assert.equal(reset.hidden,false);
  for (let i=0;i<9;i++) reset.click();
  assert.equal(site.d.documentElement.dataset.dev,undefined);
  assert.ok(!site.w.document.cookie.includes('kfupm_dev=1'));
  reset.click();
  assert.equal(site.d.documentElement.dataset.dev,'1');
  assert.ok(site.w.document.cookie.includes('kfupm_dev=1'));
  assert.match(site.d.querySelector('.dev-toast').textContent,/enabled/);
  for (let i=0;i<10;i++) reset.click();
  assert.equal(site.d.documentElement.dataset.dev,undefined);
  assert.ok(!site.w.document.cookie.includes('kfupm_dev=1'));
  site.close();
  site=await open('index.html',{cookie:'kfupm_dev=1'});
  assert.equal(site.d.documentElement.dataset.dev,'1');
  site.close();

  site=await open('courses/ics108/statistics/index.html');
  assert.match(site.d.querySelector('.stats-table').textContent,/Computer Science/);
  assert.equal(site.d.querySelectorAll('.stats-table tbody tr').length,6);
  site.close();

  site=await open('compare/index.html');
  assert.equal(site.d.querySelector('#plan-left').options.length,13);
  const common=site.d.querySelector('.common-core');
  assert.match(common.textContent,/Common Core Courses/);
  assert.doesNotMatch(common.textContent,/Other Courses/);
  assert.match(site.d.querySelector('.other-common').textContent,/Other Common Courses/);
  assert.match(site.d.querySelector('.other-common').textContent,/ICS108/);
  assert.match(site.d.querySelector('.special-courses').textContent,/Summer Training/);
  assert.match(site.d.querySelector('.special-courses').textContent,/ICS399/);
  const special = site.d.querySelector('.special-courses');
  assert.deepEqual([...special.querySelectorAll('tbody a')].map(link=>link.textContent),['ICS399','SWE399','ICS413','SWE413','ICS414','SWE414']);
  const slots = site.d.querySelector('.elective-slots');
  const codes = [...slots.querySelectorAll('.mini-code')].map(label=>label.textContent);
  for (const code of ['IAS xxx','ICS/SWE xxx','XE xxx','SC xxx']) assert.ok(codes.includes(code),code);
  assert.match(slots.textContent,/Common elective slots/);
  assert.match(slots.textContent,/Distinct elective slots/);
  const majorSlots = [...slots.querySelectorAll('tbody tr')].find(row=>row.querySelector('.mini-code')?.textContent==='ICS/SWE xxx');
  assert.deepEqual([...majorSlots.querySelectorAll('td')].map(cell=>cell.textContent),['4 slots · 12 cr.','4 slots · 12 cr.']);
  site.d.querySelector('[data-view=electives]').click();
  assert.equal(site.d.querySelector('[data-view=electives]').getAttribute('aria-pressed'),'true');
  assert.match(site.w.location.search,/view=electives/);
  const electives=site.d.querySelectorAll('.elective-list');
  assert.match(electives[0].textContent,/ICS355/);
  assert.match(electives[1].textContent,/AE220/);
  assert.match(electives[2].textContent,/ICS381/);
  site.d.querySelector('[data-view=courses]').click();
  assert.doesNotMatch(site.d.querySelector('.unique-grid:not(.common-grid)').textContent,/ICS399|ICS413|ICS414|SWE399|SWE413|SWE414/);
  assert.match(site.d.querySelector('.unique-grid:not(.common-grid)').textContent,/Only Computer Science \(\d+ credit hours\)/);
  change(site.w,site.d.getElementById('plan-right'),'coe_summer_2026');
  assert.match(site.d.querySelector('.unique-grid:not(.common-grid)').textContent,/Only Computer Engineering \(\d+ credit hours\)/);
  assert.match(site.d.querySelector('.special-courses').textContent,/COE399/);
  assert.ok([...site.d.querySelectorAll('.elective-slots .mini-code')].some(label=>label.textContent==='XXX xxx'));
  change(site.w,site.d.getElementById('plan-left'),'swe_summer_2026');
  assert.match(site.d.querySelector('.unique-grid:not(.common-grid) .comparison-column:last-child .compare-group:first-of-type').textContent,/CHEM101/);
  change(site.w,site.d.getElementById('plan-left'),'aics_summer_2026');
  change(site.w,site.d.getElementById('plan-right'),'sde_summer_2026');
  assert.match(site.d.querySelector('.special-courses').textContent,/AISC411/);
  assert.match(site.d.querySelector('.special-courses').textContent,/SDE412/);
  assert.doesNotMatch(site.d.querySelector('.special-courses').textContent,/COE413/);
  assert.match(site.d.querySelector('.unique-grid:not(.common-grid)').textContent,/COE413/);
  change(site.w,site.d.getElementById('plan-left'),'ae_summer_2026');
  change(site.w,site.d.getElementById('plan-right'),'ae_internship_2026');
  const placements=[...site.d.querySelectorAll('.special-courses tbody tr')];
  assert.match(placements.find(row=>row.querySelector('th').textContent==='Summer Training').textContent,/AE399/);
  assert.match(placements.find(row=>row.querySelector('th').textContent==='Internship').textContent,/AE398/);
  assert.match(placements.find(row=>row.querySelector('th').textContent==='Senior Project II').textContent,/AE412/);
  site.d.querySelector('[data-view=electives]').click();
  assert.match(site.d.querySelector('.elective-requirements').textContent,/AE Elective/);
  site.close();

  site=await open(practicePage,{query:'?exam=252-final'});
  const examSyllabus=site.d.querySelector('.exam-references a[download]');
  assert.equal(examSyllabus.download,'ICS108_252.pdf');
  assert.equal(examSyllabus.textContent,'Syllabus (252)');
  site.close();

  site=await open(practicePage,old);
  assert.equal(site.d.querySelectorAll('.exam-question').length,20);
  assert.ok(site.d.querySelector('.exam-prompt pre code.language-java'));
  assert.ok(site.d.querySelector('.option-content code'));
  assert.match(site.d.getElementById('exam-clock').textContent,/^(01:59:5\d|02:00:00)$/);
  const answer=site.d.querySelector('.exam-option input');
  const row=answer.parentElement;
  assert.equal(row.children.length,3);
  assert.equal(row.querySelector('label').htmlFor,answer.id);
  assert.match(fs.readFileSync(path.join(ROOT,'assets/style.css'),'utf8'),/\.exam-option > input\[type='radio'\][^{]*\{[^}]*inline-size: 17px; block-size: 17px/);
  row.querySelector('.option-content').click();
  assert.ok(answer.checked);
  assert.match(site.d.getElementById('exam-progress').textContent,/1 \/ 20/);
  const started=site.w.localStorage.getItem(key);
  site.close();

  site=await open(practicePage,{...old,storage:{[key]:started}});
  assert.equal(site.d.querySelector('.exam-option input:checked').value,answer.value);
  site.d.getElementById('submit-exam').click();
  assert.match(site.d.getElementById('score').textContent,/19 unanswered/);
  site.d.getElementById('print-solution').click();
  await wait(100);
  assert.ok(site.w.didPrint);
  assert.match(site.d.querySelector('#print-area .print-correct').textContent,/10/);
  site.close();

  const expired=JSON.parse(started);
  expired['old:241-midterm:exam'].deadline=Date.now()-1000;
  expired['old:241-midterm:exam'].startedAt=expired['old:241-midterm:exam'].deadline-120*60000;
  site=await open(practicePage,{...old,storage:{[key]:JSON.stringify(expired)}});
  assert.ok(site.d.getElementById('score'));
  assert.ok(site.d.querySelector('.exam-option input:disabled'));
  site.close();

  site=await open('courses/ics202/exam/index.html',{query:'?exam=231-final'});
  assert.equal(site.d.getElementById('exam-clock').textContent,'Untimed');
  const image=site.d.querySelector('.exam-option img');
  assert.match(image.src,/kfupm_syllabi\/courses\/ics202\/old_exams\/assets\//);
  site.close();

  site=await open(practicePage,{query:'?exam=241-midterm&format=programming'});
  assert.equal(site.d.querySelectorAll('.exam-question').length,3);
  assert.match(site.d.querySelector('details.solution').textContent,/Integer.compare/);
  site.close();

  site=await open(practicePage,{query:'?mode=chapter'});
  assert.match(site.d.getElementById('chapter-select').textContent,/Chapter 13 · Recursion · Term 252 syllabus/);
  change(site.w,site.d.getElementById('chapter-select'),'java-252:13');
  site.d.getElementById('exam-builder').dispatchEvent(new site.w.Event('submit',{cancelable:true,bubbles:true}));
  await wait();
  assert.equal(site.d.querySelectorAll('.exam-question').length,3);
  assert.equal(site.d.getElementById('exam-clock').textContent,'Untimed');
  site.close();

  site=await open('courses/ics253/exam/index.html',{query:'?mode=chapter'});
  const chapterSelect=site.d.getElementById('chapter-select');
  const writtenPractice=site.d.querySelector('button[value="written"]');
  change(site.w,chapterSelect,'ics253-261:3');
  assert.equal(writtenPractice.hidden,true);
  change(site.w,chapterSelect,'ics253-261:2');
  assert.equal(writtenPractice.hidden,false);
  writtenPractice.click();
  await wait();
  assert.equal(site.d.querySelectorAll('.exam-question').length,4);
  assert.equal(site.d.querySelectorAll('details.solution').length,4);
  assert.match(site.d.getElementById('exam-view').textContent,/Prove by contraposition/);
  assert.doesNotMatch(site.d.getElementById('exam-view').textContent,/inference and logical equivalences/);
  site.close();

  // This fixture checks LaTeX and optional timing without changing archived questions.
  const tagged=[{question_text:'What is **$2^3$**? <script>throw 1</script>',options:['`8`','`6`'],correct_index:0,section:'7.8'}];
  const modify=data=>{
    data.chapter_sets={java:{title:'Java edition',chapters:{'7':'Arrays'}}};
    data.exams=[{...data.exams[0],chapter_set:'java',files:{mcq:{...data.exams[0].files.mcq,count:1,chapters:['7']}}}];
    return data;
  };
  site=await open(practicePage,{query:'?mode=chapter',modify,questionData:()=>tagged});
  assert.match(site.d.getElementById('chapter-select').textContent,/Arrays · Java edition/);
  change(site.w,site.d.getElementById('time-limit'),'5');
  site.d.getElementById('exam-builder').dispatchEvent(new site.w.Event('submit',{cancelable:true,bubbles:true}));
  await wait(120);
  assert.equal(site.d.querySelectorAll('.exam-question').length,1);
  assert.ok(site.d.querySelector('.exam-prompt strong mjx-container svg'));
  assert.ok(!site.d.querySelector('.exam-prompt script'));
  assert.match(site.d.getElementById('exam-clock').textContent,/^05:00|04:59$/);
  const chapterSaved=site.w.localStorage.getItem(key);
  assert.equal(JSON.parse(chapterSaved)['builder:chapter'].config.minutes,5);
  site.close();

  site=await open(practicePage,{query:'?mode=chapter',modify,questionData:()=>tagged,storage:{[key]:chapterSaved}});
  site.d.getElementById('resume-exam').click();
  await wait();
  assert.ok(site.d.querySelector('.exam-question'));
  site.close();

  site=await open(practicePage,{query:'?mode=custom'});
  change(site.w,site.d.getElementById('question-count'),'3');
  site.d.getElementById('exam-builder').dispatchEvent(new site.w.Event('submit',{cancelable:true,bubbles:true}));
  await wait();
  assert.equal(site.d.querySelectorAll('.exam-question').length,3);
  assert.equal(site.d.getElementById('exam-clock').textContent,'Untimed');
  site.close();

  const wrongQuestion={question_text:'Saved miss',options:['Right','Wrong'],correct_index:0};
  const sharedQuestion={question_text:'Shared question',options:['Right','Wrong'],correct_index:0};
  const uniqueFinal={question_text:'Final only',options:['Right','Wrong'],correct_index:0};
  const bankOptions={
    modify:data=>{
      data.exams=[[241,'midterm',['miss','shared']],[252,'final',['shared','final-only']]].map(([term,assessment,question_keys])=>({
        term,assessment,title:assessment,files:{mcq:{file:'old_exams/'+assessment+'.json',count:2,chapters:[],revision:assessment,question_keys}},
      }));
      return data;
    },
    questionData:file=>file.endsWith('/midterm.json')?[wrongQuestion,sharedQuestion]:[
      {...sharedQuestion,options:['Wrong','Right'],correct_index:1},uniqueFinal,
    ],
    random:()=>0,
  };
  const missedKey=key+':missed';
  const infiniteKey=key+':infinite';
  site=await open(practicePage,{...bankOptions,query:'?exam=241-midterm'});
  site.d.querySelector('#question-1 input[value="1"]').click();
  site.d.querySelector('#question-2 input[value="0"]').click();
  site.d.getElementById('submit-exam').click();
  assert.deepEqual([...site.d.querySelectorAll('.wrong-review a')].map(link=>link.hash),['#question-1']);
  assert.match(site.d.getElementById('score').textContent,/1 correct · 1 incorrect/);
  assert.ok(site.d.querySelector('#question-1.result-incorrect'));
  assert.ok(site.d.querySelector('#question-2.result-correct'));
  assert.ok(site.d.querySelector('#question-1 .exam-option.correct input[value="0"]'));
  assert.ok(site.d.querySelector('#question-1 .exam-option:not(.correct) input[value="1"]:checked'));
  assert.doesNotMatch(site.d.querySelector('#question-1 .answer-feedback').textContent,/Correct answer/);
  const recordedMiss=site.w.localStorage.getItem(missedKey);
  assert.deepEqual(JSON.parse(recordedMiss),['miss']);
  site.close();

  const infinite={...bankOptions,query:'?mode=infinite'};
  const stats=()=>['total','correct','wrong','completion','streak','best'].map(
    name=>site.d.getElementById('infinite-stat-'+name).textContent,
  );
  site=await open(practicePage,{...infinite,storage:{[missedKey]:recordedMiss}});
  assert.deepEqual([...site.d.querySelectorAll('#infinite-types input:checked')].map(input=>input.value),['final','midterm']);
  assert.deepEqual(stats(),['3','0','0','0%','0','0']);
  assert.equal(site.d.querySelector('#infinite-prompt').textContent.trim(),'Saved miss');
  assert.equal(site.d.querySelectorAll('.exam-question').length,1);
  assert.equal(site.d.getElementById('submit-exam'),null);
  site.d.querySelector('#infinite-question input[value="1"]').click();
  assert.equal(site.d.getElementById('infinite-feedback').textContent,'incorrect');
  assert.deepEqual(stats(),['3','0','1','0%','0','0']);
  assert.ok(site.d.querySelector('#infinite-question .correct input[value="0"]:disabled'));
  const resumed=site.w.localStorage.getItem(infiniteKey);
  site.close();

  site=await open(practicePage,{...infinite,storage:{[missedKey]:recordedMiss,[infiniteKey]:resumed}});
  assert.equal(site.d.getElementById('infinite-feedback').textContent,'incorrect');
  assert.deepEqual(stats(),['3','0','1','0%','0','0']);
  site.d.getElementById('infinite-next').click();
  assert.equal(site.d.querySelector('#infinite-prompt').textContent.trim(),'Shared question');
  site.d.querySelector('#infinite-question input[value="0"]').click();
  assert.equal(site.d.getElementById('infinite-feedback').textContent,'correct');
  assert.deepEqual(stats(),['3','1','1','33%','1','1']);
  site.d.getElementById('infinite-next').click();
  assert.equal(site.d.querySelector('#infinite-prompt').textContent.trim(),'Final only');
  site.d.querySelector('#infinite-question input[value="0"]').click();
  site.d.getElementById('infinite-next').click();
  assert.equal(site.d.querySelector('#infinite-prompt').textContent.trim(),'Saved miss');
  site.d.querySelector('#infinite-question input[value="0"]').click();
  assert.deepEqual(JSON.parse(site.w.localStorage.getItem(missedKey)),[]);
  assert.deepEqual(stats(),['3','3','0','100%','3','3']);
  site.d.getElementById('infinite-next').click();
  assert.match(site.d.querySelector('#infinite-round').textContent,/All questions cleared/);
  site.d.querySelector('#infinite-types input[value=midterm]').click();
  await wait();
  assert.deepEqual(stats(),['2','2','0','100%','3','3']);
  site.d.getElementById('infinite-reset').click();
  assert.match(site.d.querySelector('#infinite-question h2').textContent,/final/);
  assert.deepEqual(JSON.parse(site.w.localStorage.getItem(infiniteKey)).types,['final']);
  assert.deepEqual(stats(),['2','0','0','0%','0','0']);

  site.d.getElementById('infinite-auto-advance').click();
  const firstFinal=site.d.querySelector('#infinite-prompt').textContent.trim();
  const right=firstFinal==='Shared question'?1:0;
  site.d.querySelector('#infinite-question input[value="'+right+'"]').click();
  assert.equal(site.d.getElementById('infinite-feedback').textContent,'correct');
  await wait(800);
  const secondFinal=site.d.querySelector('#infinite-prompt').textContent.trim();
  assert.notEqual(secondFinal,firstFinal);
  assert.equal(site.d.getElementById('infinite-feedback'),null);
  assert.deepEqual(stats(),['2','1','0','50%','1','1']);
  const wrong=secondFinal==='Shared question'?0:1;
  site.d.querySelector('#infinite-question input[value="'+wrong+'"]').click();
  await wait(800);
  assert.equal(site.d.querySelector('#infinite-prompt').textContent.trim(),secondFinal);
  assert.equal(site.d.getElementById('infinite-feedback').textContent,'incorrect');
  assert.deepEqual(stats(),['2','1','1','50%','0','1']);
  const savedStats=site.w.localStorage.getItem(infiniteKey);
  const savedMisses=site.w.localStorage.getItem(missedKey);
  site.close();

  site=await open(practicePage,{...infinite,storage:{[infiniteKey]:savedStats,[missedKey]:savedMisses}});
  assert.ok(site.d.getElementById('infinite-auto-advance').checked);
  assert.deepEqual(stats(),['2','1','1','50%','0','1']);
  site.d.getElementById('infinite-reset').click();
  assert.deepEqual(stats(),['2','0','0','0%','0','0']);
  assert.equal(site.w.localStorage.getItem(missedKey),savedMisses);
  assert.ok(site.d.getElementById('infinite-auto-advance').checked);
  site.close();

  site=await open(practicePage,{...bankOptions,query:'?mode=custom'});
  site.d.getElementById('exam-builder').dispatchEvent(new site.w.Event('submit',{cancelable:true,bubbles:true}));
  await wait();
  assert.deepEqual([...site.d.querySelectorAll('.exam-prompt')].map(prompt=>prompt.textContent.trim()).sort(),['Final only','Saved miss','Shared question']);
  site.close();

  console.log('PASS: catalog, course downloads, bookmarks, compare totals/core lists, exams, Markdown/LaTeX, images, timers, review, print, custom/chapter exams and Infinite Questions.');
})().catch(error=>{console.error(error);process.exitCode=1});
