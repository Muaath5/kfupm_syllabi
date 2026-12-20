const assert = require('node:assert/strict');
const {open,wait,change} = require('./helpers.cjs');

const page='courses/ics108/exam/index.html';
const ids={miss:'aaaaaaaaaaaa',shared:'bbbbbbbbbbbb',final:'cccccccccccc',other:'dddddddddddd'};
const questions={
  midterm:[
    {question_text:'Saved miss',options:['Right','Wrong','Maybe'],correct_index:0,explanation:['Because.']},
    {question_text:'Shared question',options:['Right','Wrong'],correct_index:0},
  ],
  final:[
    {question_text:'Shared question',options:['Wrong','Right'],correct_index:1},
    {question_text:'Final only',options:['Right','Wrong'],correct_index:0},
  ],
};
const bank={
  modify:data=>{
    data.exams=[[241,'midterm',['miss','shared'],[ids.miss,ids.shared]],[252,'final',['shared','final-only'],[ids.final,ids.other]]].map(([term,assessment,question_keys,question_ids])=>({
      term,assessment,title:assessment==='final'?'Final 252':'Midterm 241',chapter_set:'set',
      files:{mcq:{file:'old_exams/'+assessment+'.json',count:2,chapters:[],revision:assessment,question_keys,question_ids}},
    }));
    return data;
  },
  questionData:file=>questions[file.endsWith('/midterm.json')?'midterm':'final'],
  random:()=>0,
};
const select=(site,q,v)=>site.d.querySelector(`${q} input[value="${v}"]`).click();

