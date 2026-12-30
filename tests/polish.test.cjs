const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const {open,wait,ROOT} = require('./helpers.cjs');

const key=(w,init)=>w.document.dispatchEvent(new w.KeyboardEvent('keydown',{bubbles:true,cancelable:true,...init}));

async function serviceWorker() {
  const source=fs.readFileSync(path.join(ROOT,'sw.js'),'utf8');
  const core=JSON.parse(source.match(/const CORE = (\[.*\]);/)[1]);
  for (const entry of core) {
    if (entry==='./') continue;
    assert.ok(fs.existsSync(path.join(ROOT,entry)),`precached file exists: ${entry}`);
  }
  assert.ok(core.some(entry=>/^assets\/exam\.[0-9a-f]{16}\.js$/.test(entry)));
  assert.ok(core.includes('search-index.json'));
  const listeners={};
  const stores={};
  const makeCache=name=>stores[name]||(stores[name]=new Map());
  const caches={
    open:async name=>{const map=makeCache(name);return {put:async(request,response)=>{map.set(request.url||request,response)},add:async request=>{map.set(request.url,{ok:true})},keys:async()=>[...map.keys()],delete:async k=>map.delete(k)}},
    match:async(request)=>{for(const map of Object.values(stores)){const url=request.url||request;if(map.has(url))return map.get(url)}},
    keys:async()=>Object.keys(stores),
    delete:async name=>delete stores[name],
  };
  let online=true;
  const calls=[];
  const sandbox={
    self:{addEventListener:(type,fn)=>{listeners[type]=fn},registration:{scope:'https://archive.test/'},location:{origin:'https://archive.test'},skipWaiting:async()=>{},clients:{claim:async()=>{}}},
    caches,URL,Request:class{constructor(url){this.url=String(url)}},
    Response:{error:()=>({error:true})},
    fetch:async request=>{calls.push(request.url);if(!online)throw new Error('offline');return {ok:true,type:'basic',url:request.url,clone(){return this}}},
    Promise,console,
  };
  vm.createContext(sandbox);
  vm.runInContext(source,sandbox);
  const run=request=>{let result;listeners.fetch({request,respondWith:value=>{result=value}});return result};
  // Old caches are removed on activate.
  stores['kfupm-site-old']=new Map();
  let waited;
  listeners.activate({waitUntil:value=>{waited=value}});
  await waited;
  assert.ok(!('kfupm-site-old' in stores));
  // Non-GET and cross-origin requests are left alone.
  assert.equal(run({method:'POST',url:'https://archive.test/x'}),undefined);
  assert.equal(run({method:'GET',url:'https://www.googletagmanager.com/gtag/js'}),undefined);
  // Pages: network first, then cached copy when offline.
  const page={method:'GET',url:'https://archive.test/courses/ics108/'};
  assert.equal((await run(page)).ok,true);
  online=false;
  assert.equal((await run(page)).url,page.url);
  assert.equal((await run({method:'GET',url:'https://archive.test/courses/ics999/'})).error,true);
  // Fingerprinted assets: cache first.
  online=true;
  const asset={method:'GET',url:'https://archive.test/assets/app.0123456789abcdef.js'};
  await run(asset);
  const before=calls.length;
  online=false;
  assert.equal((await run(asset)).url,asset.url);
  assert.equal(calls.length,before);
}

(async()=>{
  // Search palette (profile skipped so the first-visit window is not in the way).
  const skipped=JSON.stringify({version:2,bookmarks:{},mistakes:{},stats:{},history:{},profile:{skipped:true},courses:{},dates:{},activity:{},recent:null});
  let site=await open('index.html',{storage:{'kfupm-user-data':skipped}});
  assert.ok(site.d.getElementById('palette-open'));
  assert.equal(site.d.querySelector('.palette'),null,'closed until used');
  key(site.w,{key:'k',ctrlKey:true});
  await wait(60);
  const palette=site.d.querySelector('.palette');
  assert.equal(palette.hidden,false);
  const input=palette.querySelector('input');
  assert.equal(site.d.activeElement,input);
  assert.ok(palette.querySelectorAll('[role=option]').length>=5,'pages listed before typing');
  input.value='ics 108';
  input.dispatchEvent(new site.w.Event('input',{bubbles:true}));
  let options=[...palette.querySelectorAll('[role=option]')];
  assert.equal(options[0].querySelector('strong').textContent,'ICS108');
  assert.match(options[0].getAttribute('href'),/courses\/ics108\/$/);
  assert.equal(options[0].getAttribute('aria-selected'),'true');
  input.value='ics10';
  input.dispatchEvent(new site.w.Event('input',{bubbles:true}));
  options=[...palette.querySelectorAll('[role=option]')];
  assert.ok(options.length>1&&options.every(option=>option.textContent.toUpperCase().includes('ICS10')||/ics10/i.test(option.href)));
  input.dispatchEvent(new site.w.KeyboardEvent('keydown',{key:'ArrowDown',bubbles:true}));
  assert.equal(palette.querySelectorAll('[aria-selected=true]').length,1);
  assert.equal(input.getAttribute('aria-activedescendant'),'palette-1');
  // Title words work too, and nonsense shows an empty message.
  input.value='operating systems';
  input.dispatchEvent(new site.w.Event('input',{bubbles:true}));
  assert.match(palette.querySelector('[role=option]').textContent,/Operating Systems/i);
  input.value='zzzzqqq';
  input.dispatchEvent(new site.w.Event('input',{bubbles:true}));
  assert.match(palette.textContent,/No matches/);
  assert.equal(palette.querySelectorAll('[role=option]').length,0);
  key(site.w,{key:'Escape'});
  assert.equal(palette.hidden,true);
  // "/" opens it, but not while typing in a field.
  site.d.getElementById('search')?.focus();
  const field=site.d.querySelector('input:not([type=hidden]), select');
  if (field) { field.focus(); field.dispatchEvent(new site.w.KeyboardEvent('keydown',{key:'/',bubbles:true,cancelable:true})); assert.equal(palette.hidden,true); }
  site.d.body.focus();
  key(site.w,{key:'/'});
  assert.equal(palette.hidden,false);
  site.d.getElementById('palette-open').click();
  site.close();

  // Feedback link stays hidden until configured, and the offline files are generated.
  site=await open('index.html',{storage:{'kfupm-user-data':skipped}});
  assert.equal(site.d.querySelector('.site-menu a[href*="forms"]'),null);
  assert.ok(!/Send feedback/.test(site.d.querySelector('.site-menu').textContent));
  site.close();
  await serviceWorker();
  console.log('PASS: quick search, offline worker and feedback slot.');
})().catch(error=>{console.error(error);process.exit(1)});
