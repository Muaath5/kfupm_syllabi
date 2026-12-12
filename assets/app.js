(() => {
  'use strict';
  const page = document.body.dataset.page;
  const data = JSON.parse(document.getElementById('catalog-data').textContent);
  const base = new URL(document.body.dataset.root, document.baseURI);
  const key = 'kfupm-archive-preferences';
  let prefs = {};
  try { prefs = JSON.parse(localStorage.getItem(key)) || {}; } catch {}
  function save() { try { localStorage.setItem(key, JSON.stringify(prefs)); } catch {} }
  function escape(value) {
    return String(value).replace(/[&<>"']/g, char => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char]));
  }
  function url(path) { return new URL(path,base).href; }
  function setTheme(theme) {
    document.documentElement.dataset.theme = theme;
    const button = document.getElementById('theme-toggle');
    button.setAttribute('aria-label', `Switch to ${theme === 'dark' ? 'light' : 'dark'} mode`);
    button.setAttribute('aria-pressed', String(theme === 'dark'));
  }
  setTheme(document.documentElement.dataset.theme || 'light');
  document.getElementById('theme-toggle').onclick = () => {
    const theme = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
    setTheme(theme);
    try { localStorage.setItem('kfupm-theme',theme); } catch {}
  };

  function catalog() {
    const form = document.getElementById('catalog-filters');
    const reset = document.getElementById('reset-filters');
    const resources = document.getElementById('resource-results');
    const fields = ['search','major-filter','department-filter','availability-filter'].map(id=>document.getElementById(id));
    const cards = [...document.querySelectorAll('.course-card')];
    const params = new URLSearchParams(location.search);
    function choose(select, candidate) {
      if ([...select.options].some(option=>option.value===candidate)) select.value=candidate;
    }
    function normalize(s) { return s.toLowerCase().replace(/([a-z])\s+(\d)/g,'$1$2').trim(); }
    fields[0].value = params.get('q') ?? prefs.query ?? '';
    choose(fields[1],params.get('major') ?? prefs.major);
    choose(fields[2],prefs.department);
    choose(fields[3],prefs.availability);
    function filter() {
      const [query,major,department,availability] = fields.map(field=>field.value);
      Object.assign(prefs,{query,major,department,availability});
      save();
      const words = normalize(query).split(/\s+/).filter(Boolean);
      const matches = text => words.every(word=>normalize(text).includes(word));
      const matched = [];
      let shown = 0;
      for (const card of cards) {
        const id = card.dataset.course;
        const course = data[id];
        const allowed = (major==='all'||course.majors.includes(major)) && (department==='all'||course.department===department) && (availability==='all'||course.groups.includes(availability));
        const related = words.length ? course.resources.filter(item=>matches(`${course.code} ${item.title}`)) : [];
        const show = allowed && (matches(`${course.code} ${course.title} ${course.description}`) || related.length > 0);
        card.hidden = !show;
        if (show) {
          shown++;
          matched.push(...related.map(item=>({...item,course:course.code,id})));
        }
      }
      document.getElementById('result-count').textContent = `${shown} ${shown===1?'course':'courses'}`;
      document.getElementById('empty-state').hidden = shown > 0;
      const saved = Object.entries(prefs.bookmarks || {}).filter(([path])=>path.startsWith('courses/'));
      if (matched.length) {
        resources.innerHTML = `<h2>Matching resources</h2><ul>${matched.slice(0,20).map(item=>`<li><a href="${escape(url(`courses/${item.id}/#${item.anchor}`))}">${escape(item.title)}</a> · ${item.course}</li>`).join('')}</ul>`;
      } else if (!words.length && saved.length) {
        resources.innerHTML = `<details><summary>Saved resources (${saved.length})</summary><ul>${saved.map(([path,title])=>`<li><a href="${escape(url(path))}">${escape(title)}</a></li>`).join('')}</ul></details>`;
      }
      resources.hidden = !matched.length && (words.length > 0 || !saved.length);
    }
    form.onsubmit = event=>event.preventDefault();
    for (const field of fields) field.addEventListener(field.tagName==='INPUT'?'input':'change',filter);
    reset.onclick = () => { fields[0].value=''; for (const field of fields.slice(1)) field.value='all'; filter(); };
    form.hidden = false;
    reset.hidden = false;
    filter();
  }

  function course() {
    const term = document.getElementById('cutoff-term');
    if (term) {
      const scales = [...document.querySelectorAll('[data-cutoff-term]')];
      const update = () => scales.forEach(scale=>scale.hidden=scale.dataset.cutoffTerm!==term.value);
      term.onchange = update;
      update();
    }
    for (const section of document.querySelectorAll('.resource-section')) {
      const label = section.querySelector('.term-filter');
      if (!label) continue;
      label.hidden=false;
      const picker = label.querySelector('select');
      const filters = prefs.termFilters ||= {};
      const id = `${location.pathname}#${section.id}`;
      if ([...picker.options].some(option=>option.value===filters[id])) picker.value=filters[id];
      function update() {
        const rows = [...section.querySelectorAll('.filter-row')];
        for (const row of rows) {
          const terms = row.dataset.terms;
          row.hidden = picker.value!=='all' && terms && !terms.split(' ').includes(picker.value);
        }
        for (const group of section.querySelectorAll('.resource-group')) group.hidden=!group.querySelector('.filter-row:not([hidden])');
        section.querySelector('.term-empty').hidden=rows.some(row=>!row.hidden);
      }
      picker.onchange = () => { filters[id]=picker.value; save(); update(); };
      function revealLinkedRow() {
        const row = document.getElementById(location.hash.slice(1));
        if (row?.hidden && section.contains(row)) { picker.value='all'; update(); row.scrollIntoView({block:'start'}); }
      }
      update(); revealLinkedRow(); window.addEventListener('hashchange',revealLinkedRow);
    }
    for (const row of document.querySelectorAll('.filter-row[id]')) {
      const tools = row.querySelector('.file-actions');
      const title = row.querySelector('h3').textContent;
      const path = location.pathname.slice(base.pathname.length).replace(/index\.html$/,'')+'#'+row.id;
      const bookmarks = prefs.bookmarks ||= {};
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'text-button resource-save';
      function label() {
        button.textContent = bookmarks[path] ? 'Saved' : 'Save';
        button.setAttribute('aria-pressed',String(Boolean(bookmarks[path])));
        button.setAttribute('aria-label',`${bookmarks[path]?'Unsave':'Save'} ${title}`);
      }
      button.onclick = () => { if (bookmarks[path]) delete bookmarks[path]; else bookmarks[path]=title; save(); label(); };
      label(); tools.append(button);
    }
  }

  function compare() {
    const plans = data.plans;
    const block = document.getElementById('comparison');
    const params = new URLSearchParams(location.search);
    const find = id => plans.find(plan=>plan.id===id);
    const selectOptions = selected => plans.map(plan=>`<option value="${escape(plan.id)}" ${plan.id===selected?'selected':''}>${escape(`${plan.title} (${plan.major_id.toUpperCase()}) · ${plan.option} · ${plan.revision_label}`)}</option>`).join('');
    const leftId = (find(params.get('left'))||find(prefs.leftPlan)||plans[0]).id;
    const rightId = (find(params.get('right'))||find(prefs.rightPlan)||plans[1]||plans[0]).id;
    block.innerHTML = `<div class="comparison-selects"><label><span>First major</span><select id="plan-left">${selectOptions(leftId)}</select></label><label><span>Second major</span><select id="plan-right">${selectOptions(rightId)}</select></label></div><div id="comparison-result" aria-live="polite"></div>`;
    const left = document.getElementById('plan-left');
    const right = document.getElementById('plan-right');
    const output = document.getElementById('comparison-result');
    const total = (courses, field='credits') => courses.reduce((sum,course)=>sum+course[field],0);
    const unit = hours => `${Number(hours.toFixed(6))} credit hours`;
    const special = ['Summer Training','Senior Project','Senior Project I','Senior Project II'];
    const ordinary = course => !course.special;
    function creditRange(courses) {
      const first = total(courses), second = total(courses,'rightCredits');
      return first===second ? unit(first) : `${first} / ${second} credit hours`;
    }
    function group(title,courses) {
      return `<section class="compare-group"><h3>${title}</h3>${courses.length?`<ul class="compare-list">${courses.map(course=>`<li><a href="${escape(url('courses/'+course.id+'/'))}"><span class="mini-code">${course.code}</span><span>${escape(course.title)}</span></a><small>${course.rightCredits!=null&&course.credits!==course.rightCredits?`${course.credits} / ${course.rightCredits}`:course.credits} cr.</small></li>`).join('')}</ul>`:'<p class="meta">None</p>'}</section>`;
    }
    function unique(title,courses) {
      const core=courses.filter(c=>c.core), other=courses.filter(c=>!c.core);
      return `<div class="comparison-column"><h2>${escape(title)} <span class="meta">(${unit(total(courses))})</span></h2>${group('Core Courses',core)}${group('Other Courses',other)}</div>`;
    }
    function specialCourses(first,second) {
      function cell(plan,label) {
        const matching = plan.courses.filter(course=>course.special===label);
        return matching.map(course=>`<div><a class="mini-code" href="${escape(url(`courses/${course.id}/`))}">${course.code}</a> <small>${course.credits} cr.</small></div>`).join('') || '<span aria-label="No course listed">—</span>';
      }
      const labels = new Set([...first.courses,...second.courses].map(course=>course.special));
      const rows = special.filter(label=>labels.has(label)).map(label=>`<tr><th scope="row">${label}</th><td>${cell(first,label)}</td><td>${cell(second,label)}</td></tr>`).join('');
      if (!rows) return '';
      return `<section class="comparison-column special-courses"><h2>Special Courses</h2><div class="table-scroll"><table class="stats-table"><thead><tr><th scope="col">Requirement</th><th scope="col">${escape(first.title)}</th><th scope="col">${escape(second.title)}</th></tr></thead><tbody>${rows}</tbody></table></div></section>`;
    }
    function compareElectives(first,second) {
      function namedOptions(plan) {
        return new Map(plan.elective_pools.flatMap(pool=>pool.courses.map(course=>[course.id,course])));
      }
      function electiveList(title,courses) {
        const sorted=courses.slice().sort((a,b)=>a.code.localeCompare(b.code));
        const links=sorted.map(course=>`<li><a href="${escape(url(`courses/${course.id}/`))}"><span class="mini-code">${course.code}</span><span>${escape(course.title)}</span></a></li>`).join('');
        return `<details class="elective-list"><summary>${escape(title)} (${courses.length})</summary>${links?`<ul class="compare-list">${links}</ul>`:'<p class="meta">No named options in the available lists.</p>'}</details>`;
      }
      function requirements(plan) {
        const slots=plan.elective_slots.map(slot=>`<li>${escape(slot.label)} <small>· ${slot.credits} cr.</small></li>`).join('');
        const links=[...plan.elective_pools.map(pool=>({url:pool.source_url,label:pool.label})),...plan.elective_policy_sources];
        const sources=links.map(link=>`<li><a href="${escape(link.url)}">${escape(link.label)}</a></li>`).join('');
        return `<div><h3>${escape(plan.title)} (${unit(total(plan.elective_slots))})</h3><ul>${slots}</ul>${sources?`<ul>${sources}</ul>`:''}</div>`;
      }
      const a=namedOptions(first), b=namedOptions(second);
      const listed=[...a.values()], other=[...b.values()];
      return `<section class="comparison-column electives"><h2>Electives</h2>
        <p class="meta">These lists compare published course codes. Some plans specify open slots or rules without naming every eligible course.</p>
        ${electiveList('Common Electives',listed.filter(course=>b.has(course.id)))}
        ${electiveList('Electives listed only for '+first.title,listed.filter(course=>!b.has(course.id)))}
        ${electiveList('Electives listed only for '+second.title,other.filter(course=>!a.has(course.id)))}
        <details class="elective-list"><summary>Elective requirements and sources</summary><div class="unique-grid elective-requirements">${requirements(first)}${requirements(second)}</div></details></section>`;
    }
    function render() {
      prefs.leftPlan=left.value; prefs.rightPlan=right.value; save();
      history.replaceState(null,'',`?${new URLSearchParams({left:left.value,right:right.value})}`);
      if (left.value===right.value) { output.innerHTML='<p class="notice">Select two different plans to compare.</p>'; return; }
      const a=find(left.value), b=find(right.value);
      const aCourses=a.courses.filter(ordinary), bCourses=b.courses.filter(ordinary);
      const leftCodes=new Set(aCourses.map(course=>course.id));
      const rightCourses=new Map(bCourses.map(course=>[course.id,course]));
      const common=aCourses.filter(course=>rightCourses.has(course.id)).map(course=>({...course,rightCredits:rightCourses.get(course.id).credits}));
      const uniqueLeft=aCourses.filter(course=>!rightCourses.has(course.id));
      const uniqueRight=bCourses.filter(course=>!leftCodes.has(course.id));
      const leftHours=total(common), rightHours=total(common,'rightCredits');
      const core=common.filter(course=>course.core);
      const other=common.filter(course=>!course.core);
      const sharedHours=leftHours===rightHours ? `${unit(leftHours)} in common` : `${unit(leftHours)} in ${a.title} · ${unit(rightHours)} in ${b.title} for shared courses`;
      output.innerHTML=`<div class="compare-summary"><p><strong>${escape(sharedHours)}</strong></p></div>
        <div class="unique-grid common-grid"><div class="comparison-column common-core">${group(`Common Core Courses <span class="meta">(${creditRange(core)})</span>`,core)}</div><div class="comparison-column other-common">${group(`Other Common Courses <span class="meta">(${creditRange(other)})</span>`,other)}</div></div>
        ${specialCourses(a,b)}<div class="unique-grid">${unique('Only '+a.title,uniqueLeft)}${unique('Only '+b.title,uniqueRight)}</div>
        ${compareElectives(a,b)}
        <div class="source-links"><a href="${escape(a.source_url)}">${escape(a.title)} official plan</a><a href="${escape(b.source_url)}">${escape(b.title)} official plan</a></div>`;
    }
    left.onchange=render; right.onchange=render; render();
  }
  ({catalog,course,compare}[page]||(()=>{}))();
})();