(async()=>{
  // Regular exam: tools, bookmarks and the report panel.
  let site=await open(page,{...bank,query:'?exam=241-midterm'});
  assert.equal(site.d.querySelectorAll('.question-tools .question-save').length,2);
  const save=site.d.querySelector('#question-1 .question-save');
  assert.equal(save.getAttribute('aria-pressed'),'false');
  save.click();
  assert.equal(save.getAttribute('aria-pressed'),'true');
  assert.equal(site.w.KfupmStore.bookmarks()[0].id,ids.miss);
  assert.equal(site.w.KfupmStore.bookmarks()[0].text,'Saved miss');
  site.d.querySelector('#question-1 .report-open').click();
  const panel=site.d.querySelector('#question-1 .report-panel');
  assert.ok(panel);
  assert.match(panel.querySelector('.report-preview').value,/^Syllabi Website Question Report: Invalid Question\n/);
  site.d.querySelector('#question-1 input[value=answer]').click();
  assert.equal(panel.querySelector('[data-for=answer]').hidden,false);
  panel.querySelector('.report-send').click();
  assert.equal(panel.querySelector('.report-error').hidden,false);
  change(site.w,panel.querySelector('.report-suggested'),'1');
  change(site.w,panel.querySelector('.report-note'),'The key is wrong & it says "Maybe"','input');
  const href=new URL(panel.querySelector('.report-send').href);
  assert.equal(href.origin+href.pathname,'https://t.me/share/url');
  const text=href.searchParams.get('text');
  assert.match(text,/^Syllabi Website Question Report: Wrong Answer\nCourse: ICS108\nExam: Midterm 241 \(241-midterm\)\nFormat: MCQ\nQuestion number: 1\nQuestion ID: aaaaaaaaaaaa\nFile: archive\/courses\/ics\/108\/old_exams\/midterm\.json \[0\]\n/);
  assert.match(text,/Site marks correct: options\[0\] \(A\) "Right"/);
  assert.match(text,/I think the correct answer is: options\[1\] \(B\) "Wrong"/);
  assert.match(text,/Note: The key is wrong & it says "Maybe"/);
  assert.doesNotMatch(text,/Link:/);
  assert.equal(href.searchParams.get('url'),'https://syllabi.muaath.dev/courses/ics108/exam/?exam=241-midterm&format=mcq&practice=1&q=aaaaaaaaaaaa');
  assert.match(panel.querySelector('.report-preview').value,/Link: https:\/\/syllabi\.muaath\.dev\/courses\/ics108\/exam\/\?exam=241-midterm/);
  assert.match(panel.querySelector('.report-preview').value,/Site version: [0-9a-f]{8}$/);
  assert.equal(site.w.KfupmReport.shareUrl({link:'https://x.test/'},'@mention').includes('text=%20%40mention'),true);
  site.d.querySelector('#question-1 .report-cancel').click();
  assert.equal(site.d.querySelector('.report-panel'),null);

  // Submit with one wrong answer: the score screen links to the mistakes review.
  select(site,'#question-1',1);
  select(site,'#question-2',0);
  site.d.getElementById('submit-exam').click();
  const reviewLink=site.d.querySelector('.review-mistakes');
  assert.equal(reviewLink.getAttribute('href'),'?mode=mistakes&exam=241-midterm');
  const [mistake]=site.w.KfupmStore.mistakes({course:'ics108'});
  assert.equal(mistake.key,'miss');
  assert.equal(mistake.id,ids.miss);
  assert.equal(mistake.exam,'241-midterm');
  assert.equal(mistake.text,'Saved miss');
  const storage=Object.fromEntries(Object.keys(site.w.localStorage).map(name=>[name,site.w.localStorage.getItem(name)]));
  site.close();

  // Mistakes review shows the right answer and explanation without a score.
  site=await open(page,{...bank,query:'?mode=mistakes&exam=241-midterm',storage});
  assert.match(site.d.querySelector('h1').textContent,/Mistakes review/);
  assert.equal(site.d.querySelectorAll('.exam-question').length,1);
  assert.ok(site.d.querySelector('.exam-option.correct input[value="0"]:disabled'));
  assert.match(site.d.querySelector('.explanation').textContent,/Because/);
  assert.match(site.d.querySelector('.answer-feedback').textContent,/Missed 1 time/);
  assert.equal(site.d.getElementById('score'),null);
  assert.ok(site.d.querySelector('a.button[href*="retake=1"]'));
  site.d.querySelector('.mastered-toggle').click();
  assert.equal(site.w.KfupmStore.mistakes({course:'ics108'}).length,0);
  site.d.querySelector('.mastered-toggle').click();
  assert.equal(site.w.KfupmStore.mistakes({course:'ics108'}).length,1);
  site.close();

  // Filters that match nothing explain why; retake masters after two correct rounds.
  site=await open(page,{...bank,query:'?mode=mistakes&exam=252-final',storage});
  assert.match(site.d.querySelector('.notice').textContent,/No open mistakes/);
  site.close();
  for (const round of [1,2]) {
    site=await open(page,{...bank,query:'?mode=mistakes&retake=1',storage});
    assert.equal(site.d.querySelectorAll('.exam-question').length,1);
    const right=[...site.d.querySelectorAll('#question-1 input')].find(input=>input.closest('.exam-option').querySelector('.option-content').textContent.trim()==='Right');
    right.click();
    site.d.getElementById('submit-exam').click();
    assert.equal(site.w.KfupmStore.mistakes({course:'ics108'}).length,round===1?1:0);
    Object.assign(storage,Object.fromEntries(Object.keys(site.w.localStorage).map(name=>[name,site.w.localStorage.getItem(name)])));
    site.close();
  }
  site=await open(page,{...bank,query:'?mode=mistakes',storage});
  assert.match(site.d.querySelector('.notice').textContent,/No open mistakes/);
  assert.equal(site.w.KfupmStore.mistakes({course:'ics108',mastered:true}).length,1);
  site.close();

  // Saved questions practice and deep links.
  site=await open(page,{...bank,query:'?mode=saved',storage});
  assert.match(site.d.querySelector('h1').textContent,/Saved questions/);
  assert.equal(site.d.querySelectorAll('.exam-question').length,1);
  assert.equal(site.d.querySelector('.question-save').getAttribute('aria-pressed'),'true');
  site.close();
  site=await open(page,{...bank,query:`?exam=252-final&format=mcq&practice=1&q=${ids.other}`});
  assert.ok(site.d.querySelector('#question-2.linked-question'));
  site.close();

  // Infinite: Previous shows the earlier question read-only; Next returns to the live one.
  site=await open(page,{...bank,query:'?mode=infinite'});
  assert.equal(site.d.getElementById('infinite-previous'),null);
  const first=site.d.querySelector('#infinite-prompt').textContent.trim();
  select(site,'#infinite-question',0);
  site.d.getElementById('infinite-next').click();
  const second=site.d.querySelector('#infinite-prompt').textContent.trim();
  assert.notEqual(first,second);
  assert.equal(site.w.KfupmStore.history('ics108').length,1);
  site.d.getElementById('infinite-previous').click();
  await wait();
  assert.equal(site.d.querySelector('#infinite-prompt').textContent.trim(),first);
  assert.match(site.d.querySelector('.previous-banner').textContent,/read-only/);
  assert.ok(site.d.querySelectorAll('#infinite-question input:disabled').length>=2);
  assert.equal(site.d.querySelectorAll('#infinite-question input:checked').length,1);
  assert.equal(site.d.getElementById('infinite-previous'),null);
  assert.ok(site.d.querySelector('#infinite-question .question-save'));
  site.d.getElementById('infinite-return').click();
  assert.equal(site.d.querySelector('#infinite-prompt').textContent.trim(),second);
  assert.equal(site.d.getElementById('infinite-feedback'),null);
  assert.ok(site.d.getElementById('infinite-previous'));
  site.close();

  // Mistakes page: filters, chapter accuracy, mastery.
  const rec=(key,course,exam,set,chapter,text,extra={})=>({key,id:'0123456789ab',course,exam,format:'mcq',chapterSet:set,chapter,section:chapter,text,wrong:2,right:0,streak:0,mastered:false,manual:false,last:Date.now(),...extra});
  const seeded=JSON.stringify({version:2,bookmarks:{},mistakes:{
    m1:rec('m1','math101','251-final','larson-7e-261','2','Limit question'),
    m2:rec('m2','math101','251-major1','larson-7e-261','3','Derivative question'),
    m3:rec('m3','math101','251-final','larson-7e-261','2','Old mastered',{mastered:true}),
    i1:rec('i1','ics108','241-midterm','241-midterm','','Loop question'),
  },stats:{math101:{'larson-7e-261:2':{answered:4,correct:1},'larson-7e-261:3':{answered:2,correct:2}}},history:{},profile:{},courses:{},dates:{},recent:null});
  site=await open('mistakes/index.html',{storage:{'kfupm-user-data':seeded}});
  assert.match(site.d.querySelector('.mistakes-bar').textContent,/3 open mistakes · 1 mastered/);
  assert.equal(site.d.querySelectorAll('.mistake-row').length,3);
  assert.equal(site.d.querySelector('[data-view]'),null);
  change(site.w,site.d.getElementById('mistakes-course'),'math101');
  assert.equal(site.d.querySelectorAll('.mistake-row').length,2);
  assert.match(site.d.querySelector('a.button.primary').href,/courses\/math101\/exam\/\?mode=mistakes&retake=1$/);
  change(site.w,site.d.getElementById('mistakes-exam'),'251-major1');
  assert.deepEqual([...site.d.querySelectorAll('.mistake-text')].map(node=>node.textContent),['Derivative question']);
  assert.match(site.d.querySelector('a.button.primary').href,/mode=mistakes&retake=1&exam=251-major1$/);
  change(site.w,site.d.getElementById('mistakes-exam'),'');
  site.d.getElementById('mistakes-mastered').click();
  assert.equal(site.d.querySelectorAll('.mistake-row').length,3);
  site.d.getElementById('mistakes-mastered').click();
  site.d.querySelector('[data-view=chapters]').click();
  const rows=[...site.d.querySelectorAll('.chapter-row')];
  assert.ok(rows.length>=3);
  const two=rows.find(row=>/Chapter 2|\b2\b/.test(row.querySelector('h3').textContent)&&/25% correct/.test(row.textContent));
  assert.ok(two,'chapter 2 accuracy bar');
  assert.equal(two.querySelector('.bar span').style.width,'25%');
  assert.match(two.textContent,/1 open mistake/);
  assert.match(two.querySelector('a.button.primary').href,/chapter=larson-7e-261%3A2/);
  two.querySelector('button').click();
  assert.deepEqual([...site.d.querySelectorAll('.mistake-text')].map(node=>node.textContent),['Limit question']);
  site.d.querySelector('.mistake-row button').click();
  assert.equal(site.w.KfupmStore.mistakes({course:'math101'}).length,1);
  site.close();
  site=await open('mistakes/index.html');
  assert.match(site.d.getElementById('mistakes-view').textContent,/Nothing here yet/);
  site.close();

  // Saved page: question tab with practice link and removal.
  const bookmarkBlob=JSON.stringify({version:2,bookmarks:{aaaaaaaaaaaa:{id:'aaaaaaaaaaaa',course:'ics108',exam:'241-midterm',format:'mcq',text:'Saved loop question',t:2},bbbbbbbbbbbb:{id:'bbbbbbbbbbbb',course:'ics108',exam:'241-midterm',format:'written',text:'Write code',t:1}},mistakes:{},stats:{},history:{},profile:{},courses:{},dates:{},recent:null});
  site=await open('saved/index.html',{storage:{'kfupm-user-data':bookmarkBlob}});
  assert.equal(site.d.getElementById('tab-questions').textContent.trim(),'Questions (2)');
  assert.equal(site.d.getElementById('saved-questions').hidden,true);
  site.d.getElementById('tab-questions').click();
  assert.equal(site.d.getElementById('saved-questions').hidden,false);
  assert.equal(site.d.getElementById('saved-resources').hidden,true);
  assert.match(site.d.querySelector('#saved-questions a.button.primary').textContent,/Practice these \(1\)/);
  assert.match(site.d.querySelector('#saved-questions a.button.primary').href,/mode=saved$/);
  assert.match(site.d.querySelector('#saved-questions .mistake-text a').href,/exam=241-midterm&format=mcq&practice=1&q=aaaaaaaaaaaa/);
  site.d.querySelector('#saved-questions .resource-save').click();
  assert.equal(site.w.KfupmStore.bookmarks().length,1);
  site.close();

  console.log('PASS: question tools, reports, mistakes review and retake, saved practice and Infinite history.');
})().catch(error=>{console.error(error);process.exit(1)});
