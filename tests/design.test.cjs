const assert = require('node:assert/strict');
const {open,wait,change} = require('./helpers.cjs');

(async()=>{
  // Course tabs: only the material a course has, named in the address and remembered per course.
  let site=await open('courses/ics108/index.html');
  const tabs=()=>[...site.d.querySelectorAll('#course-resource-nav a:not([data-dev-only])')].map(a=>a.getAttribute('href'));
  assert.ok(tabs().includes('#overview') && tabs().includes('#exams') && tabs().includes('#books'));
  assert.ok(!tabs().includes('#slides') && !tabs().includes('#projects'));
  assert.equal(site.w.location.hash,'');
  site.d.querySelector('#course-resource-nav a[href="#books"]').click();
  assert.equal(site.w.location.hash,'#books');
  const preferences=site.w.localStorage.getItem('kfupm-archive-preferences');
  site.close();
  site=await open('courses/ics108/index.html',{storage:{'kfupm-archive-preferences':preferences}});
  assert.equal(site.w.location.hash,'#books');
  assert.ok(!site.d.getElementById('books').hidden && site.d.getElementById('overview').hidden);
  site.close();
  // An address wins over the remembered tab, and a link to one file opens its tab.
  site=await open('courses/ics108/index.html',{query:'#syllabus-252',storage:{'kfupm-archive-preferences':preferences}});
  assert.ok(!site.d.getElementById('overview').hidden);
  site.close();
  site=await open('courses/ics108/index.html',{query:'#exam-241-midterm'});
  assert.ok(!site.d.getElementById('exams').hidden);
  assert.ok(site.d.querySelector('.exam-table td.drawer #exam-241-midterm'));
  site.close();
  // Addresses from the old page layout still land somewhere useful.
  site=await open('courses/ics108/index.html',{query:'#materials'});
  assert.ok(!site.d.getElementById('books').hidden);
  site.close();

  // Pinned courses show on the home page.
  site=await open('courses/ics108/index.html');
  const pin=site.d.getElementById('pin-course');
  assert.equal(pin.textContent,'Pin');
  pin.click();
  assert.equal(pin.textContent,'Pinned');
  const data=site.w.localStorage.getItem('kfupm-user-data');
  site.close();
  site=await open('index.html',{storage:{'kfupm-user-data':data}});
  assert.deepEqual([...site.d.querySelectorAll('#pins a')].map(a=>a.textContent),['ICS108']);

  // Continue strip: closing it leaves nothing behind.
  assert.equal(site.d.querySelector('.continue-strip'),null);
  site.w.KfupmStore.remember({href:'courses/ics108/exam/?mode=infinite',title:'ICS108 · Endless Practice'});
  const recent=site.w.localStorage.getItem('kfupm-user-data');
  site.close();
  site=await open('index.html',{storage:{'kfupm-user-data':recent}});
  site.d.querySelector('.continue-strip .dismiss').click();
  assert.equal(site.d.querySelector('.continue-strip'),null);
  assert.equal(site.d.getElementById('resume-slot').childElementCount,0);
  const dismissed=site.w.localStorage.getItem('kfupm-user-data');
  site.close();
  site=await open('index.html',{storage:{'kfupm-user-data':dismissed}});
  assert.equal(site.d.querySelector('.continue-strip'),null);

  // Menu, text size.
  const menu=site.d.getElementById('site-menu');
  assert.ok(menu.hidden);
  site.d.getElementById('menu-open').click();
  assert.ok(!menu.hidden);
  site.d.body.click();
  assert.ok(menu.hidden);
  site.d.querySelector('.tabbar [data-menu]').click();
  assert.ok(!menu.hidden);
  site.d.getElementById('size-toggle').click();
  assert.equal(site.d.documentElement.dataset.size,'large');
  assert.equal(site.w.localStorage.getItem('kfupm-size'),'large');
  site.d.getElementById('size-toggle').click();
  site.d.getElementById('size-toggle').click();
  assert.equal(site.d.documentElement.dataset.size,undefined);
  site.close();

  // Progress counts distinct questions answered in a course.
  site=await open('courses/ics108/index.html');
  const answered={id:'0123456789ab',key:'k1',course:'ics108',exam:'241-midterm',format:'mcq',section:'7.1',text:'x'};
  site.w.KfupmStore.recordAnswer(answered,false);
  site.w.KfupmStore.recordAnswer(answered,false);
  const progressed=site.w.localStorage.getItem('kfupm-user-data');
  site.close();
  site=await open('courses/ics108/index.html',{storage:{'kfupm-user-data':progressed}});
  assert.match(site.d.querySelector('#exams .progress-text').textContent,/^1 of \d+ answered, 1 to retry$/);
  site.close();

  // Instructors: by name or course, and by department.
  site=await open('instructors/index.html');
  const visible=()=>[...site.d.querySelectorAll('.instructor-list li:not([hidden])')];
  const everyone=visible().length;
  change(site.w,site.d.getElementById('instructor-department'),'ICS');
  assert.ok(visible().length>0 && visible().length<everyone);
  assert.ok(visible().every(row=>row.dataset.dept.split(' ').includes('ICS')));
  change(site.w,site.d.getElementById('instructor-search'),'zzzzqq','input');
  assert.equal(visible().length,0);
  site.close();
  console.log('PASS: course tabs, pins, continue strip, menu, text size, progress and instructor filters.');
})().catch(error=>{console.error(error);process.exit(1)});
