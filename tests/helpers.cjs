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

module.exports={ROOT,wait,open,change};
