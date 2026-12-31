(() => {
  'use strict';
  const course = JSON.parse(document.getElementById('catalog-data').textContent);
  const host = document.getElementById('exam-view');
  const paper = document.getElementById('print-area');
  const root = new URL(document.body.dataset.root, document.baseURI);
  const courseRoot = new URL(`courses/${course.id}/`, root);
  const query = new URLSearchParams(location.search);
  const storageKey = `kfupm-exams:${course.id}`;
  const infiniteKey = `${storageKey}:infinite`;
  const saved = readCache(storageKey,{});
  let timer;
  const loaded = new Map();
  function readCache(key, fallback) {
    try { return JSON.parse(localStorage.getItem(key)) ?? fallback; } catch { return fallback; }
  }
  function writeCache(key, value) {
    try { localStorage.setItem(key, JSON.stringify(value)); } catch {}
  }
  function persist() { writeCache(storageKey,saved); }
  const store=window.KfupmStore;
  function itemMeta(item) {
    const section=item.question.section||'';
    return {
      id:item.id,key:item.key,course:course.id,exam:examKey(item.exam),format:item.format,section,
      chapterSet:item.exam.chapter_set||examKey(item.exam),chapter:store.chapterOf(section),text:item.question.question_text,
    };
  }
  function readMissed() { return store.activeKeys(course.id); }
  function recordMisses(items, answers) {
    items.forEach((item,i)=>{
      if (answers[i]===null) return;
      store.recordAnswer(itemMeta(item),answers[i]===item.question.correct_index);
    });
  }
  const saveIcon='<svg viewBox="0 0 24 24" width="19" height="19" aria-hidden="true" focusable="false"><path d="M6 3h12v18l-6-4-6 4z" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/></svg>';
  function deepLink(item) {
    const address=new URL(`courses/${course.id}/exam/`,course.site_url||root);
    address.search=new URLSearchParams({exam:examKey(item.exam),format:item.format,practice:'1',q:item.id}).toString();
    return address.href;
  }
  function reportContext(item, number, chosen) {
    return {
      courseCode:course.code,examKey:examKey(item.exam),examTitle:item.exam.title,format:item.format,number,id:item.id,
      filePath:`${course.archive_path||`courses/${course.id}`}/${item.file.file}`,index:item.index,
      questionText:item.question.question_text,options:item.question.options||[],correctIndex:item.question.correct_index,
      chosen:Number.isInteger(chosen)?chosen:null,link:deepLink(item),version:course.version||'dev',contact:course.contact||'',
    };
  }
  // Fills every .question-tools slot with Save and Report (and Mastered when reviewing mistakes).
  function mountTools(scope, lookup) {
    for (const slot of scope.querySelectorAll('.question-tools[data-tool]')) {
      const info=lookup(Number(slot.dataset.tool));
      const item=info?.item;
      if (!item?.id) continue;
      const meta=itemMeta(item);
      const save=document.createElement('button');
      save.type='button'; save.className='icon-button resource-save question-save'; save.innerHTML=saveIcon;
      const paint=()=>{
        const on=store.hasBookmark(item.id);
        const name=on?'Remove from saved questions':'Save question';
        save.setAttribute('aria-label',name); save.title=name; save.setAttribute('aria-pressed',String(on));
      };
      save.onclick=()=>{ store.toggleBookmark(meta); paint(); };
      paint();
      const report=document.createElement('button');
      report.type='button'; report.className='button quiet report-open'; report.textContent='Report';
      report.setAttribute('aria-label',info.number?`Report question ${info.number}`:'Report this question');
      report.onclick=()=>window.KfupmReport.open(slot.closest('.exam-question'),reportContext(item,info.number,info.chosen?.()));
      slot.append(save,report);
      if (info.review) {
        const master=document.createElement('button');
        master.type='button'; master.className='button quiet mastered-toggle';
        const paintMastered=()=>{
          const on=Boolean(store.read().mistakes[item.key]?.mastered);
          master.textContent=on?'Mastered · undo':'Mark mastered';
          master.setAttribute('aria-pressed',String(on));
        };
        master.onclick=()=>{ store.setMastered(item.key,!store.read().mistakes[item.key]?.mastered); paintMastered(); };
        paintMastered();
        slot.append(master);
      }
    }
  }
  function questionHead(inner, index) {
    return `<header class="question-head">${inner}<div class="question-tools" data-tool="${index}"></div></header>`;
  }
  function remember(label) {
    const here=location.pathname.slice(root.pathname.length)+location.search;
    store.remember({href:here,title:`${course.code} · ${label}`,course:course.id});
  }
  let linkedDone=false;
  function focusLinked(items) {
    const id=query.get('q');
    if (!id||linkedDone) return;
    const index=items.findIndex(item=>item.id===id);
    if (index<0) return;
    linkedDone=true;
    const target=document.getElementById(`question-${index+1}`);
    if (!target) return;
    target.classList.add('linked-question');
    target.scrollIntoView({block:'start'});
  }
  function uniqueQuestions(items) {
    const byKey=new Map();
    for (const item of items) {
      if (!byKey.has(item.key)) byKey.set(item.key,item);
    }
    return byKey;
  }
  function escape(text) {
    return String(text).replace(/[&<>"']/g, c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  }
  function buttonLink(href, text, primary = false, downloadName = '') {
    const download = downloadName ? ` download="${escape(downloadName)}"` : '';
    return `<a class="button ${primary ? 'primary' : 'quiet'}" href="${escape(href)}"${download}>${escape(text)}</a>`;
  }
  const examKey = exam => `${exam.term}-${exam.assessment}`;
  const examByKey = new Map(course.exams.map(exam=>[examKey(exam), exam]));
  function courseFile(path) { return new URL(path.split('/').map(encodeURIComponent).join('/'), courseRoot).href; }
  const formulaSheet = course.formula_sheet ? escape(courseFile(course.formula_sheet.file)) : '';
  const formulaPreview = course.formula_sheet ? escape(courseFile(course.formula_sheet.preview)) : '';
  function title(label, detail='') {
    return `<section class="page-intro exam-intro"><a class="back-link" href="${courseRoot.href}#exams">${course.code} · Old exams</a><h1>${escape(label)}</h1>${detail?`<p class="meta">${escape(detail)}</p>`:''}</section>`;
  }
  function shuffle(source) {
    const items = source.slice();
    for (let i=items.length-1;i>0;i--) {
      const pick=Math.floor(Math.random()*(i+1));
      [items[i],items[pick]]=[items[pick],items[i]];
    }
    return items;
  }
  const LETTER='\\(?\\b[A-Ea-e]\\)?';
  const letterReference=new RegExp('^[\\s`*_.]*(?:both|either|neither|only)?\\s*(?:choices?|answers?|options?)?\\s*'+LETTER+'(?:\\s*(?:,\\s*(?:and|or)?|and|&|or|/)\\s*'+LETTER+')+[\\s`*_.,]*(?:(?:are|is)\\s+)?(?:both\\s+)?(?:correct|true|false|wrong|incorrect|only|right)?[\\s`*_.]*$','i');
  const givenAnswers=/\b(?:none|all|more than one|neither|both|each)\b[^.]{0,30}\b(?:given|above|other|previous)\b[^.]{0,25}\b(?:answers?|choices?|options?|statements?|values?|methods?)\b|\b(?:given|other)\s+(?:answers?|choices?|options?)\b.{0,20}\b(?:correct|true|false|wrong|incorrect)\b|\b(?:answers?|choices?|options?)\s+given\b/i;
  // Options that point at other options by letter ("(a) and (e)") only make sense in the printed order.
  function fixedOrder(question) {
    return question.no_shuffle===true || question.options.some(option=>option.includes('(paper-crops/') || letterReference.test(option) ||
      /\b(?:all|none)\s+(?:of\s+)?the above\b|\b(?:both|either)\s+[A-Z]\s+(?:and|or)\s+[A-Z]\b|\b[A-D]\s+and\s+[A-D]\s+(?:only|are)\b/i.test(option));
  }
  // "None of the given answers" style options are shuffled with the rest but stay last.
  const pinnedOption=option=>givenAnswers.test(option);
  function dependentOptions(question) {
    return fixedOrder(question) || question.options.some(pinnedOption);
  }
  function optionOrder(question) {
    const order=question.options.map((_,i)=>i);
    if (fixedOrder(question)) return order;
    const pinned=order.filter(i=>pinnedOption(question.options[i]));
    return [...shuffle(order.filter(i=>!pinned.includes(i))),...pinned];
  }
  function secureUrl(value, base) {
    if (!value) return null;
    try {
      const result = new URL(value,base);
      return ['http:','https:','file:'].includes(result.protocol) && (result.protocol!=='file:'||result.href.startsWith(courseRoot.href)) ? result.href : null;
    } catch { return null; }
  }
  function markdown(source, base) {
    const math=[];
    const input=String(source).replace(/```[^\n]*\n[\s\S]*?```|`+[^\n]+?`+|\\\([\s\S]*?\\\)|\\\[[\s\S]*?\\\]|\$\$[\s\S]*?\$\$|\$[^\n$]+\$/g, token=>{
      if (token.startsWith('`')) return token;
      return `ARCHIVEMATH${math.push(token)-1}X`;
    });
    const template=document.createElement('template');
    template.innerHTML=marked.parse(input,{gfm:true});
    const allowed=new Set(['P','BR','STRONG','EM','DEL','CODE','PRE','UL','OL','LI','BLOCKQUOTE','A','IMG','TABLE','THEAD','TBODY','TR','TH','TD','H1','H2','H3','H4','H5','H6','HR']);
    const fragment=document.createElement('div');
    function append(node,parent) {
      if (node.nodeType===Node.TEXT_NODE) {
        parent.append(document.createTextNode(node.textContent.replace(/ARCHIVEMATH(\d+)X/g,(_,i)=>math[i]??'')));
        return;
      }
      if (node.nodeType!==Node.ELEMENT_NODE||!allowed.has(node.tagName)) return;
      const result=document.createElement(node.tagName.toLowerCase());
      if (node.tagName==='A') {
        const href=secureUrl(node.getAttribute('href'),base);
        if (href) result.href=href;
        if (node.querySelector('img')) {
          result.target='_blank';
          result.rel='noopener';
        }
      }
      if (node.tagName==='IMG') {
        const src=secureUrl(node.getAttribute('src'),base);
        if (!src) return;
        result.src=src;
        result.alt=node.getAttribute('alt')||'Exam diagram';
        result.className='exam-image';
      }
      if (node.tagName==='CODE'&&/^language-[\w-]+$/.test(node.className)) result.className=node.className;
      if (node.tagName==='OL'&&/^\d+$/.test(node.getAttribute('start')||'')) result.start=Number(node.getAttribute('start'));
      node.childNodes.forEach(child=>append(child,result));
      parent.append(result);
    }
    template.content.childNodes.forEach(node=>append(node,fragment));
    return fragment.innerHTML;
  }
  let mathQueue=Promise.resolve();
  function typeset(element) {
    mathQueue=mathQueue.catch(()=>{}).then(async()=>{
      if (window.MathJax?.startup?.promise) {
        await MathJax.startup.promise;
        if (element.isConnected) await MathJax.typesetPromise([element]);
      }
    });
    return mathQueue;
  }
  async function questionsFor(key, format) {
    const id=`${key}:${format}`;
    if (!loaded.has(id)) {
      const exam=examByKey.get(key), file=exam?.files[format];
      if (!file) throw new Error('Question set unavailable.');
      const address=new URL(courseFile(file.file));
      address.searchParams.set('v',file.revision);
      const response=await fetch(address.href);
      if (!response.ok) throw new Error('Question file could not be loaded.');
      const questions=await response.json();
      if (!Array.isArray(questions)||questions.length!==file.count) throw new Error('The question file does not match the catalog.');
      const items=questions.map((q,index)=>({
        question:q,index,exam,file,base:new URL('.',address),format,
        id:file.question_ids?.[index]??'',
        key:file.question_keys?.[index]??`${key}:${file.revision}:${index}`,
      }));
      loaded.set(id,items);
      if (format==='mcq') store.enrich(items.map(itemMeta));
    }
    return loaded.get(id);
  }
  function ref(item) {
    return {exam:examKey(item.exam), index:item.index, revision:item.file.revision};
  }
  function findRef(reference,format='mcq') {
    const item=loaded.get(`${reference.exam}:${format}`)?.[reference.index];
    return item?.file.revision===reference.revision ? item : null;
  }
  function createAttempt(items, minutes) {
    const startedAt=Date.now();
    return {
      refs:items.map(ref), orders:items.map(item=>optionOrder(item.question)), answers:items.map(()=>null),
      startedAt, deadline:minutes ? startedAt+minutes*60000 : null, submitted:false,
    };
  }
  function attemptMatches(attempt, items) {
    return attempt?.refs?.length===items.length && attempt.refs.every((reference,i)=>{
      const current=ref(items[i]);
      return reference.exam===current.exam&&reference.index===current.index&&reference.revision===current.revision;
    }) && attempt.answers.length===items.length && attempt.orders.length===items.length;
  }
  function references(exam) {
    const syllabus=course.syllabi.find(row=>row.term===exam.term&&!row.lab);
    const books=course.books.filter(row=>row.terms?.includes(exam.term));
    const links=[];
    if (syllabus) links.push(buttonLink(courseFile(syllabus.file),`Syllabus (${exam.term})`,false,syllabus.download_name));
    for (const book of books) {
      if (book.file) links.push(buttonLink(courseFile(book.file),book.title,false,book.file.split('/').at(-1)));
      else if (book.url||book.source_file) links.push(buttonLink(book.url||courseFile(book.source_file),book.title));
    }
    return links.length?`<div class="card-actions exam-references">${links.join('')}</div>`:'';
  }
  const letter = index => index < 26 ? String.fromCharCode(65+index) : String(index+1);
  function printableQuestion(item,index,order,solutions) {
    const {question,base}=item;
    const rearranged=solutions&&item.format==='mcq'?[question.correct_index,...order.filter(i=>i!==question.correct_index)]:order;
    const keepLetters=solutions&&item.format==='mcq'&&dependentOptions(question);
    const body=item.format==='mcq'?`<ol type="A" ${keepLetters?'class="original-letters"':''}>${rearranged.map((option,position)=>`<li ${solutions&&position===0?'class="print-correct"':''}>${keepLetters?`<span class="option-letter">${letter(option)}.</span>`:''}<div class="markdown" dir="auto">${markdown(question.options[option],base)}</div></li>`).join('')}</ol>`:'';
    const explanation=solutions ? (item.format==='mcq'?(question.explanation||[]).map(text=>markdown(text,base)).join(''):markdown(question.solution,base)) : '';
    return `<section class="print-question"><h2>Question ${index+1}</h2><div class="markdown" dir="auto">${markdown(question.question_text,base)}</div>${body}${explanation?`<div class="markdown solution" dir="auto">${explanation}</div>`:''}</section>`;
  }
  async function print(config,items,orders,solutions) {
    window.MathJax?.typesetClear?.([paper]);
    paper.innerHTML=`<h1>${course.code} · ${escape(config.title)}</h1><p>${solutions?'Model solution':'Question paper'}</p>${items.map((item,i)=>printableQuestion(item,i,orders[i]||[],solutions)).join('')}`;
    paper.classList.add('preparing-print');
    try {
      await typeset(paper);
      await Promise.all([...paper.querySelectorAll('img')].map(image=>image.decode?.().catch(()=>{})));
    } finally {
      paper.classList.remove('preparing-print');
      window.print();
    }
  }
  function formatTime(seconds) {
    const parts=[Math.floor(seconds/3600),Math.floor(seconds/60)%60,seconds%60];
    return (parts[0] ? parts : parts.slice(1)).map(n=>String(n).padStart(2,'0')).join(':');
  }
  function saveAttempt(id, config, attempt) {
    saved[id] = id.startsWith('builder:') ? {config,attempt} : attempt;
    persist();
  }
  function answerStatus(question, answer) {
    return answer===null?'unanswered':answer===question.correct_index?'correct':'incorrect';
  }
  function answerChoices(item, index, order, chosen, graded) {
    const {question,base}=item;
    return order.map((value,k)=>{
      const id=`q${index}-a${k}`;
      const correct=graded&&value===question.correct_index;
      const marker=correct?'<span class="visually-hidden"> Correct answer</span>':'';
      return `<div class="exam-option${correct?' correct':''}" data-answer-id="${id}"><input id="${id}" type="radio" name="q${index}" value="${value}" aria-labelledby="${id}-label ${id}-text" ${chosen===value?'checked':''} ${graded?'disabled':''}><label class="option-letter" id="${id}-label" for="${id}">${letter(k)}.${marker}</label><div class="option-content markdown" dir="auto" id="${id}-text">${markdown(question.options[value],base)}</div></div>`;
    }).join('');
  }
  function clickChoice(event) {
    const row=event.target.closest('.exam-option');
    if (!row||event.target.closest('input,label,a')) return;
    const radio=document.getElementById(row.dataset.answerId);
    if (radio.disabled) return;
    radio.focus({preventScroll:true}); radio.click();
  }
  function scoreReview(items, answers) {
    const exams=new Set(items.map(item=>examKey(item.exam)));
    const counts={correct:0,incorrect:0,unanswered:0};
    const links=[];
    items.forEach(({question},index)=>{
      const status=answerStatus(question,answers[index]);
      counts[status]+=1;
      if (status==='incorrect') links.push(`<a href="#question-${index+1}" aria-label="Review question ${index+1}">${index+1}</a>`);
    });
    const filter=exams.size===1?`&exam=${encodeURIComponent([...exams][0])}`:'';
    const mistakes=links.length?`<div class="card-actions"><a class="button primary review-mistakes" href="?mode=mistakes${filter}">Review mistakes</a></div>`:'';
    const review=links.length?`<nav class="wrong-review" aria-label="Review incorrect questions"><h3>Review incorrect questions</h3><div>${links.join('')}</div></nav>${mistakes}`:'';
    return `<section class="score-summary" id="score" tabindex="-1"><h2>Score · ${counts.correct} / ${items.length}</h2><p>${Math.round(counts.correct/items.length*100)}% · <span class="result-correct">${counts.correct} correct</span> · <span class="result-incorrect">${counts.incorrect} incorrect</span> · ${counts.unanswered} unanswered</p>${review}</section>`;
  }
  // A running attempt shows one question at a time unless the student prefers one page.
  const VIEW_KEY='kfupm-exam-view';
  function showMCQ(config,items,attempt,storeId) {
    clearInterval(timer);
    let showSheet=false;
    let view=attempt.submitted?'all':readCache(VIEW_KEY,'one')==='all'?'all':'one';
    let current=Math.max(0,items.findIndex(item=>item.id&&item.id===query.get('q')));
    attempt.flags||={};
    const sheetLink=formulaSheet ? `<a href="${formulaSheet}" target="_blank" rel="noopener">Open PDF in a new tab</a>` : '';
    function finish() {
      if (attempt.submitted) return;
      attempt.submitted=true;
      recordMisses(items,attempt.answers);
      persist();
    }
    function render() {
      clearInterval(timer);
      window.MathJax?.typesetClear?.([host]);
      if (attempt.deadline&&Date.now()>=attempt.deadline) finish();
      const answered=()=>attempt.answers.filter(value=>value!==null).length;
      const total=items.length;
      const timing=config.review ? 'Review' : config.minutes ? `${config.minutes} min` : 'Untimed';
      const retakeQuery=new URLSearchParams(query); retakeQuery.set('retake','1');
      const retakeAction=config.review?buttonLink(`?${retakeQuery}`,'Retake quiz',true):attempt.submitted?'<button id="retake" class="button quiet">Retake</button>':'<button id="submit-exam" class="button primary">Submit exam</button>';
      const sheetControls=formulaSheet ? `<button type="button" class="button quiet formula-toggle" aria-expanded="${showSheet}" aria-controls="formula-panel">Formula sheet</button><a class="button quiet formula-mobile" href="${formulaSheet}" target="_blank" rel="noopener">Formula sheet</a>` : '';
      host.innerHTML=title(config.title,`${total} MCQs · ${timing}`)+
        (config.exam?references(config.exam):'')+
        `<div class="exam-bar"><div><span class="exam-clock" id="exam-clock" role="timer">${config.review?'Review':attempt.submitted?'Submitted':attempt.deadline?'':'Untimed'}</span><span id="exam-progress" class="meta">${config.review?`${total} to review`:`${answered()} / ${total} answered`}</span></div><div class="exam-bar-actions">${sheetControls}${retakeAction}</div></div>
        ${attempt.submitted&&!config.review?scoreReview(items,attempt.answers):''}
        <div class="exam-view-tools" role="group" aria-label="How to show the questions"><button type="button" class="button small" data-view="one">One at a time</button><button type="button" class="button small" data-view="all">All on one page</button></div>
        <nav class="question-map" id="question-map" aria-label="Questions"${total>40?' data-long="true"':''}>${items.map((_,index)=>`<button type="button" data-go="${index}">${index+1}</button>`).join('')}</nav>
        <div class="exam-workspace"><div class="paper-column"><form class="question-paper" id="question-paper">${items.map((item,index)=>{
          const {question,base}=item;
          const order=attempt.orders[index];
          const chosen=attempt.answers[index];
          const options=answerChoices(item,index,order,chosen,attempt.submitted);
          const status=attempt.submitted?answerStatus(question,chosen):'';
          const explanation=(question.explanation||[]).map(text=>markdown(text,base)).join('');
          const hints=(question.hints||[]).map(text=>markdown(text,base)).join('');
          return `<section class="exam-question${status?` result-${status}`:''}" id="question-${index+1}" tabindex="-1">${questionHead(`<h2>Question ${index+1}${question.section?` <small>· ${/^\d+$/.test(question.section)?'Chapter':'Section'} ${escape(question.section)}</small>`:''}</h2>`,index)}<div class="markdown exam-prompt" dir="auto" id="prompt-${index}">${markdown(question.question_text,base)}</div><fieldset aria-labelledby="prompt-${index}">${options}</fieldset>
            ${config.review?`<p class="answer-feedback">${reviewNote(item)}</p>${explanation?`<div class="markdown explanation" dir="auto">${explanation}</div>`:''}`:attempt.submitted?`<p class="answer-feedback">${status}</p>${explanation?`<div class="markdown explanation" dir="auto">${explanation}</div>`:''}`:attempt.deadline?'':`<details class="solution"><summary>Reveal answer</summary><div class="markdown revealed-answer" dir="auto">${markdown(question.options[question.correct_index],base)}</div>${explanation?`<div class="markdown" dir="auto">${explanation}</div>`:''}</details>${hints?`<details class="solution"><summary>Hints</summary><div class="markdown" dir="auto">${hints}</div></details>`:''}`}</section>`;
        }).join('')}</form><div class="step-buttons"><button type="button" class="button" data-step="-1">Previous</button><button type="button" class="button primary" data-step="1">Next question</button></div></div>${formulaSheet?`<aside class="formula-panel course-section" id="formula-panel" aria-label="Formula sheet" ${showSheet?'':'hidden'}><h2>Formula sheet</h2>${sheetLink}<a href="${formulaSheet}" target="_blank" rel="noopener"><img loading="lazy" src="${formulaPreview}" alt="${course.code} formula sheet"></a></aside>`:''}</div><div class="card-actions exam-print"><button id="print-exam" class="button quiet">Print questions</button>${attempt.submitted||!attempt.deadline?'<button id="print-solution" class="button quiet">Print model solution</button>':''}</div>`;
      const sheetToggle=host.querySelector('.formula-toggle');
      if (sheetToggle) {
        const panel=document.getElementById('formula-panel');
        sheetToggle.onclick=()=>{
          showSheet=!showSheet;
          panel.hidden=!showSheet;
          sheetToggle.setAttribute('aria-expanded', String(showSheet));
        };
      }
      function submit() {
        if (attempt.submitted) return;
        finish(); render();
        document.getElementById('score').focus();
      }
      const form=document.getElementById('question-paper');
      form.onsubmit=event=>event.preventDefault();
      form.onchange=event=>{
        if (attempt.submitted||event.target.type!=='radio') return;
        if (attempt.deadline&&Date.now()>=attempt.deadline) { submit(); return; }
        attempt.answers[Number(event.target.name.slice(1))]=Number(event.target.value);
        persist();
        document.getElementById('exam-progress').textContent=`${answered()} / ${total} answered`;
        paint();
      };
      form.onclick=clickChoice;
      const map=document.getElementById('question-map');
      const questions=[...form.querySelectorAll('.exam-question')];
      const steps=[...host.querySelectorAll('[data-step]')];
      function paint() {
        form.classList.toggle('paged',view==='one');
        questions.forEach((question,index)=>question.classList.toggle('current',index===current));
        [...map.children].forEach((button,index)=>{
          const chosen=attempt.answers[index];
          const status=attempt.submitted&&!config.review?answerStatus(items[index].question,chosen):'';
          const flagged=Boolean(attempt.flags[index]);
          button.classList.toggle('answered',status?status==='correct':chosen!==null&&!config.review);
          button.classList.toggle('wrong',status==='incorrect');
          button.classList.toggle('flagged',flagged);
          if (view==='one'&&index===current) button.setAttribute('aria-current','true'); else button.removeAttribute('aria-current');
          button.setAttribute('aria-label',`Question ${index+1}${status?`, ${status}`:chosen!==null&&!config.review?', answered':''}${flagged?', flagged':''}`);
        });
        steps[0].disabled=current===0; steps[1].disabled=current===total-1;
        for (const button of host.querySelectorAll('[data-view]')) button.setAttribute('aria-pressed',String(button.dataset.view===view));
      }
      function go(index) {
        current=Math.max(0,Math.min(total-1,index));
        paint();
        if (view==='all') questions[current].scrollIntoView({block:'start'});
        else if (questions[current].getBoundingClientRect().top<0) map.scrollIntoView({block:'start'});
      }
      map.onclick=event=>{ const button=event.target.closest('[data-go]'); if (button) go(Number(button.dataset.go)); };
      steps.forEach(button=>{ button.onclick=()=>go(current+Number(button.dataset.step)); });
      for (const button of host.querySelectorAll('[data-view]')) button.onclick=()=>{
        view=button.dataset.view; writeCache(VIEW_KEY,view); paint();
      };
      for (const link of host.querySelectorAll('.wrong-review a')) link.addEventListener('click',()=>{ current=Number(link.hash.slice(10))-1; paint(); });
      // Keys for one-at-a-time: A to E picks a choice, the arrows move. Never while typing or in a dialog.
      document.onkeydown=event=>{
        if (view!=='one'||event.ctrlKey||event.metaKey||event.altKey||!form.isConnected) return;
        const target=event.target;
        if (/^(INPUT|TEXTAREA|SELECT)$/.test(target.tagName)||document.querySelector('.modal, .palette:not([hidden])')) return;
        const choice=event.key.length===1?'abcde'.indexOf(event.key.toLowerCase()):-1;
        if (choice>=0) questions[current].querySelectorAll('input[type=radio]')[choice]?.click();
        else if (event.key==='ArrowRight') go(current+1);
        else if (event.key==='ArrowLeft') go(current-1);
      };
      const submitButton=document.getElementById('submit-exam');
      if (submitButton) submitButton.onclick=submit;
      const retake=document.getElementById('retake');
      if (retake) retake.onclick=()=>{
        const next=createAttempt(items,config.minutes);
        saveAttempt(storeId,config,next); showMCQ(config,items,next,storeId); window.scrollTo(0,0);
      };
      document.getElementById('print-exam').onclick=()=>print(config,items,attempt.orders,false);
      const model=document.getElementById('print-solution');
      if (model) model.onclick=()=>print(config,items,attempt.orders,true);
      if (attempt.deadline&&!attempt.submitted) {
        const clock=document.getElementById('exam-clock');
        const tick=()=>{
          const seconds=Math.ceil((attempt.deadline-Date.now())/1000);
          if (seconds<=0) { submit(); return; }
          clock.textContent=formatTime(seconds);
          clock.classList.toggle('timer-low',seconds<=60);
        };
        timer=setInterval(tick,250); tick();
      }
      mountTools(host,i=>({item:items[i],number:i+1,chosen:()=>attempt.answers[i],review:config.review}));
      if (!attempt.submitted) questions.forEach((question,index)=>{
        const flag=document.createElement('button');
        flag.type='button'; flag.className='button quiet flag-toggle';
        const show=()=>{
          const on=Boolean(attempt.flags[index]);
          flag.textContent=on?'Flagged':'Flag';
          flag.setAttribute('aria-pressed',String(on));
          question.classList.toggle('flagged',on);
        };
        flag.onclick=()=>{ if (attempt.flags[index]) delete attempt.flags[index]; else attempt.flags[index]=true; persist(); show(); paint(); };
        show();
        question.querySelector('.question-tools')?.append(flag);
      });
      paint();
      focusLinked(items);
      typeset(host).catch(console.error);
    }
    render();
  }
  function reviewNote(item) {
    const record=store.read().mistakes[item.key];
    if (!record) return 'Not in your mistakes';
    const parts=[`Missed ${record.wrong} ${record.wrong===1?'time':'times'}`];
    if (record.mastered) parts.push('mastered');
    else if (record.streak) parts.push(`${record.streak} correct in a row`);
    return parts.join(' · ');
  }
  function showWritten(config, items) {
    host.innerHTML=title(config.title,`${items.length} ${items.length===1?'question':'questions'} · ${config.format==='programming'?'Programming':'Written'}`)+(config.exam?references(config.exam):'')+
      `<div class="question-paper">${items.map(({question,base},i)=>`<section class="exam-question" id="question-${i+1}">${questionHead(`<h2>Question ${i+1}</h2>`,i)}<div class="markdown" dir="auto">${markdown(question.question_text,base)}</div><details class="solution"><summary>Show solution</summary><div class="markdown" dir="auto">${markdown(question.solution,base)}</div></details></section>`).join('')}</div><div class="card-actions exam-print"><button id="print-exam" class="button quiet">Print questions</button><button id="print-solution" class="button quiet">Print model solution</button></div>`;
    document.getElementById('print-exam').onclick=()=>print(config,items,[],false);
    document.getElementById('print-solution').onclick=()=>print(config,items,[],true);
    mountTools(host,i=>({item:items[i],number:i+1,chosen:()=>null}));
    focusLinked(items);
    typeset(host).catch(console.error);
  }
  function chapterPools(exams) {
    const pools=new Map();
    for (const exam of exams) {
      const key=exam.chapter_set||examKey(exam);
      const labels=course.chapter_sets[key]?.chapters||{};
      const source=course.chapter_sets[key]?.title||exam.title;
      for (const format of ['mcq','written']) {
        for (const number of exam.files[format]?.chapters||[]) {
          const id=key+':'+number;
          if (!pools.has(id)) pools.set(id,{number,title:`${labels[number]||'Chapter '+number} · ${source}`,mcq:[],written:[]});
          pools.get(id)[format].push(examKey(exam));
        }
      }
    }
    return pools;
  }
  async function setup(mode) {
    const exams=course.exams.filter(exam=>exam.files.mcq);
    const chapter=mode==='chapter';
    const heading=chapter?'Exam by chapter':'Custom exam';
    const pools=chapter?chapterPools(course.exams):new Map();
    const storeId=`builder:${mode}`;
    const prior=saved[storeId];
    if (chapter&&!pools.size) {
      host.innerHTML=title(heading)+'<p class="notice">No archived questions for this course have chapter tags yet.</p>'+(exams.length?buttonLink('?mode=custom','Build a custom exam'):'');
      return;
    }
    const chapterOptions=[...pools].sort(([,left],[,right])=>Number(left.number)-Number(right.number));
    const selector=chapter ? `<label><span>Chapter</span><select id="chapter-select">${chapterOptions.map(([id,pool])=>`<option value="${escape(id)}">${escape(pool.title)}</option>`).join('')}</select></label>` : `<fieldset><legend>Old exams</legend><div class="source-checks">${exams.map(exam=>`<label><input type="checkbox" name="source" value="${examKey(exam)}" checked> ${escape(exam.title)} <small>· ${exam.files.mcq.count} MCQs</small></label>`).join('')}</div></fieldset>`;
    const writtenAction=chapterOptions.some(([,pool])=>pool.written.length)?'<button class="button quiet" type="submit" value="written" formnovalidate>Practice written questions</button>':'';
    host.innerHTML=title(heading)+`<form class="course-section exam-setup" id="exam-builder">${selector}<div class="setup-fields"><label><span>Questions</span><input type="number" id="question-count" min="1" placeholder="All available"></label><label><span>Time limit in minutes (optional)</span><input type="number" id="time-limit" min="1" step="1" placeholder="Untimed"></label></div><div class="card-actions"><button class="button primary" type="submit" value="mcq">Start exam</button>${writtenAction}${prior?`<button id="resume-exam" class="button quiet" type="button">${prior.attempt.submitted?'Review last exam':'Resume exam'}</button>`:''}</div><p class="notice" id="builder-message" role="status" hidden></p></form>`;
    const form=document.getElementById('exam-builder');
    const message=document.getElementById('builder-message');
    function setMessage(text) { message.hidden=!text;message.textContent=text; }
    const chapterSelect=form.querySelector('#chapter-select');
    const start=form.querySelector('button[value=mcq]');
    const writtenButton=form.querySelector('button[value=written]');
    if (chapterSelect) {
      const fields=form.querySelector('.setup-fields');
      function updateActions() {
        const selected=pools.get(chapterSelect.value);
        start.hidden=fields.hidden=!selected.mcq.length;
        if (writtenButton) writtenButton.hidden=!selected.written.length;
        setMessage('');
      }
      chapterSelect.onchange=updateActions;
      updateActions();
    }
    async function resume() {
      try {
        await Promise.all([...new Set(prior.attempt.refs.map(item=>item.exam))].map(key=>questionsFor(key,'mcq')));
        const items=prior.attempt.refs.map(item=>findRef(item));
        if (items.some(item=>!item)||!attemptMatches(prior.attempt,items)) { setMessage('The archived questions have changed. Start a new exam.'); return; }
        showMCQ(prior.config,items,prior.attempt,storeId);
      } catch (error) { setMessage(error.message); }
    }
    const resumeButton=document.getElementById('resume-exam');
    if (resumeButton) resumeButton.onclick=resume;
    form.onsubmit=async event=>{
      event.preventDefault();
      const format=event.submitter?.value==='written'?'written':'mcq';
      const selected=chapterSelect?pools.get(chapterSelect.value):null;
      const keys=selected?.[format]||[...form.querySelectorAll('input[name=source]:checked')].map(input=>input.value);
      const count=Number(document.getElementById('question-count').value);
      const minutes=Number(document.getElementById('time-limit').value);
      const pending=[start,writtenButton,chapterSelect].filter(Boolean);
      pending.forEach(control=>{control.disabled=true;});
      try {
        const all=(await Promise.all(keys.map(key=>questionsFor(key,format)))).flat();
        const filtered=selected?all.filter(item=>item.question.section?.trim().match(/^\d+(?=\.|$)/)?.[0]===selected.number):all;
        if (!filtered.length) throw new Error('Choose a source with available questions.');
        if (format==='written') {
          showWritten({title:selected.title,format},filtered);
          return;
        }
        const pool=[...uniqueQuestions(filtered).values()];
        if (count>pool.length) throw new Error(`This selection has ${pool.length} questions.`);
        const items=shuffle(pool).slice(0,count||pool.length);
        const config={title:selected?selected.title:'Custom exam',minutes};
        const attempt=createAttempt(items,minutes);
        saveAttempt(storeId,config,attempt);
        showMCQ(config,items,attempt,storeId);
      } catch (error) { setMessage(error.message); }
      finally { pending.forEach(control=>{control.disabled=false;}); }
    };

  }
  async function setupInfinite() {
    const heading='Endless Practice';
    const exams=course.exams.filter(exam=>exam.files.mcq);
    const typeOf=exam=>exam.term==='undated'?(exam.assessment.startsWith('final')?'final':'midterm'):exam.assessment.startsWith('quiz')?'quiz':exam.assessment;
    const types=[...new Set(exams.map(typeOf))].sort();
    if (!types.length) {
      host.innerHTML=title(heading)+'<p class="notice">No multiple-choice questions are available for this course.</p>';
      return;
    }
    const typeLabel=type=>type.startsWith('major')?`Major ${type.slice(5)}`:type==='final'?'Final':type==='quiz'?'Quiz':'Midterm';
    const prior=readCache(infiniteKey,{});
    let selected=Array.isArray(prior.types)?types.filter(type=>prior.types.includes(type)):types;
    const seen=new Set(Array.isArray(prior.seen)?prior.seen:[]);
    const missed=readMissed();
    const cleared=new Set(Array.isArray(prior.cleared)?prior.cleared:[...seen].filter(key=>!missed.has(key)));
    let streak=Number.isSafeInteger(prior.streak)?prior.streak:0;
    let bestStreak=Number.isSafeInteger(prior.bestStreak)?prior.bestStreak:0;
    let autoAdvance=prior.autoAdvance===true;
    let advanceTimer;
    let current=prior.current;
    let pool=new Map();
    let request=0;
    let viewing=null;
    let everything=null;
    const stats=[['total','Distinct'],['correct','Correct'],['wrong','Wrong'],['completion','Completion'],['streak','Streak'],['best','Best streak']];
    host.innerHTML=title(heading)+`<section class="course-section infinite-overview">
      <dl class="infinite-stats" aria-label="Practice statistics">${stats.map(([key,label])=>`<div class="infinite-stat-${key}"><dt>${label}</dt><dd id="infinite-stat-${key}">–</dd></div>`).join('')}</dl>
      <div class="infinite-settings">
        <fieldset class="infinite-types" id="infinite-types"><legend>Exam types</legend><div>${types.map(type=>`<label><input type="checkbox" value="${escape(type)}" ${selected.includes(type)?'checked':''}> ${typeLabel(type)}</label>`).join('')}</div></fieldset>
        <div class="infinite-tools"><label><input type="checkbox" id="infinite-auto-advance" ${autoAdvance?'checked':''}> Auto-skip correct answers</label><button type="button" class="button quiet" id="infinite-reset" disabled>Reset round</button></div>
      </div>
    </section><div id="infinite-round"></div>`;
    const filters=document.getElementById('infinite-types');
    const round=document.getElementById('infinite-round');
    const reset=document.getElementById('infinite-reset');
    const autoToggle=document.getElementById('infinite-auto-advance');
    const save=()=>writeCache(infiniteKey,{
      types:selected,seen:[...seen],cleared:[...cleared],streak,bestStreak,autoAdvance,current,
    });

    function updateStats(loading=false) {
      let correct=0;
      let wrong=0;
      for (const key of pool.keys()) {
        if (cleared.has(key)) correct++;
        else if (seen.has(key)) wrong++;
      }
      const total=pool.size;
      const completion=total?Math.floor(100*correct/total):0;
      const values={total,correct,wrong,completion:`${completion}%`,streak,best:bestStreak};
      for (const [key,value] of Object.entries(values)) {
        document.getElementById(`infinite-stat-${key}`).textContent=loading?'–':value;
      }
      reset.disabled=loading;
    }

    const previousButton=()=>{
      const earlier=(viewing===null?store.history(course.id).length:viewing)>0;
      return earlier?'<button type="button" class="button quiet" id="infinite-previous">Previous question</button>':'';
    };
    function renderPrevious() {
      const entry=store.history(course.id)[viewing];
      const item=everything?.get(entry?.key);
      if (!item) { viewing=null; render(); return; }
      const {question,base}=item;
      const status=answerStatus(question,entry.answer);
      const explanation=(question.explanation||[]).map(text=>markdown(text,base)).join('');
      round.innerHTML=`<section class="exam-question previous-question result-${status}" id="infinite-question"><p class="meta previous-banner">Previous question · read-only</p>${questionHead(`<h2 tabindex="-1">Question <small>· ${escape(item.exam.title)}</small></h2>`,0)}<div class="markdown exam-prompt" dir="auto" id="infinite-prompt">${markdown(question.question_text,base)}</div><fieldset aria-labelledby="infinite-prompt">${answerChoices(item,0,entry.order,entry.answer,true)}</fieldset><p class="answer-feedback" id="infinite-feedback">${status}</p>${explanation?`<div class="markdown explanation" dir="auto">${explanation}</div>`:''}<div class="card-actions">${previousButton()}<button type="button" class="button primary" id="infinite-return">Next question</button></div></section>`;
      mountTools(round,()=>({item,chosen:()=>entry.answer}));
      typeset(round).catch(console.error);
    }
    function render() {
      clearTimeout(advanceTimer);
      updateStats();
      window.MathJax?.typesetClear?.([round]);
      if (viewing!==null) { renderPrevious(); return; }
      const item=pool.get(current?.key);
      if (!item) {
        round.innerHTML=pool.size
          ? '<section class="course-section"><h2 tabindex="-1">All questions cleared</h2></section>'
          : '<p class="notice" role="status">Select an exam type to practice.</p>';
        return;
      }
      const {question,base}=item;
      const graded=current.answer!==null;
      const status=graded?answerStatus(question,current.answer):'';
      const explanation=graded?(question.explanation||[]).map(text=>markdown(text,base)).join(''):'';
      round.innerHTML=`<section class="exam-question${status?` result-${status}`:''}" id="infinite-question">${questionHead(`<h2 tabindex="-1">Question <small>· ${escape(item.exam.title)}</small></h2>`,0)}<div class="markdown exam-prompt" dir="auto" id="infinite-prompt">${markdown(question.question_text,base)}</div><fieldset aria-labelledby="infinite-prompt">${answerChoices(item,0,current.order,current.answer,graded)}</fieldset>${graded?`<p class="answer-feedback" id="infinite-feedback" tabindex="-1">${status}</p>${explanation?`<div class="markdown explanation" dir="auto">${explanation}</div>`:''}`:''}<div class="card-actions">${previousButton()}${graded?'<button type="button" class="button primary" id="infinite-next">Next question</button>':''}</div></section>`;
      mountTools(round,()=>({item,chosen:()=>current.answer}));
      typeset(round).catch(console.error);
      if (status==='correct'&&autoAdvance) advanceTimer=setTimeout(advance,750);
    }
    function nextQuestion() {
      const missed=readMissed();
      const candidates=shuffle([...pool.values()]);
      const fresh=candidates.filter(item=>!seen.has(item.key));
      const retries=candidates.filter(item=>seen.has(item.key)&&!cleared.has(item.key));
      const next=fresh.find(item=>missed.has(item.key))||fresh[0]||
        retries.find(item=>item.key!==current?.key)||retries[0];
      if (current&&current.answer!==null) store.pushHistory(course.id,{key:current.key,order:current.order,answer:current.answer,t:Date.now()});
      viewing=null;
      current=next?{key:next.key,source:JSON.stringify(ref(next)),order:optionOrder(next.question),answer:null}:null;
      save();
      render();
    }
    function advance() {
      const moveFocus=round.contains(document.activeElement);
      nextQuestion();
      if (moveFocus) round.querySelector('h2')?.focus();
    }
    async function loadSelection() {
      const id=++request;
      clearTimeout(advanceTimer);
      pool.clear();
      if (!selected.length) {
        render();
        return;
      }
      updateStats(true);
      window.MathJax?.typesetClear?.([round]);
      round.innerHTML='<p class="notice" role="status">Loading questions…</p>';
      try {
        const matching=exams.filter(exam=>selected.includes(typeOf(exam)));
        const banks=await Promise.all(matching.map(exam=>questionsFor(examKey(exam),'mcq')));
        if (id!==request) return;
        pool=uniqueQuestions(banks.flat());
        const item=pool.get(current?.key);
        if (item&&current.source===JSON.stringify(ref(item))) render();
        else nextQuestion();
      } catch (error) {
        if (id===request) {
          updateStats();
          round.innerHTML=`<p class="notice" role="status">${escape(error.message)}</p>`;
        }
      }
    }
    filters.onchange=()=>{
      selected=[...filters.querySelectorAll('input:checked')].map(input=>input.value);
      save();
      loadSelection();
    };
    autoToggle.onchange=()=>{
      autoAdvance=autoToggle.checked;
      save();
      if (pool.size) render();
    };
    reset.onclick=()=>{
      current=null;
      viewing=null;
      seen.clear();
      cleared.clear();
      streak=0;
      bestStreak=0;
      nextQuestion();
    };
    round.onchange=event=>{
      if (event.target.type!=='radio'||current?.answer!==null) return;
      const item=pool.get(current.key);
      current.answer=Number(event.target.value);
      seen.add(current.key);
      if (current.answer===item.question.correct_index) {
        cleared.add(current.key);
        streak++;
        bestStreak=Math.max(bestStreak,streak);
      } else {
        streak=0;
      }
      recordMisses([item],[current.answer]);
      save();
      render();
      document.getElementById('infinite-feedback').focus({preventScroll:true});
    };
    async function showPrevious() {
      if (!everything) {
        const banks=await Promise.all(exams.map(exam=>questionsFor(examKey(exam),'mcq')));
        everything=uniqueQuestions(banks.flat());
      }
      const list=store.history(course.id);
      let target=(viewing===null?list.length:viewing)-1;
      while (target>=0&&!everything.has(list[target].key)) target--;
      if (target<0) return;
      viewing=target;
      render();
      round.querySelector('h2')?.focus();
    }
    round.onclick=event=>{
      if (event.target.closest('#infinite-next')) advance();
      else if (event.target.closest('#infinite-previous')) showPrevious().catch(error=>{round.innerHTML=`<p class="notice" role="status">${escape(error.message)}</p>`;});
      else if (event.target.closest('#infinite-return')) { viewing=null; render(); round.querySelector('h2')?.focus(); }
      else clickChoice(event);
    };
    await loadSelection();
  }
  async function allMcq() {
    const banks=await Promise.all(course.exams.filter(exam=>exam.files.mcq).map(exam=>questionsFor(examKey(exam),'mcq')));
    return banks.flat();
  }
  function emptyNotice(heading, text) {
    host.innerHTML=title(heading)+`<p class="notice">${escape(text)}</p>`+buttonLink(courseRoot.href+'#exams','Back to old exams');
  }
  // Mistakes: review (read-only, answers shown) or, with retake=1, a fresh untimed quiz of the same questions.
  async function mistakesMode() {
    const exam=query.get('exam')||'';
    const chapter=query.get('chapter')||'';
    const split=chapter.lastIndexOf(':');
    const byKey=uniqueQuestions(await allMcq());
    const records=store.mistakes({course:course.id,exam:exam||undefined,chapterSet:split>=0?chapter.slice(0,split):undefined,chapter:split>=0?chapter.slice(split+1):''});
    const retake=query.get('retake')==='1';
    const heading=retake?'Retake mistakes':'Mistakes review';
    if (!records.length) { emptyNotice(heading,'No open mistakes here. Questions you answer wrong in exams or Endless Practice are collected for review.'); return; }
    const items=records.map(record=>byKey.get(record.key)).filter(Boolean);
    if (!items.length) { emptyNotice(heading,'The saved mistakes no longer match the archived questions.'); return; }
    remember(heading);
    if (retake) {
      const config={title:heading,minutes:0};
      const attempt=createAttempt(shuffle(items),0);
      const ordered=attempt.refs.map(reference=>findRef(reference));
      saveAttempt('builder:mistakes',config,attempt);
      showMCQ(config,ordered,attempt,'builder:mistakes');
      return;
    }
    const attempt=createAttempt(items,0);
    attempt.submitted=true;
    showMCQ({title:heading,minutes:0,review:true},items,attempt,null);
  }
  async function savedMode() {
    const wanted=new Set(store.bookmarks().filter(row=>row.course===course.id&&row.format==='mcq').map(row=>row.id));
    const items=(await allMcq()).filter(item=>wanted.has(item.id));
    if (!items.length) { emptyNotice('Saved questions','You have not saved any multiple-choice questions from this course yet.'); return; }
    remember('Saved questions');
    const config={title:'Saved questions',minutes:0};
    const attempt=createAttempt(shuffle(items),0);
    const ordered=attempt.refs.map(reference=>findRef(reference));
    saveAttempt('builder:saved',config,attempt);
    showMCQ(config,ordered,attempt,'builder:saved');
  }
  async function init() {
    const mode=query.get('mode');
    if (mode==='infinite') { remember('Endless Practice'); await setupInfinite(); return; }
    if (mode==='mistakes') { await mistakesMode(); return; }
    if (mode==='saved') { await savedMode(); return; }
    if (mode==='chapter'||mode==='custom') { remember(mode==='chapter'?'Exam by chapter':'Custom exam'); await setup(mode); return; }
    const key=query.get('exam');
    const format=query.get('format')||'mcq';
    const exam=examByKey.get(key);
    if (!exam||!['mcq','written','programming'].includes(format)||!exam.files[format]) {
      host.innerHTML=title('Exam practice')+'<p class="notice">Choose an archived exam from the course page.</p>';
      return;
    }
    const items=await questionsFor(key,format);
    const canonical=document.querySelector('link[rel=canonical]');
    if (canonical&&course.site_url) canonical.href=new URL(`courses/${course.id}/exams/${key}/`,course.site_url).href;
    const practice=query.get('practice')==='1';
    remember(exam.title+(practice?' · practice':''));
    const config={title:exam.title,format,exam,minutes:practice?null:exam.duration_minutes};
    if (format!=='mcq') { showWritten(config,items); return; }
    const id=`old:${key}:${practice?'practice':'exam'}`;
    const previous=saved[id];
    const previousMinutes=previous?.deadline?Math.round((previous.deadline-previous.startedAt)/60000):0;
    const attempt=attemptMatches(previous,items)&&previousMinutes===(config.minutes||0)?previous:createAttempt(items,config.minutes);
    saved[id]=attempt; persist(); showMCQ(config,items,attempt,id);
  }
  init().catch(error=>{host.innerHTML=title('Exam practice')+`<p class="notice">${escape(error.message)}</p>`});
})();
