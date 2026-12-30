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
  const bookmarkIcon = '<svg viewBox="0 0 24 24" width="19" height="19" aria-hidden="true" focusable="false"><path d="M6 3h12v18l-6-4-6 4z" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/></svg>';
  function bookmarkButton(title, pressed, activate) {
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'icon-button resource-save';
    button.innerHTML = bookmarkIcon;
    function label() {
      const name = `${pressed() ? 'Remove from Saved' : 'Save'} · ${title}`;
      button.setAttribute('aria-label',name);
      button.setAttribute('aria-pressed',String(pressed()));
      button.title = name;
    }
    button.onclick = () => { activate(); label(); };
    label();
    return button;
  }
  // Offline support: only over HTTPS (or localhost) and never in a way that blocks the page.
  if ('serviceWorker' in navigator && (location.protocol === 'https:' || location.hostname === 'localhost')) {
    addEventListener('load', () => navigator.serviceWorker.register(url('sw.js')).catch(() => {}));
  }
  const root = document.documentElement;
  function setTheme(theme) {
    root.dataset.theme = theme;
    const button = document.getElementById('theme-toggle');
    button.setAttribute('aria-label', `Switch to ${theme === 'dark' ? 'light' : 'dark'} mode`);
    button.setAttribute('aria-pressed', String(theme === 'dark'));
    document.querySelector('meta[name=theme-color]')?.setAttribute('content', theme === 'dark' ? '#111215' : '#f4f5f7');
  }
  setTheme(root.dataset.theme || 'light');
  document.getElementById('theme-toggle').onclick = () => {
    const theme = root.dataset.theme === 'dark' ? 'light' : 'dark';
    setTheme(theme);
    try { localStorage.setItem('kfupm-theme',theme); } catch {}
  };

  // Text size steps through normal, large and small, and is remembered.
  const SIZES = ['normal', 'large', 'small'];
  document.getElementById('size-toggle').onclick = () => {
    const next = SIZES[(SIZES.indexOf(root.dataset.size || 'normal') + 1) % SIZES.length];
    if (next === 'normal') delete root.dataset.size; else root.dataset.size = next;
    document.getElementById('size-toggle').title = `Text size: ${next}`;
    try { localStorage.setItem('kfupm-size', next); } catch {}
  };

  // The menu holds Saved, the account and the less used pages. The header button and the phone's
  // "More" tab open the same list.
  const menu = document.getElementById('site-menu');
  const openers = [...document.querySelectorAll('[data-menu]')];
  function showMenu(open) {
    menu.hidden = !open;
    for (const button of openers) button.setAttribute('aria-expanded', String(open));
  }
  for (const button of openers) button.addEventListener('click', event => { event.stopPropagation(); showMenu(menu.hidden); });
  menu.addEventListener('click', event => { if (event.target.closest('a,button')) showMenu(false); });
  document.addEventListener('click', event => { if (!menu.hidden && !menu.contains(event.target)) showMenu(false); });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && !menu.hidden) { showMenu(false); openers.find(button => button.offsetParent)?.focus(); }
  });

  // Developer mode: ten quick clicks on "Reset filters" toggle the kfupm_dev cookie.
  // This only reveals developer views in the browser; it is not access control.
  try { if (/(?:^|; )kfupm_dev=1(?:;|$)/.test(document.cookie)) document.documentElement.dataset.dev = '1'; } catch {}
  const DEV_CLICKS = 10, DEV_GAP_MS = 3000;
  let devClicks = 0, devLast = 0;
  function devToggle() {
    const on = document.documentElement.dataset.dev !== '1';
    const secure = location.protocol === 'https:' ? '; Secure' : '';
    try {
      document.cookie = `kfupm_dev=${on ? '1' : ''}; path=/; max-age=${on ? 31536000 : 0}; SameSite=Lax${secure}`;
    } catch {}
    if (on) document.documentElement.dataset.dev = '1'; else delete document.documentElement.dataset.dev;
    const note = document.createElement('div');
    note.className = 'dev-toast';
    note.setAttribute('role', 'status');
    note.textContent = on ? 'Developer mode enabled' : 'Developer mode disabled';
    document.body.append(note);
    setTimeout(() => note.remove(), 2500);
  }
  function devTrigger() {
    const now = Date.now();
    devClicks = now - devLast <= DEV_GAP_MS ? devClicks + 1 : 1;
    devLast = now;
    if (devClicks >= DEV_CLICKS) { devClicks = 0; devToggle(); }
  }

  function catalog() {
    const form = document.getElementById('catalog-filters');
    const search = document.getElementById('search');
    const panel = document.getElementById('filter-panel');
    const toggle = document.getElementById('filter-toggle');
    const chips = document.getElementById('active-filters');
    const resources = document.getElementById('resource-results');
    const cards = [...document.querySelectorAll('.course-card')];
    const radios = name => [...form.querySelectorAll(`input[name=${name}]`)];
    const flags = radios('has');
    const params = new URLSearchParams(location.search);
    function choose(name, candidate) {
      const match = radios(name).find(input => input.value === candidate);
      if (match) match.checked = true;
    }
    const chosen = name => radios(name).find(input => input.checked)?.value || 'all';
    const labelOf = input => input.closest('label').title || input.nextElementSibling.textContent;
    function normalize(s) { return s.toLowerCase().replace(/([a-z])\s+(\d)/g,'$1$2').trim(); }
    search.value = params.get('q') ?? prefs.query ?? '';
    choose('major', params.get('major') ?? prefs.major);
    choose('department', params.get('department') ?? prefs.department);
    const wanted = Array.isArray(prefs.has) ? prefs.has : [];
    for (const flag of flags) flag.checked = wanted.includes(flag.value);
    function filter() {
      const query = search.value, major = chosen('major'), department = chosen('department');
      const has = flags.filter(flag => flag.checked).map(flag => flag.value);
      Object.assign(prefs, {query, major, department, has});
      delete prefs.availability;
      save();
      const words = normalize(query).split(/\s+/).filter(Boolean);
      const matches = text => words.every(word=>normalize(text).includes(word));
      const matched = [];
      let shown = 0;
      for (const card of cards) {
        const id = card.dataset.course;
        const course = data[id];
        const allowed = (major==='all'||course.majors.includes(major)) && (department==='all'||course.department===department) && has.every(group => course.groups.includes(group));
        const related = words.length ? course.resources.filter(item=>matches(`${course.code} ${item.title}`)) : [];
        const show = allowed && (matches(`${course.code} ${course.title} ${course.description}`) || related.length > 0);
        card.hidden = !show;
        if (show) {
          shown++;
          matched.push(...related.map(item=>({...item,course:course.code,id})));
        }
      }
      const count = `${shown} ${shown===1?'course':'courses'}`;
      document.getElementById('result-count').textContent = count;
      document.getElementById('filter-done').textContent = `Show ${count}`;
      document.getElementById('empty-state').hidden = shown > 0;
      if (matched.length) {
        resources.innerHTML = `<h2>Matching files</h2><ul>${matched.slice(0,8).map(item=>`<li><a href="${escape(url(`courses/${item.id}/#${item.anchor}`))}">${escape(item.title)}</a> · ${item.course}</li>`).join('')}</ul>`;
      }
      resources.hidden = !matched.length;
      // Each active filter is a chip that removes itself.
      const active = [...form.querySelectorAll('.filter-chip input:checked')].filter(input => input.value !== 'all');
      toggle.textContent = active.length ? `Filters (${active.length})` : 'Filters';
      chips.replaceChildren(...active.map(input => {
        const button = document.createElement('button');
        button.type = 'button';
        button.className = 'button chip';
        button.textContent = `${labelOf(input)} ×`;
        button.setAttribute('aria-label', `Remove filter ${labelOf(input)}`);
        button.onclick = () => {
          if (input.type === 'checkbox') input.checked = false; else choose(input.name, 'all');
          filter();
        };
        return button;
      }));
    }
    function openPanel(open) {
      panel.hidden = !open;
      toggle.setAttribute('aria-expanded', String(open));
    }
    function clear() {
      search.value = '';
      choose('major', 'all'); choose('department', 'all');
      for (const flag of flags) flag.checked = false;
      filter();
    }
    form.onsubmit = event=>event.preventDefault();
    search.addEventListener('input', filter);
    form.addEventListener('change', filter);
    toggle.onclick = () => openPanel(panel.hidden);
    document.getElementById('filter-done').onclick = () => openPanel(false);
    document.getElementById('reset-filters').onclick = () => { clear(); devTrigger(); };
    document.getElementById('clear-search').onclick = clear;
    form.hidden = false;
    filter();
    pinned();
    resume();
  }

  // Pinned courses sit above the list, in the order they were pinned.
  function pinned() {
    const host = document.getElementById('pins');
    const rows = window.KfupmStore.pins().filter(id => data[id]);
    host.hidden = !rows.length;
    host.innerHTML = rows.length ? '<span class="meta">Pinned</span>' + rows.map(id =>
      `<a class="button small course-code dpt" data-dept="${escape(data[id].department)}" href="${escape(url(`courses/${id}/`))}">${escape(data[id].code)}</a>`).join('') : '';
  }

  // "Continue where you left off". Closing it leaves nothing behind until something new is opened.
  function resume() {
    const store = window.KfupmStore;
    const recent = store.recent();
    const host = document.getElementById('resume-slot');
    if (!recent || recent.dismissed || typeof recent.title !== 'string' || !/^courses\/[a-z]+\d{3}\/[\w\-./?=&%#:]*$/.test(recent.href)) return;
    const course = data[recent.href.split('/')[1]];
    const strip = document.createElement('aside');
    strip.className = 'continue-strip dpt';
    if (course) strip.dataset.dept = course.department;
    strip.setAttribute('aria-label', 'Continue where you left off');
    strip.innerHTML = `<div><span class="meta">Continue where you left off</span><strong>${escape(recent.title)}</strong></div><a class="button primary small" href="${escape(url(recent.href))}">Resume</a><button type="button" class="button dismiss" aria-label="Close">×</button>`;
    strip.querySelector('button').onclick = () => { store.dismissRecent(); strip.remove(); };
    host.append(strip);
  }

  if (page === 'instructors') {
    const form = document.getElementById('instructor-filter');
    if (form) {
      const field = document.getElementById('instructor-search');
      const now = document.getElementById('instructor-current');
      const department = document.getElementById('instructor-department');
      const rows = [...document.querySelectorAll('.instructor-list li')];
      // Before the current term is archived with names, do not start with an empty list.
      if (!rows.some(row => row.dataset.current === '1')) now.checked = false;
      function filter() {
        const words = field.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
        let shown = 0;
        for (const row of rows) {
          row.hidden = !(words.every(word => row.dataset.search.includes(word)) && (!now.checked || row.dataset.current === '1') &&
            (!department.value || row.dataset.dept.split(' ').includes(department.value)));
          if (!row.hidden) shown++;
        }
        document.getElementById('instructor-count').textContent = `${shown} ${shown === 1 ? 'instructor' : 'instructors'}`;
      }
      form.onsubmit = event => event.preventDefault();
      field.oninput = filter;
      now.onchange = filter;
      department.onchange = filter;
      form.hidden = false;
      filter();
    }
  }

  function saved() {
    const host = document.getElementById('saved-resources');
    const bookmarks = prefs.bookmarks ||= {};
    const questionHost = document.getElementById('saved-questions');
    const store = window.KfupmStore;
    const tabs = [...document.querySelectorAll('.tabs [role=tab]')];
    function showTab(name, focus = false) {
      for (const tab of tabs) {
        const on = tab.id === `tab-${name}`;
        tab.setAttribute('aria-selected', String(on));
        tab.tabIndex = on ? 0 : -1;
        document.getElementById(tab.getAttribute('aria-controls')).hidden = !on;
        if (on && focus) tab.focus();
      }
      history.replaceState(null, '', name === 'questions' ? '#questions' : location.pathname + location.search);
    }
    tabs.forEach((tab, i) => {
      tab.onclick = () => showTab(tab.id.slice(4));
      tab.onkeydown = event => {
        const move = {ArrowRight: 1, ArrowLeft: -1}[event.key];
        if (move) { event.preventDefault(); showTab(tabs[(i + move + tabs.length) % tabs.length].id.slice(4), true); }
      };
    });
    function renderQuestions() {
      const rows = store.bookmarks().filter(row => data.courses?.[row.course]);
      document.getElementById('saved-question-count').textContent = rows.length ? `(${rows.length})` : '';
      questionHost.replaceChildren();
      if (!rows.length) {
        questionHost.innerHTML = '<p class="notice">Use the bookmark icon on any exam question to save it here.</p>';
        return;
      }
      const grouped = new Map();
      for (const row of rows) grouped.set(row.course, [...(grouped.get(row.course) || []), row]);
      for (const [id, list] of grouped) {
        const course = data.courses[id];
        const practice = list.filter(row => row.format === 'mcq').length;
        const section = document.createElement('section');
        section.className = 'course-section';
        section.setAttribute('aria-label', `${course.code} saved questions`);
        section.innerHTML = `<div class="section-title"><h2><a href="${escape(url(`courses/${id}/`))}">${escape(course.code)}</a> <small>${list.length} saved</small></h2>${practice ? `<a class="button primary" href="${escape(url(`courses/${id}/exam/?mode=saved`))}">Practice these (${practice})</a>` : ''}</div>`;
        for (const row of list) {
          const exam = course.exams.find(item => item.key === row.exam);
          const link = url(`courses/${id}/exam/?${new URLSearchParams({exam: row.exam, format: row.format, practice: '1', q: row.id})}`);
          const article = document.createElement('article');
          article.className = 'file-row';
          article.innerHTML = `<div><span class="mini-code">${escape(exam?.title || row.exam)} · ${row.format.toUpperCase()}</span><p class="mistake-text"><a href="${escape(link)}">${escape(row.text || 'Open question')}</a></p></div>`;
          article.append(bookmarkButton(`${course.code} question`, () => true, () => { store.toggleBookmark(row); renderQuestions(); }));
          section.append(article);
        }
        questionHost.append(section);
      }
    }
    function render() {
      host.replaceChildren();
      const entries = Object.entries(bookmarks).filter(([path,title])=>/^courses\/[a-z]+\d{3}\/#[-\w]+$/.test(path)&&typeof title==='string');
      if (!entries.length) {
        host.innerHTML = `<p class="notice">Use the bookmark icon on any course resource to save it here.</p><a class="button quiet" href="${escape(url('./'))}">Browse courses</a>`;
        return;
      }
      const section = document.createElement('section');
      section.className = 'course-section';
      section.setAttribute('aria-label','Saved course resources');
      for (const [path,title] of entries.reverse()) {
        const code = path.split('/')[1].toUpperCase();
        const row = document.createElement('article');
        row.className = 'file-row';
        row.innerHTML = `<div><span class="mini-code">${code}</span><h3><a href="${escape(url(path))}">${escape(title)}</a></h3></div>`;
        row.append(bookmarkButton(`${code} ${title}`,()=>Boolean(bookmarks[path]),()=>{delete bookmarks[path];save();render();}));
        section.append(row);
      }
      host.append(section);
    }
    render();
    renderQuestions();
    showTab(location.hash === '#questions' ? 'questions' : 'resources');
  }

  // Term filters and bookmark buttons, then pins, progress, the exam table and the tabs.
  function course() {
    const store = window.KfupmStore;
    const term = document.getElementById('cutoff-term');
    if (term) {
      const scales = [...document.querySelectorAll('[data-cutoff-term]')];
      const update = () => scales.forEach(scale=>scale.hidden=scale.dataset.cutoffTerm!==term.value);
      term.onchange = update;
      update();
    }
    const reveal = [];
    for (const section of document.querySelectorAll('.resource-section')) {
      const picker = section.querySelector('.term-filter select');
      if (!picker) continue;
      section.querySelector('.section-filters').hidden=false;
      const rows = [...section.querySelectorAll('.filter-row')];
      const id = `${location.pathname}#${section.id}`;
      const filters = prefs.termFilters ||= {};
      if ([...picker.options].some(option=>option.value===filters[id])) picker.value=filters[id];
      function update() {
        for (const row of rows) row.hidden = picker.value!=='all' && Boolean(row.dataset.terms) && !row.dataset.terms.split(' ').includes(picker.value);
        for (const group of section.querySelectorAll('.resource-group')) group.hidden=!group.querySelector('.filter-row:not([hidden])');
        section.querySelector('.term-empty').hidden=rows.some(row=>!row.hidden);
      }
      picker.onchange = () => { filters[id]=picker.value; save(); update(); };
      update();
      // A link straight to a file must show it even when another term is selected.
      reveal.push(target => {
        if (target.hidden && section.contains(target)) { picker.value='all'; update(); }
      });
    }
    for (const row of document.querySelectorAll('.file-row[id]')) {
      const tools = row.querySelector('.file-actions');
      const title = row.dataset.bookmarkTitle || row.querySelector('h3').textContent;
      const path = location.pathname.slice(base.pathname.length).replace(/index\.html$/,'')+'#'+row.id;
      const bookmarks = prefs.bookmarks ||= {};
      tools.append(bookmarkButton(title,()=>Boolean(bookmarks[path]),()=>{
        if (bookmarks[path]) delete bookmarks[path]; else bookmarks[path]=title;
        save();
      }));
    }

    const pin = document.getElementById('pin-course');
    if (pin) {
      const paint = () => {
        const on = store.pins().includes(pin.dataset.course);
        pin.setAttribute('aria-pressed', String(on));
        pin.textContent = on ? 'Pinned' : 'Pin';
        pin.title = on ? 'Remove from the home page' : 'Keep at the top of the home page';
      };
      pin.hidden = false;
      pin.onclick = () => { store.togglePin(pin.dataset.course); paint(); };
      paint();
    }

    for (const box of document.querySelectorAll('.my-progress')) {
      const total = Number(box.dataset.total);
      const {answered, retry} = store.progress(box.dataset.course);
      const done = Math.min(answered, total);
      box.querySelector('.progress-text').textContent = `${done} of ${total} answered${retry ? `, ${retry} to retry` : ''}`;
      box.querySelector('.bar i').style.width = `${total ? 100 * done / total : 0}%`;
      box.hidden = false;
    }

    examTable();
    tabs(reveal);
  }

  // Courses with many old exams get a term-by-type table. Choosing a cell moves that exam's row, with its
  // buttons, under the term; the row keeps its id and its bookmark button.
  let openExam = () => {};
  function examTable() {
    const box = document.querySelector('.exam-table-box');
    if (!box) return;
    const list = document.querySelector('.tabled-source');
    const cells = [...box.querySelectorAll('button[data-exam]')];
    const home = [...list.children];
    let current = null;
    function close() {
      if (!current) return;
      const next = home.slice(home.indexOf(current.article) + 1).find(item => item.parentElement === list);
      list.insertBefore(current.article, next || null);
      current.drawer.remove();
      current.button.setAttribute('aria-expanded', 'false');
      current = null;
    }
    openExam = id => {
      if (current?.article.id === id) return true;
      const button = cells.find(cell => cell.dataset.exam === id);
      if (!button) return false;
      close();
      const article = document.getElementById(id);
      const drawer = document.createElement('tr');
      const cell = document.createElement('td');
      cell.className = 'drawer';
      cell.colSpan = button.closest('tr').children.length;
      cell.append(article);
      drawer.append(cell);
      button.closest('tr').after(drawer);
      button.setAttribute('aria-expanded', 'true');
      current = {article, drawer, button};
      return true;
    };
    for (const button of cells) button.onclick = () => {
      if (button.getAttribute('aria-expanded') === 'true') close(); else openExam(button.dataset.exam);
    };
    box.hidden = false;
    list.classList.add('tabled');
    list.querySelectorAll('.exam-row').forEach(row => row.classList.add('in-table'));
  }

  // One tab per kind of material. The tab is in the address (#exams) and remembered for each course.
  function tabs(reveal) {
    const navigation = document.getElementById('course-resource-nav');
    if (!navigation) return;
    const panels = [...document.querySelectorAll('[data-course-panel]')];
    const links = [...navigation.querySelectorAll('a')];
    const course = navigation.dataset.course;
    const ALIASES = {coursework: ['homeworks', 'projects'], materials: ['slides', 'books']};
    const panelById = id => panels.find(panel => panel.id === id);
    document.body.classList.add('tabs-ready');
    function selectPanel(scroll = false) {
      const hash = decodeURIComponent(location.hash.slice(1));
      const target = hash ? document.getElementById(hash) : null;
      const alias = (ALIASES[hash] || []).map(panelById).find(Boolean);
      const selected = target?.closest('[data-course-panel]') || alias || panels[0];
      for (const panel of panels) panel.hidden = panel!==selected;
      for (const link of links) {
        if (link.hash==='#'+selected.id) {
          link.setAttribute('aria-current','location');
          link.scrollIntoView?.({block: 'nearest', inline: 'nearest'});
        } else link.removeAttribute('aria-current');
      }
      (prefs.tabs ||= {})[course] = selected.id;
      save();
      if (!target || !selected.contains(target) || target === selected) return;
      for (const show of reveal) show(target);
      openExam(target.id);
      if (scroll) target.scrollIntoView({block:'start'});
    }
    for (const link of links) link.addEventListener('click',event=>{
      if (event.metaKey||event.ctrlKey||event.shiftKey||event.altKey) return;
      event.preventDefault();
      if (location.hash!==link.hash) history.pushState(null,'',link.hash);
      selectPanel();
    });
    window.addEventListener('hashchange',()=>selectPanel(true));
    window.addEventListener('popstate',()=>selectPanel());
    // Without an address of its own, reopen the tab that was open last time.
    const last = prefs.tabs?.[course];
    if (!location.hash && last && last !== panels[0].id && panelById(last)) history.replaceState(history.state, '', '#'+last);
    selectPanel(Boolean(location.hash));
  }

  function compare() {
    const plans = data.plans;
    const block = document.getElementById('comparison');
    const params = new URLSearchParams(location.search);
    const find = id => plans.find(plan=>plan.id===id);
    const selectOptions = selected => plans.map(plan=>`<option value="${escape(plan.id)}" ${plan.id===selected?'selected':''}>${escape(`${plan.title} (${plan.major_id.toUpperCase()}) · ${plan.option} · ${plan.revision_label}`)}</option>`).join('');
    const leftId = (find(params.get('left'))||find(prefs.leftPlan)||plans[0]).id;
    const rightId = (find(params.get('right'))||find(prefs.rightPlan)||plans[1]||plans[0]).id;
    block.innerHTML = `<div class="comparison-selects"><label><span>First major</span><select id="plan-left">${selectOptions(leftId)}</select></label><label><span>Second major</span><select id="plan-right">${selectOptions(rightId)}</select></label></div><div class="compare-views" role="group" aria-label="Comparison view"><button class="button" type="button" data-view="courses">Required courses</button><button class="button" type="button" data-view="electives">Electives</button></div><div id="comparison-result" aria-live="polite"></div>`;
    const left = document.getElementById('plan-left');
    const right = document.getElementById('plan-right');
    const output = document.getElementById('comparison-result');
    const total = (courses, field='credits') => courses.reduce((sum,course)=>sum+course[field],0);
    const unit = hours => `${Number(hours.toFixed(6))} credit hours`;
    const viewButtons = [...block.querySelectorAll('[data-view]')];
    let view = params.get('view')==='electives'?'electives':'courses';
    const special = ['Summer Training','Internship','Senior Project','Senior Project I','Senior Project II'];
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
      return `<section class="comparison-column special-courses"><h2>Special Courses</h2><div class="table-scroll"><table class="stats-table"><thead><tr><th scope="col">Requirement</th><th scope="col">${escape(planLabel(first,second))}</th><th scope="col">${escape(planLabel(second,first))}</th></tr></thead><tbody>${rows}</tbody></table></div></section>`;
    }
    function planLabel(plan,other) { return plan.title===other.title ? `${plan.title} · ${plan.option}` : plan.title; }
    function compareElectiveSlots(first,second) {
      const groupLabels = {gs:'General Studies elective',ias:'Islamic/Arabic elective',ics_swe:'ICS/SWE major elective'};
      function slotsByCode(plan) {
        const entries = new Map();
        for (const slot of plan.elective_slots) {
          const key = `${slot.group}:${slot.code}`;
          if (!entries.has(key)) {
            const label = groupLabels[slot.group] || slot.label.replace(/\s+[IVX]+$/i,'');
            entries.set(key,{code:slot.code,label,count:0,credits:0});
          }
          const match = entries.get(key);
          match.count++;
          match.credits += slot.credits;
        }
        return entries;
      }
      const left = slotsByCode(first), right = slotsByCode(second);
      const keys = [...new Set([...left.keys(),...right.keys()])].sort((a,b)=>{
        const record = key=>left.get(key)||right.get(key);
        return record(a).code.localeCompare(record(b).code)||record(a).label.localeCompare(record(b).label);
      });
      function cell(record) {
        return record ? `${record.count} ${record.count===1?'slot':'slots'} · ${record.credits} cr.` : '<span aria-label="No slot listed">—</span>';
      }
      function rows(label,entries) {
        if (!entries.length) return '';
        const content = entries.map(key=>{
          const slot=left.get(key)||right.get(key);
          return `<tr><th scope="row"><span class="mini-code">${escape(slot.code)}</span><small>${escape(slot.label)}</small></th><td>${cell(left.get(key))}</td><td>${cell(right.get(key))}</td></tr>`;
        }).join('');
        return `<tbody><tr class="slot-heading"><th scope="rowgroup" colspan="3">${label}</th></tr>${content}</tbody>`;
      }
      if (!keys.length) return '';
      const common = keys.filter(key=>left.has(key)&&right.has(key));
      const distinct = keys.filter(key=>!left.has(key)||!right.has(key));
      return `<section class="comparison-column elective-slots"><h2>Elective slots</h2><div class="table-scroll"><table class="stats-table"><thead><tr><th scope="col">Plan code</th><th scope="col">${escape(planLabel(first,second))}</th><th scope="col">${escape(planLabel(second,first))}</th></tr></thead>${rows('Common elective slots',common)}${rows('Distinct elective slots',distinct)}</table></div></section>`;
    }
    function compareElectives(first,second) {
      function namedOptions(plan) {
        return new Map(plan.elective_pools.flatMap(pool=>pool.courses.map(course=>[course.id,course])));
      }
      function electiveList(title,courses) {
        const sorted=courses.slice().sort((a,b)=>a.code.localeCompare(b.code));
        const links=sorted.map(course=>`<li><a href="${escape(url(`courses/${course.id}/`))}"><span class="mini-code">${course.code}</span><span>${escape(course.title)}</span></a></li>`).join('');
        return `<section class="comparison-column elective-list"><h3>${escape(title)} <span class="meta">(${courses.length})</span></h3>${links?`<ul class="compare-list">${links}</ul>`:'<p class="meta">No matching course codes in the published lists.</p>'}</section>`;
      }
      function requirements(plan,otherPlan) {
        const slots=plan.elective_slots.map(slot=>`<li><span class="mini-code">${escape(slot.code)}</span> ${escape(slot.label)} <small>· ${slot.credits} cr.</small></li>`).join('');
        const links=[...plan.elective_pools.map(pool=>({url:pool.source_url,label:pool.label})),...plan.elective_policy_sources];
        if (!links.length) links.push({url:plan.source_url,label:'Published elective requirements'});
        const sources=links.map(link=>`<li><a href="${escape(link.url)}">${escape(link.label)}</a></li>`).join('');
        return `<div><h3>${escape(planLabel(plan,otherPlan))} (${unit(total(plan.elective_slots))})</h3><ul>${slots}</ul>${sources?`<ul>${sources}</ul>`:''}</div>`;
      }
      const a=namedOptions(first), b=namedOptions(second);
      const listed=[...a.values()], other=[...b.values()];
      return `<section class="electives"><h2>Electives</h2>
        <p class="meta">Published options are matched by course code.</p>
        ${compareElectiveSlots(first,second)}
        ${electiveList('Common Electives',listed.filter(course=>b.has(course.id)))}
        <div class="unique-grid distinct-electives">${electiveList('Distinct Electives · '+planLabel(first,second),listed.filter(course=>!b.has(course.id)))}
        ${electiveList('Distinct Electives · '+planLabel(second,first),other.filter(course=>!a.has(course.id)))}</div>
        <section class="comparison-column elective-source-list"><h3>Elective requirements and sources</h3><div class="unique-grid elective-requirements">${requirements(first,second)}${requirements(second,first)}</div></section></section>`;
    }
    function render() {
      prefs.leftPlan=left.value; prefs.rightPlan=right.value; save();
      const selection = new URLSearchParams({left:left.value,right:right.value,view});
      history.replaceState(null,'',`?${selection}`);
      for (const button of viewButtons) button.setAttribute('aria-pressed',String(button.dataset.view===view));
      if (left.value===right.value) { output.innerHTML='<p class="notice">Select two different plans to compare.</p>'; return; }
      const a=find(left.value), b=find(right.value);
      if (view==='electives') { output.innerHTML=compareElectives(a,b); return; }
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
        ${specialCourses(a,b)}${compareElectiveSlots(a,b)}
        <div class="unique-grid common-grid"><div class="comparison-column common-core">${group(`Common Core Courses <span class="meta">(${creditRange(core)})</span>`,core)}</div><div class="comparison-column other-common">${group(`Other Common Courses <span class="meta">(${creditRange(other)})</span>`,other)}</div></div>
        <div class="unique-grid">${unique('Only '+planLabel(a,b),uniqueLeft)}${unique('Only '+planLabel(b,a),uniqueRight)}</div>
        <div class="source-links"><a href="${escape(a.source_url)}">${escape(a.title)} official plan</a><a href="${escape(b.source_url)}">${escape(b.title)} official plan</a></div>`;
    }
    for (const button of viewButtons) button.onclick=()=>{view=button.dataset.view;render();};
    left.onchange=render; right.onchange=render; render();
  }
  ({catalog,course,compare,saved}[page]||(()=>{}))();
})();
