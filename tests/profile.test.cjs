const assert = require('node:assert/strict');
const {open,wait,change} = require('./helpers.cjs');

const iso=date=>`${date.getFullYear()}-${String(date.getMonth()+1).padStart(2,'0')}-${String(date.getDate()).padStart(2,'0')}`;
const inDays=days=>{const d=new Date();d.setDate(d.getDate()+days);return iso(d)};

(async()=>{
  // Without a login the profile page asks for nothing until Login is pressed.
  let site=await open('profile/index.html');
  assert.equal(site.d.getElementById('profile-form'),null);
  assert.equal(site.d.querySelector('.modal'),null);
  assert.ok(site.d.getElementById('pf-login'));
  site.close();
  const member=JSON.stringify({version:2,profile:{major:'cs'}});

  // Pure helpers.
  site=await open('profile/index.html',{storage:{'kfupm-user-data':member}});
  const study=site.w.KfupmStudy;
  assert.equal(study.suggestSemester('251',261),3);
  assert.equal(study.suggestSemester('261',261),1);
  assert.equal(study.suggestSemester('253',261),1);
  assert.equal(study.suggestSemester('231',261),7);
  assert.equal(study.suggestSemester('xx',261),null);
  assert.equal(study.semesterLabel(3),'Year 2 · Semester 1');
  assert.equal(study.daysUntil(inDays(5)),5);
  assert.equal(study.daysUntil(inDays(-1)),-1);
  const ics=study.buildIcs([
    {uid:'a',summary:'ICS108 final, "big"; exam',date:'2026-01-10',time:'13:00',minutes:120},
    {uid:'b',summary:'Practice',date:'2026-01-02',time:'20:00',minutes:30,repeatUntil:'2026-01-09'},
    {uid:'c',summary:'All day',date:'2026-01-31'},
  ],new Date('2026-01-01T10:00:00Z'));
  assert.ok(ics.startsWith('BEGIN:VCALENDAR\r\n'));
  assert.ok(ics.endsWith('END:VCALENDAR\r\n'));
  assert.match(ics,/DTSTAMP:20260101T100000Z/);
  assert.match(ics,/SUMMARY:ICS108 final\\, "big"\\; exam/);
  assert.match(ics,/DTSTART:20260110T130000\r\nDTEND:20260110T150000/);
  assert.match(ics,/RRULE:FREQ=DAILY;UNTIL=20260109T235959/);
  assert.match(ics,/DTSTART;VALUE=DATE:20260131\r\nDTEND;VALUE=DATE:20260201/);
  assert.ok(ics.split('\r\n').every(line=>line.length<=75));

  // Profile: major, entry term, recommendations, passed courses.
  change(site.w,site.d.getElementById('pf-major'),'ise');
  const entry=site.d.getElementById('pf-entry');
  entry.value='251';
  entry.dispatchEvent(new site.w.Event('input',{bubbles:true}));
  assert.match(site.d.getElementById('pf-hint').textContent,/Probably semester 4/);
  site.d.getElementById('pf-use-guess').click();
  assert.equal(site.d.getElementById('pf-semester').value,'4');
  assert.equal(site.w.KfupmStore.profile().major,'ise');
  assert.equal(site.w.KfupmStore.profile().entryTerm,'251');
  assert.match(site.d.querySelector('.plan-note').textContent,/Summer training|Summer 2026|guide/i);
  const thisTerm=site.d.querySelector('.rec-list');
  assert.ok(thisTerm.querySelectorAll('.rec-row').length>=4);
  assert.match(site.d.getElementById('rec-heading').textContent,/Semester 4/);
  assert.ok(site.d.querySelector('.passed-group input:checked'),'earlier semesters pre-ticked');
  const firstCourse=thisTerm.querySelector('.add-course').dataset.course;
  thisTerm.querySelector('.add-course').click();
  assert.deepEqual([...site.w.KfupmStore.myCourses().map(row=>row.id)],[firstCourse]);
  site.d.getElementById('add-all').click();
  assert.ok(site.w.KfupmStore.myCourses().length>=4);
  // Unticking an earlier course moves it into the "behind" list.
  const earlier=site.d.querySelector('.passed-group input:checked');
  const earlierId=earlier.value;
  earlier.click();
  assert.ok(site.d.querySelector(`.rec-list .add-course[data-course="${earlierId}"]`));
  assert.ok(Array.isArray(site.w.KfupmStore.profile().passed));
  // Export, wipe and restore.
  let saved='';
  site.w.Blob=class{constructor(parts){saved=parts.join('')}};
  site.w.URL.createObjectURL=()=>'blob:x';
  site.w.URL.revokeObjectURL=()=>{};
  site.w.HTMLAnchorElement.prototype.click=function(){site.w.downloaded=this.download};
  site.d.getElementById('data-export').click();
  assert.match(site.w.downloaded,/^kfupm-archive-data-\d{4}-\d{2}-\d{2}\.json$/);
  assert.equal(JSON.parse(saved).format,'kfupm-syllabi-export');
  site.close();
  site=await open('profile/index.html');
  assert.equal(site.w.KfupmStore.myCourses().length,0);
  const file={size:saved.length,text:async()=>saved};
  let input=site.d.getElementById('data-file');
  Object.defineProperty(input,'files',{value:[file],configurable:true});
  input.dispatchEvent(new site.w.Event('change',{bubbles:true}));
  await wait(60);
  assert.match(site.d.getElementById('data-message').textContent,/Restored/);
  assert.equal(site.d.getElementById('pf-major').value,'ise');
  assert.ok(site.w.KfupmStore.myCourses().length>=4);
  input=site.d.getElementById('data-file');
  Object.defineProperty(input,'files',{value:[{size:5,text:async()=>'nope'}],configurable:true});
  input.dispatchEvent(new site.w.Event('change',{bubbles:true}));
  await wait(60);
  assert.match(site.d.getElementById('data-message').textContent,/not a Course Archive export/);
  site.close();

  // First visit: nothing is asked, and nothing redirects.
  site=await open('index.html');
  assert.equal(site.d.querySelector('.modal'),null,'no window on the first visit');
  assert.ok(site.d.querySelector('.site-menu a[href="my-courses/"]').hasAttribute('data-dev-only'),'My courses is hidden');
  assert.ok(site.d.querySelector('.site-menu [data-needs-mistakes]').hidden,'Mistakes link hidden without mistakes');
  site.d.getElementById('login-open').click();
  await wait(60);
  const form=site.d.querySelector('.login-form');
  assert.equal(form.elements.major.options.length>10,true);
  const submit=()=>form.dispatchEvent(new site.w.Event('submit',{cancelable:true,bubbles:true}));
  submit();
  assert.match(form.querySelector('.notice').textContent,/Enter your name/);
  form.elements.name.value='Muaath';submit();
  assert.match(form.querySelector('.notice').textContent,/three-digit term/);
  form.elements.batch.value='251';submit();
  assert.match(form.querySelector('.notice').textContent,/Choose your major/);
  assert.equal(site.w.KfupmStore.loggedIn(),false);
  site.d.querySelector('.modal [data-cancel]').click();
  assert.equal(site.d.querySelector('.modal'),null);
  assert.equal(site.w.KfupmStore.profile().name,undefined,'cancel saves nothing');
  // Logging in saves the profile.
  site.d.getElementById('login-open').click();
  await wait(60);
  const form2=site.d.querySelector('.login-form');
  form2.elements.name.value='  Muaath ';form2.elements.batch.value='251';form2.elements.major.value='ise';
  form2.dispatchEvent(new site.w.Event('submit',{cancelable:true,bubbles:true}));
  assert.match(form2.querySelector('.notice').textContent,/male or female/);
  form2.elements.gender.value='female';
  form2.dispatchEvent(new site.w.Event('submit',{cancelable:true,bubbles:true}));
  const stored=site.w.KfupmStore.profile();
  assert.equal(stored.name,'Muaath');
  assert.equal(stored.entryTerm,'251');
  assert.equal(stored.major,'ise');
  assert.equal(stored.gender,'female');
  assert.equal(stored.semester,4);
  assert.equal(site.w.KfupmStore.loggedIn(),true);
  const blob=site.w.localStorage.getItem('kfupm-user-data');
  site.close();

  // Logged in: name in the menu, and the course list stays the home page.
  site=await open('index.html',{storage:{'kfupm-user-data':blob}});
  assert.equal(site.d.querySelector('.modal'),null);
  assert.equal(site.d.getElementById('login-open'),null);
  assert.equal(site.d.querySelector('.account-chip span').textContent,'Muaath');
  assert.match(site.d.querySelector('.account-chip').href,/profile\/$/);
  assert.doesNotMatch(site.d.querySelector('.nav-primary a').href,/my-courses/);
  site.close();

  // Mistakes appears in the menu only when there are open mistakes.
  const withMistake=JSON.stringify({...JSON.parse(blob),mistakes:{m1:{key:'m1',id:'0123456789ab',course:'ics108',exam:'241-midterm',format:'mcq',text:'x',wrong:1,right:0,streak:0,mastered:false,last:1}}});
  site=await open('index.html',{storage:{'kfupm-user-data':withMistake}});
  assert.equal(site.d.querySelector('.site-menu [data-needs-mistakes]').hidden,false);
  site.close();

  // Continue strip on the home page.
  site=await open('index.html',{storage:{'kfupm-user-data':blob}});
  site.w.KfupmStore.remember({href:'courses/ics108/exam/?mode=infinite',title:'ICS108 · Infinite Questions'});
  const blob2=site.w.localStorage.getItem('kfupm-user-data');
  site.close();
  site=await open('index.html',{storage:{'kfupm-user-data':blob2}});
  assert.match(site.d.querySelector('.continue-strip a').href,/courses\/ics108\/exam\/\?mode=infinite$/);
  site.close();

  // My courses: cards, countdown, goal and calendar.
  const seeded=(extra={})=>JSON.stringify({version:2,bookmarks:{},mistakes:{
    m1:{key:'m1',id:'0123456789ab',course:'ics108',exam:'241-midterm',format:'mcq',text:'x',wrong:1,right:0,streak:0,mastered:false,last:1},
  },stats:{},history:{},profile:{skipped:true},courses:{ics108:{added:true},ics321:{added:true},eng101:{added:true},phys101:{added:false}},dates:{ics108:inDays(10)},activity:{[iso(new Date())]:{ics108:4}},recent:null,...extra});
  site=await open('my-courses/index.html',{modify:data=>({...data,terms:{}}),storage:{'kfupm-user-data':seeded(),'kfupm-exams:ics108:infinite':JSON.stringify({cleared:['a','b','c'],seen:['a','b','c','d']})}});
  const cards=[...site.d.querySelectorAll('.my-card')];
  assert.deepEqual([...cards.map(card=>card.dataset.course)].sort(),['ics108','ics321']);
  const card=site.d.querySelector('[data-course=ics108]');
  assert.match(card.querySelector('.countdown').textContent,/Final in 10 days/);
  assert.match(card.querySelector('.countdown').textContent,/your date/);
  assert.match(card.textContent,/3 of \d+ questions cleared/);
  assert.match(card.querySelector('.progress-line a').textContent,/1 open mistake/);
  assert.match(card.querySelector('.goal-line').textContent,/Today 4/);
  assert.match(card.querySelector('.goal-line').textContent,/a day finishes everything/);
  assert.match(card.querySelector('.my-actions a.primary').href,/courses\/ics108\/exam\/\?mode=infinite$/);
  assert.equal(card.querySelectorAll('.my-actions .button').length,3);
  const goal=card.querySelector('.my-goal');
  change(site.w,goal,'12');
  assert.equal(site.w.KfupmStore.myCourses().find(row=>row.id==='ics108').goal,12);
  assert.match(site.d.querySelector('[data-course=ics108] .goal-line').textContent,/Today 4 \/ 12/);
  // Remove and the date field.
  change(site.w,site.d.querySelector('[data-course=ics321] .my-date'),inDays(3));
  assert.match(site.d.querySelector('[data-course=ics321] .countdown').textContent,/Final in 3 days/);
  let ical='';
  site.w.Blob=class{constructor(parts){ical=parts.join('')}};
  site.w.URL.createObjectURL=()=>'blob:x';
  site.w.URL.revokeObjectURL=()=>{};
  site.w.HTMLAnchorElement.prototype.click=function(){site.w.downloaded=this.download};
  site.d.getElementById('calendar-download').click();
  assert.equal(site.w.downloaded,'kfupm-study-plan.ics');
  assert.equal((ical.match(/BEGIN:VEVENT/g)||[]).length,4);
  assert.match(ical,/SUMMARY:ICS108 final exam/);
  assert.match(ical,/SUMMARY:Practice ICS321/);
  assert.match(ical,/RRULE:FREQ=DAILY;UNTIL=\d{8}T235959/);
  site.d.querySelector('[data-course=ics321] .remove-course').click();
  assert.equal(site.d.querySelectorAll('.my-card').length,1);
  // Add a course from the small window.
  assert.equal(site.d.querySelector('.modal'),null);
  site.d.getElementById('mc-add-open').click();
  await wait(20);
  assert.ok(site.d.querySelector('.modal #mc-add-form'));
  assert.ok(!site.d.querySelector('#mc-options option[value="ICS108"]'),'courses already added are not offered');
  const addForm=site.d.getElementById('mc-add-form');
  site.d.getElementById('mc-add').value='nope 999';
  addForm.dispatchEvent(new site.w.Event('submit',{cancelable:true,bubbles:true}));
  assert.match(site.d.getElementById('mc-message').textContent,/No archive course/);
  assert.ok(site.d.querySelector('.modal'),'stays open on an error');
  site.d.getElementById('mc-add').value='ICS 321';
  addForm.dispatchEvent(new site.w.Event('submit',{cancelable:true,bubbles:true}));
  assert.equal(site.d.querySelector('.modal'),null,'closes after adding');
  assert.equal(site.d.querySelectorAll('.my-card').length,2);
  site.d.getElementById('mc-add-open').click();
  site.d.querySelector('.modal-close').click();
  assert.equal(site.d.querySelector('.modal'),null);
  assert.match(site.d.getElementById('materials-list').textContent,/No official links|ics108|ICS108/i);
  site.close();

  // Official dates (registrar data in the build) win over a student's own date.
  site=await open('my-courses/index.html',{modify:data=>({...data,current_term:261}),storage:{'kfupm-user-data':seeded({courses:{ics202:{added:true},ae403:{added:true}},dates:{ics202:'2030-01-01',ae403:inDays(4)}})}});
  const official=site.d.querySelector('[data-course=ics202] .countdown').textContent;
  assert.match(official,/official/);
  assert.match(official,/19:00/);
  assert.equal(site.d.querySelector('[data-course=ics202] .my-date'),null,'no date field when the registrar date exists');
  assert.match(site.d.querySelector('[data-course=ae403] .countdown').textContent,/your date/);
  site.close();

  // Empty state.
  site=await open('my-courses/index.html');
  assert.match(site.d.getElementById('my-grid').textContent,/No courses yet/);
  site.close();
  console.log('PASS: profile, recommendations, data backup, My courses, goals and calendar export.');
})().catch(error=>{console.error(error);process.exit(1)});
