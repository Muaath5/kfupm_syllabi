const assert = require('node:assert/strict');
const {open} = require('./helpers.cjs');

(async()=>{
  // Existing tester data survives the migration untouched.
  const legacy={
    'kfupm-archive-preferences':JSON.stringify({major:'ise',bookmarks:{'courses/ics108/#syllabus-261':'Syllabus'}}),
    'kfupm-theme':'dark',
    'kfupm-exams:ics108':JSON.stringify({'old:241-midterm:exam':{answers:[0]}}),
    'kfupm-exams:ics108:infinite':JSON.stringify({seen:['a'],cleared:['a'],streak:2,bestStreak:3}),
    'kfupm-exams:ics108:missed':JSON.stringify(['a'.repeat(32),'b'.repeat(32)]),
  };
  let site=await open('index.html',{storage:legacy});
  const store=site.w.KfupmStore;
  assert.equal(store.VERSION,2);
  const data=store.read();
  assert.equal(data.version,2);
  assert.deepEqual(Object.keys(data.mistakes).sort(),['a'.repeat(32),'b'.repeat(32)]);
  assert.equal(data.mistakes['a'.repeat(32)].course,'ics108');
  assert.equal(data.mistakes['a'.repeat(32)].stub,true);
  for (const [key,value] of Object.entries(legacy)) {
    if (key==='kfupm-archive-preferences') continue; // the catalog page adds its filter defaults
    assert.equal(site.w.localStorage.getItem(key),value,key);
  }
  const prefs=JSON.parse(site.w.localStorage.getItem('kfupm-archive-preferences'));
  assert.equal(prefs.major,'ise');
  assert.deepEqual(prefs.bookmarks,{'courses/ics108/#syllabus-261':'Syllabus'});
  assert.equal(JSON.parse(site.w.localStorage.getItem('kfupm-user-data')).version,2);

  // Bookmarks need a builder-issued id and toggle on and off.
  assert.equal(store.toggleBookmark({id:'not valid',course:'ics108'}),false);
  const meta={id:'0123456789ab',key:'c'.repeat(32),course:'ics108',exam:'241-midterm',format:'mcq',section:'2.1',text:'What is **x**? ![f](a.png) $x^2$'};
  assert.equal(store.toggleBookmark(meta),true);
  assert.equal(store.hasBookmark(meta.id),true);
  assert.equal(store.bookmarks()[0].text,'What is **x**? [figure] x^2');
  assert.equal(store.toggleBookmark(meta),false);
  assert.equal(store.bookmarks().length,0);

  // Mistakes: wrong answers queue, two correct in a row master, a new miss reopens.
  store.recordAnswer(meta,false);
  assert.deepEqual([...store.activeKeys('ics108')].sort(),['a'.repeat(32),'b'.repeat(32),meta.key].sort());
  assert.equal(JSON.parse(site.w.localStorage.getItem('kfupm-exams:ics108:missed')).includes(meta.key),true);
  store.recordAnswer(meta,true);
  assert.equal(store.mistakes({course:'ics108'}).some(row=>row.key===meta.key),true);
  store.recordAnswer(meta,true);
  assert.equal(store.mistakes({course:'ics108'}).some(row=>row.key===meta.key),false);
  assert.equal(store.mistakes({course:'ics108',mastered:true})[0].key,meta.key);
  store.recordAnswer(meta,false);
  assert.equal(store.mistakes({course:'ics108'})[0].streak,0);
  store.setMastered(meta.key,true);
  assert.equal(store.activeKeys('ics108').has(meta.key),false);
  store.setMastered(meta.key,false);
  assert.equal(store.mistakes({course:'ics108',chapter:'2',chapterSet:''})[0].key,meta.key);
  assert.deepEqual(JSON.parse(JSON.stringify(store.chapterStats('ics108'))),{':2':{answered:4,correct:2}});

  // History keeps only the newest 50 entries.
  for (let i=0;i<60;i++) store.pushHistory('ics108',{key:String(i)});
  assert.equal(store.history('ics108').length,50);
  assert.equal(store.history('ics108')[0].key,'10');

  // Export and import round trip, merge, and validation.
  const exported=store.exportData();
  assert.equal(exported.format,'kfupm-syllabi-export');
  assert.ok(exported.keys['kfupm-theme']);
  assert.ok(!Object.keys(exported.keys).some(name=>!name.startsWith('kfupm-')));
  const text=JSON.stringify(exported);
  site.close();
  site=await open('index.html');
  const fresh=site.w.KfupmStore;
  assert.equal(fresh.mistakes({course:'ics108'}).length,0);
  const summary=fresh.importData(text);
  assert.ok(summary.imported>=5);
  assert.equal(fresh.history('ics108').length,50);
  assert.equal(site.w.localStorage.getItem('kfupm-theme'),'dark');
  assert.throws(()=>fresh.importData('{"format":"other"}'),/not a Course Archive export/);
  assert.throws(()=>fresh.importData(JSON.stringify({...exported,version:99})),/newer version/);
  assert.throws(()=>fresh.importData(JSON.stringify({...exported,keys:{'evil':'1'}})),/Unexpected entry/);
  assert.throws(()=>fresh.importData('not json'),/not a Course Archive export/);
  fresh.toggleBookmark({...meta,id:'ffffffffffff'});
  fresh.importData(text,'merge');
  assert.ok(fresh.hasBookmark('ffffffffffff'));
  assert.ok(fresh.mistakes({course:'ics108'}).length>=2);
  site.close();

  // A record written by a newer release is read but never overwritten.
  const future=JSON.stringify({version:9,mistakes:{x:{key:'x'}}});
  site=await open('index.html',{storage:{'kfupm-user-data':future}});
  site.w.KfupmStore.toggleBookmark(meta);
  assert.equal(site.w.localStorage.getItem('kfupm-user-data'),future);
  site.close();
  console.log('PASS: storage migrations, bookmarks, mistakes, history, export and import.');
})().catch(error=>{console.error(error);process.exit(1)});
