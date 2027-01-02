(() => {
  'use strict';
  // Personal study pages: Mistakes, My courses and Profile. All data comes from the storage module.
  const page = document.body.dataset.page;
  const data = JSON.parse(document.getElementById('catalog-data').textContent);
  const store = window.KfupmStore;
  const base = new URL(document.body.dataset.root, document.baseURI);
  const url = path => new URL(path, base).href;
  const escape = value => String(value).replace(/[&<>"']/g, char => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[char]));
  const plural = (count, word) => `${count} ${word}${count === 1 ? '' : 's'}`;
  const examUrl = (course, query) => url(`courses/${course}/exam/?${new URLSearchParams(query)}`);

  // ------------------------------------------------------------ Mistakes
  function mistakesPage() {
    const host = document.getElementById('mistakes-view');
    const courses = data.courses;
    const params = new URLSearchParams(location.search);
    const state = {
      course: params.get('course') || '', exam: params.get('exam') || '', chapter: params.get('chapter') || '',
      mastered: false, view: params.get('view') === 'chapters' ? 'chapters' : 'questions',
    };
    const chapterLabel = (course, set, number) => courses[course]?.chapter_sets?.[set]?.chapters?.[number] || `Chapter ${number}`;
    const supportsChapters = id => Boolean(id && courses[id] && Object.keys(courses[id].chapter_sets).length);

    function render() {
      const everything = store.mistakes({mastered: 'all'}).filter(record => courses[record.course]);
      const open = everything.filter(record => !record.mastered);
      const mastered = everything.length - open.length;
      const withData = [...new Set(everything.map(record => record.course))].sort();
      if (state.course && !courses[state.course]) state.course = '';
      if (!everything.length) {
        host.innerHTML = '<section class="course-section"><h2>Nothing here yet</h2><p>Wrong answers from old exams and Endless Practice are collected on this page so you can review and retake them.</p><a class="button quiet" href="' + escape(url('./')) + '">Browse courses</a></section>';
        return;
      }
      const course = state.course ? courses[state.course] : null;
      if (!supportsChapters(state.course)) state.view = 'questions';
      const examChoices = course ? course.exams.filter(exam => exam.mcq) : [];
      if (state.exam && !examChoices.some(exam => exam.key === state.exam)) state.exam = '';
      const counts = id => open.filter(record => record.course === id).length;
      host.innerHTML = `<section class="course-section mistakes-controls">
        <div class="setup-fields">
          <label><span>Course</span><select id="mistakes-course"><option value="">All courses (${open.length})</option>${withData.map(id => `<option value="${id}" ${id === state.course ? 'selected' : ''}>${escape(courses[id].code)} · ${escape(courses[id].title)} (${counts(id)})</option>`).join('')}</select></label>
          <label><span>Exam</span><select id="mistakes-exam" ${course ? '' : 'disabled'}><option value="">All exams</option>${examChoices.map(exam => `<option value="${escape(exam.key)}" ${exam.key === state.exam ? 'selected' : ''}>${escape(exam.title)}</option>`).join('')}</select></label>
        </div>
        <div class="mistakes-bar"><p class="meta" role="status">${plural(open.length, 'open mistake')} · ${mastered} mastered</p><label><input type="checkbox" id="mistakes-mastered" ${state.mastered ? 'checked' : ''}> Show mastered</label>
        ${supportsChapters(state.course) ? `<div class="compare-views" role="group" aria-label="View">${['questions', 'chapters'].map(view => `<button type="button" class="button" data-view="${view}" aria-pressed="${state.view === view}">${view === 'questions' ? 'Questions' : 'By chapter'}</button>`).join('')}</div>` : ''}</div>
      </section><div id="mistakes-list"></div>`;
      const list = document.getElementById('mistakes-list');
      if (state.view === 'chapters') chapters(list); else questions(list);
      document.getElementById('mistakes-course').onchange = event => { state.course = event.target.value; state.exam = ''; state.chapter = ''; render(); };
      document.getElementById('mistakes-exam').onchange = event => { state.exam = event.target.value; render(); };
      document.getElementById('mistakes-mastered').onchange = event => { state.mastered = event.target.checked; render(); };
      for (const button of host.querySelectorAll('[data-view]')) button.onclick = () => { state.view = button.dataset.view; if (state.view === 'chapters') state.chapter = ''; render(); };
    }

    function filters() {
      const separator = state.chapter.lastIndexOf(':');
      return {
        course: state.course || undefined, exam: state.exam || undefined,
        chapterSet: separator >= 0 ? state.chapter.slice(0, separator) : undefined,
        chapter: separator >= 0 ? state.chapter.slice(separator + 1) : '',
        mastered: state.mastered ? 'all' : false,
      };
    }
    function reviewQuery(id, extra = {}) {
      const query = {mode: 'mistakes', ...extra};
      if (state.exam) query.exam = state.exam;
      if (state.chapter) query.chapter = state.chapter;
      return query;
    }
    function questions(list) {
      const records = store.mistakes(filters()).filter(record => courses[record.course]);
      if (!records.length) { list.innerHTML = '<p class="notice">No mistakes match these filters.</p>'; return; }
      const grouped = new Map();
      for (const record of records) grouped.set(record.course, [...(grouped.get(record.course) || []), record]);
      list.replaceChildren();
      if (state.chapter) {
        const notice = document.createElement('p');
        notice.className = 'notice';
        notice.innerHTML = 'Showing one chapter. <button type="button" class="text-button" id="clear-chapter">Show all chapters</button>';
        list.append(notice);
        notice.querySelector('button').onclick = () => { state.chapter = ''; render(); };
      }
      for (const [id, rows] of grouped) {
        const course = courses[id];
        const activeCount = rows.filter(record => !record.mastered).length;
        const section = document.createElement('section');
        section.className = 'course-section';
        section.setAttribute('aria-label', `${course.code} mistakes`);
        const filterNote = state.chapter ? ` · ${escape(chapterLabel(id, state.chapter.slice(0, state.chapter.lastIndexOf(':')), state.chapter.slice(state.chapter.lastIndexOf(':') + 1)))}` : '';
        section.innerHTML = `<div class="section-title"><h2><a href="${escape(url(`courses/${id}/`))}">${escape(course.code)}</a> <small>${plural(activeCount, 'open mistake')}${filterNote}</small></h2>${activeCount ? `<div class="card-actions"><a class="button quiet" href="${escape(examUrl(id, reviewQuery(id)))}">Review mistakes</a><a class="button primary" href="${escape(examUrl(id, reviewQuery(id, {retake: '1'})))}">Retake quiz</a></div>` : ''}</div>`;
        for (const record of rows) section.append(row(record, course));
        list.append(section);
      }
    }
    function row(record, course) {
      const article = document.createElement('article');
      article.className = `file-row mistake-row${record.mastered ? ' is-mastered' : ''}`;
      const exam = course.exams.find(item => item.key === record.exam);
      const link = record.id && record.exam
        ? examUrl(record.course, {exam: record.exam, format: record.format || 'mcq', practice: '1', q: record.id})
        : examUrl(record.course, {mode: 'mistakes'});
      const facts = [`Missed ${record.wrong}×`];
      if (record.mastered) facts.push('mastered'); else if (record.streak) facts.push(`${record.streak} correct in a row`);
      if (record.chapter && supportsChapters(record.course)) facts.push(chapterLabel(record.course, record.chapterSet, record.chapter));
      article.innerHTML = `<div><span class="mini-code">${escape(exam?.title || (record.exam ? record.exam : 'Saved earlier'))}</span><p class="mistake-text"><a href="${escape(link)}">${escape(record.text || 'Open to load this question')}</a></p><p class="meta">${escape(facts.join(' · '))}</p></div>`;
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'button quiet';
      button.setAttribute('aria-pressed', String(Boolean(record.mastered)));
      button.textContent = record.mastered ? 'Mastered · undo' : 'Mark mastered';
      button.onclick = () => { store.setMastered(record.key, !record.mastered); render(); };
      article.append(button);
      return article;
    }

    function chapters(list) {
      const id = state.course;
      const course = courses[id];
      const stats = store.chapterStats(id);
      const rows = new Map();
      const slot = (set, number) => {
        const key = `${set}:${number}`;
        if (!rows.has(key)) rows.set(key, {set, number, answered: 0, correct: 0, open: 0});
        return rows.get(key);
      };
      for (const exam of course.exams) {
        const set = exam.chapter_set || exam.key;
        for (const number of Object.keys(course.chapter_sets[set]?.chapters || {})) slot(set, number);
      }
      for (const [key, value] of Object.entries(stats)) {
        const separator = key.lastIndexOf(':');
        const row = slot(key.slice(0, separator), key.slice(separator + 1));
        row.answered += value.answered; row.correct += value.correct;
      }
      for (const record of store.mistakes({course: id}).filter(item => item.chapter)) slot(record.chapterSet, record.chapter).open++;
      const ordered = [...rows.values()].sort((a, b) => Number(a.number) - Number(b.number) || a.set.localeCompare(b.set));
      if (!ordered.length) { list.innerHTML = '<p class="notice">This course has no chapter tags yet.</p>'; return; }
      const section = document.createElement('section');
      section.className = 'course-section chapter-accuracy';
      section.setAttribute('aria-label', `${course.code} accuracy by chapter`);
      section.innerHTML = `<h2>${escape(course.code)} · Accuracy by chapter</h2><p class="meta">Based on every question you answered in exams and Endless Practice.</p>`;
      for (const item of ordered) {
        const percent = item.answered ? Math.round(100 * item.correct / item.answered) : 0;
        const article = document.createElement('article');
        article.className = 'chapter-row';
        const detail = item.answered ? `${percent}% correct · ${item.correct} of ${item.answered}` : 'Not practiced yet';
        article.innerHTML = `<div class="chapter-head"><h3>${escape(chapterLabel(id, item.set, item.number))}</h3><span class="meta">${escape(detail)}${item.open ? ` · ${plural(item.open, 'open mistake')}` : ''}</span></div><div class="bar" role="img" aria-label="${escape(detail)}"><span style="width:${percent}%"></span></div>`;
        if (item.open) {
          const actions = document.createElement('div');
          actions.className = 'card-actions';
          const show = document.createElement('button');
          show.type = 'button'; show.className = 'button quiet'; show.textContent = 'Show mistakes';
          show.onclick = () => { state.chapter = `${item.set}:${item.number}`; state.view = 'questions'; render(); };
          actions.append(show);
          actions.insertAdjacentHTML('beforeend', `<a class="button primary" href="${escape(examUrl(id, {mode: 'mistakes', retake: '1', chapter: `${item.set}:${item.number}`}))}">Practice this chapter's mistakes</a>`);
          article.append(actions);
        }
        section.append(article);
      }
      list.replaceChildren(section);
    }
    render();
  }

  // ------------------------------------------------------------ Dates and calendar
  const DAY = 86400000;
  const parseDay = value => { const [y, m, d] = value.split('-').map(Number); return new Date(y, m - 1, d); };
  function daysUntil(value, from = new Date()) {
    const start = new Date(from.getFullYear(), from.getMonth(), from.getDate());
    return Math.round((parseDay(value) - start) / DAY);
  }
  const compact = value => value.replaceAll('-', '');
  const nextDay = value => { const d = parseDay(value); d.setDate(d.getDate() + 1); return store.today(d); };
  const icsText = value => String(value).replace(/\\/g, '\\\\').replace(/;/g, '\\;').replace(/,/g, '\\,').replace(/\r?\n/g, '\\n');
  function fold(line) {
    const parts = [];
    while (line.length > 74) { parts.push(line.slice(0, 74)); line = ' ' + line.slice(74); }
    parts.push(line);
    return parts;
  }
  // events: {uid, summary, description, date, time?, minutes?, repeatUntil?}
  function buildIcs(events, now = new Date()) {
    const stamp = now.toISOString().replace(/[-:]/g, '').replace(/\.\d+/, '');
    const lines = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//KFUPM Course Archive//Study planner//EN', 'CALSCALE:GREGORIAN'];
    for (const event of events) {
      lines.push('BEGIN:VEVENT', `UID:${event.uid}@syllabi`, `DTSTAMP:${stamp}`, `SUMMARY:${icsText(event.summary)}`);
      if (event.description) lines.push(`DESCRIPTION:${icsText(event.description)}`);
      if (event.time) {
        const start = new Date(`${event.date}T${event.time}:00`);
        const end = new Date(start.getTime() + (event.minutes || 60) * 60000);
        const local = date => `${compact(store.today(date))}T${String(date.getHours()).padStart(2, '0')}${String(date.getMinutes()).padStart(2, '0')}00`;
        lines.push(`DTSTART:${local(start)}`, `DTEND:${local(end)}`);
        if (event.repeatUntil) lines.push(`RRULE:FREQ=DAILY;UNTIL=${compact(event.repeatUntil)}T235959`);
      } else {
        lines.push(`DTSTART;VALUE=DATE:${compact(event.date)}`, `DTEND;VALUE=DATE:${compact(nextDay(event.date))}`);
      }
      lines.push('END:VEVENT');
    }
    lines.push('END:VCALENDAR');
    return lines.flatMap(fold).join('\r\n') + '\r\n';
  }
  function download(name, text, type) {
    const anchor = document.createElement('a');
    anchor.href = URL.createObjectURL(new Blob([text], {type}));
    anchor.download = name;
    document.body.append(anchor);
    anchor.click();
    anchor.remove();
    setTimeout(() => URL.revokeObjectURL(anchor.href), 1000);
  }

  // ------------------------------------------------------------ Profile
  const nextRegular = term => term % 10 === 1 ? term + 1 : (Math.floor(term / 10) + 1) * 10 + 1;
  // Regular semesters (terms ending 1 and 2) from the entry term up to and including the current one.
  function suggestSemester(entry, current) {
    if (!/^\d{2}[123]$/.test(String(entry)) || !current) return null;
    let term = Number(entry);
    if (term % 10 === 3) term = nextRegular(term);
    let count = 1;
    while (term < current && count < 20) { term = nextRegular(term); count++; }
    return Math.min(count, 8);
  }
  const semesterLabel = number => `Year ${Math.ceil(number / 2)} · Semester ${number % 2 ? 1 : 2}`;

  function dataPanel(onChange) {
    const section = document.createElement('details');
    section.className = 'pf-more data-panel';
    section.innerHTML = `<summary>Your data</summary><p class="meta">Bookmarks, mistakes, progress and this profile live only in this browser. Download a backup to move them to another device.</p>
      <div class="card-actions"><button type="button" class="button quiet" id="data-export">Download my data</button></div>
      <div class="data-import"><label><span>Restore from a backup</span><input type="file" id="data-file" accept="application/json,.json"></label>
      <fieldset><legend class="visually-hidden">How to restore</legend><label><input type="radio" name="import-mode" value="merge" checked> Merge with what is here</label><label><input type="radio" name="import-mode" value="replace"> Replace what is here</label></fieldset></div>
      <p class="notice" id="data-message" role="status" hidden></p>`;
    const say = text => { section.open = true; const message = document.getElementById('data-message'); message.textContent = text; message.hidden = false; };
    section.querySelector('#data-export').onclick = () => {
      download(`kfupm-archive-data-${store.today()}.json`, JSON.stringify(store.exportData(), null, 2), 'application/json');
      say('Backup downloaded.');
    };
    section.querySelector('#data-file').onchange = async event => {
      const file = event.target.files[0];
      if (!file) return;
      try {
        if (file.size > 6 * 1024 * 1024) throw new Error('The file is too large to be a backup.');
        const mode = section.querySelector('[name=import-mode]:checked').value;
        const result = store.importData(await file.text(), mode);
        onChange?.();
        say(`Restored ${result.bookmarks} saved questions and ${result.mistakes} mistakes (${mode}).`);
      } catch (error) { say(error.message); }
      event.target.value = '';
    };
    return section;
  }

  function profilePage() {
    const host = document.getElementById('profile-view');
    const majors = data.majors;
    const plans = data.plans;
    let profile = {...store.profile()};
    const open = {behind: false, passed: false};
    const save = patch => { profile = {...profile, ...patch}; store.setProfile(patch); };
    const plan = () => plans[profile.plan] || plans[majors.find(major => major.id === profile.major)?.plans[0]];

    function render() {
      profile = {...store.profile()};
      if (!store.loggedIn()) {
        host.innerHTML = '<p>Log in to see course suggestions from your degree plan.</p><div class="card-actions"><button type="button" class="button primary" id="pf-login">Login</button></div>';
        document.getElementById('pf-login').onclick = () => window.KfupmUI.openLogin();
        host.append(dataPanel(render));
        return;
      }
      const major = majors.find(item => item.id === profile.major);
      host.innerHTML = `<form class="pf-card" id="profile-form" novalidate>
        <div class="pf-grid">
          <label><span>Name</span><input id="pf-name" maxlength="40" autocomplete="given-name" value="${escape(profile.name || '')}"></label>
          <label><span>Batch</span><input id="pf-entry" inputmode="numeric" maxlength="3" placeholder="251" value="${escape(profile.entryTerm || '')}"></label>
          <label><span>Major</span><select id="pf-major"><option value="">Choose</option>${majors.map(item => `<option value="${item.id}" ${item.id === profile.major ? 'selected' : ''}>${escape(item.title)}</option>`).join('')}</select></label>
          <label><span>Sections</span><select id="pf-gender"><option value="">Choose</option><option value="male" ${profile.gender === 'male' ? 'selected' : ''}>Male</option><option value="female" ${profile.gender === 'female' ? 'selected' : ''}>Female</option></select></label>
          <label id="pf-plan-row" ${major && major.plans.length > 1 ? '' : 'hidden'}><span>Plan</span><select id="pf-plan">${(major?.plans || []).map(id => `<option value="${id}" ${id === plan()?.id ? 'selected' : ''}>${escape(plans[id].option)}</option>`).join('')}</select></label>
          <label><span>Semester</span><select id="pf-semester"><option value="">Choose</option>${[1, 2, 3, 4, 5, 6, 7, 8].map(n => `<option value="${n}" ${Number(profile.semester) === n ? 'selected' : ''}>${n} · ${semesterLabel(n)}</option>`).join('')}</select></label>
        </div>
        <p class="meta pf-hint" id="pf-hint" role="status"></p>
      </form><div id="pf-plan-view"></div>`;
      document.getElementById('profile-form').onsubmit = event => event.preventDefault();
      document.getElementById('pf-name').onchange = event => save({name: event.target.value.trim()});
      document.getElementById('pf-gender').onchange = event => { save({gender: event.target.value}); };
      document.getElementById('pf-major').onchange = event => { save({major: event.target.value, plan: '', passed: undefined}); render(); };
      const planSelect = document.getElementById('pf-plan');
      if (planSelect) planSelect.onchange = event => { save({plan: event.target.value}); render(); };
      const entry = document.getElementById('pf-entry');
      entry.oninput = () => {
        const value = entry.value.trim();
        save({entryTerm: value});
        const guess = suggestSemester(value, data.current_term);
        const hint = document.getElementById('pf-hint');
        if (guess && guess !== Number(profile.semester)) {
          hint.innerHTML = `Probably semester ${guess}. <button type="button" class="text-button" id="pf-use-guess">Use it</button>`;
          document.getElementById('pf-use-guess').onclick = () => { save({semester: guess}); render(); };
        } else hint.textContent = value && !guess ? 'Use a three-digit term code such as 251.' : '';
      };
      document.getElementById('pf-semester').onchange = event => { save({semester: event.target.value ? Number(event.target.value) : ''}); planView(); };
      entry.oninput();
      planView();
      host.append(dataPanel(render));
      const out = document.createElement('p');
      out.className = 'pf-logout';
      out.innerHTML = '<button type="button" class="text-button" id="pf-logout">Log out</button> <span class="meta">Removes this profile from the device. Your practice progress stays.</span>';
      out.querySelector('button').onclick = () => { store.logout(); location.href = url('./'); };
      host.append(out);
    }

    function planView() {
      const view = document.getElementById('pf-plan-view');
      const current = plan();
      const semester = Number(profile.semester);
      if (!current || !profile.major) { view.innerHTML = '<p class="meta">Choose your major to see suggestions.</p>'; return; }
      const names = new Set(current.semesters.flat().map(course => course.id));
      const before = new Set(current.semesters.slice(0, Math.max(semester - 1, 0)).flat().map(course => course.id));
      const passed = new Set(Array.isArray(profile.passed) ? profile.passed.filter(id => names.has(id)) : before);
      const mine = new Set(store.myCourses().map(row => row.id));
      const row = course => `<li class="rec-row"><a href="${escape(url(`courses/${course.id}/`))}"><span class="mini-code">${course.code}</span><span>${escape(course.title)}</span></a><small>${course.credits} cr.</small><button type="button" class="button quiet add-course" data-dev-only data-course="${course.id}" aria-pressed="${mine.has(course.id)}">${mine.has(course.id) ? 'Added ✓' : 'Add'}</button></li>`;
      const thisTerm = semester ? (current.semesters[semester - 1] || []).filter(course => !passed.has(course.id)) : [];
      const behind = semester ? current.semesters.slice(0, semester - 1).flat().filter(course => !passed.has(course.id)) : [];
      const groups = current.semesters.map((courses, index) => courses.length ? `<fieldset class="passed-group"><legend>${semesterLabel(index + 1)}</legend>${courses.map(course => `<label><input type="checkbox" value="${course.id}" ${passed.has(course.id) ? 'checked' : ''}> ${course.code} <small>${escape(course.title)}</small></label>`).join('')}</fieldset>` : '').join('');
      view.innerHTML = `<section class="pf-section" aria-labelledby="rec-heading"><div class="pf-head"><h2 id="rec-heading">${semester ? `Semester ${semester}` : 'Recommended courses'}</h2>${thisTerm.length ? '<button type="button" class="button quiet" id="add-all" data-dev-only>Add all</button>' : ''}</div>
        ${!semester ? '<p class="meta">Choose your semester to see what the plan schedules now.</p>' : thisTerm.length ? `<ul class="rec-list">${thisTerm.map(row).join('')}</ul>` : '<p class="meta">Nothing left in this semester.</p>'}</section>
        ${behind.length ? `<details class="pf-more" id="pf-behind" ${open.behind ? 'open' : ''}><summary>Earlier courses not ticked as passed (${behind.length})</summary><ul class="rec-list">${behind.map(row).join('')}</ul></details>` : ''}
        <details class="pf-more" id="pf-passed" ${open.passed ? 'open' : ''}><summary>Courses you have passed (${passed.size})</summary>${semester > 1 ? `<button type="button" class="text-button" id="tick-before">Tick everything before semester ${semester}</button>` : ''}${groups}</details>
        <p class="meta plan-note">From the <a href="${escape(current.source_url)}">${escape(current.option)} plan (${escape(current.revision_label)})</a>. Plans change between years, so confirm with your advisor.</p>`;
      view.querySelectorAll('.add-course').forEach(button => button.onclick = () => {
        if (mine.has(button.dataset.course)) store.removeCourse(button.dataset.course); else store.addCourse(button.dataset.course);
        planView();
      });
      for (const [name, id] of [['behind', 'pf-behind'], ['passed', 'pf-passed']]) {
        const details = document.getElementById(id);
        if (details) details.ontoggle = () => { open[name] = details.open; };
      }
      const addAll = document.getElementById('add-all');
      if (addAll) addAll.onclick = () => { thisTerm.forEach(course => store.addCourse(course.id)); planView(); };
      const tick = document.getElementById('tick-before');
      if (tick) tick.onclick = () => { save({passed: [...before]}); planView(); };
      view.querySelectorAll('.passed-group input').forEach(box => box.onchange = () => {
        open.passed = true;
        save({passed: [...view.querySelectorAll('.passed-group input:checked')].map(input => input.value)});
        planView();
      });
    }
    render();
  }

  // ------------------------------------------------------------ My courses
  function ring(percent, label) {
    const radius = 22, circumference = 2 * Math.PI * radius;
    return `<svg class="ring" viewBox="0 0 56 56" role="img" aria-label="${escape(label)}"><circle cx="28" cy="28" r="${radius}" class="ring-track"/><circle cx="28" cy="28" r="${radius}" class="ring-value" stroke-dasharray="${(circumference * percent / 100).toFixed(1)} ${circumference.toFixed(1)}" transform="rotate(-90 28 28)"/><text x="28" y="32" text-anchor="middle">${percent}%</text></svg>`;
  }
  function myCoursesPage() {
    const host = document.getElementById('my-courses-view');
    const info = data.info;
    const official = data.terms?.[data.current_term]?.finals || {};
    const finalFor = id => official[id] ? {date: official[id].date, time: official[id].time, official: true} : store.read().dates[id] ? {date: store.read().dates[id], official: false} : null;
    let reminderTime = '20:00';

    function render() {
      const rows = store.myCourses().filter(row => info[row.id]);
      const options = Object.entries(info).filter(([id]) => !rows.some(row => row.id === id)).sort(([a], [b]) => a.localeCompare(b));
      host.innerHTML = `<div class="my-toolbar"><button type="button" class="button primary" id="mc-add-open">+ Add course</button><a class="text-link" href="${escape(url('profile/'))}">Choose from my degree plan</a></div>
        <div class="my-grid" id="my-grid"></div><section class="course-section" id="materials-shelf" aria-labelledby="materials-heading"><h2 id="materials-heading">Materials</h2><div id="materials-list"></div></section>
        <section class="course-section" id="calendar-panel"><h2>Calendar</h2><p class="meta">Download exam dates and a daily practice reminder for courses that have an exam date. Practice reminders repeat until the day before the exam.</p><div class="card-actions"><label class="inline-field"><span>Reminder time</span><input type="time" id="reminder-time" value="${reminderTime}"></label><button type="button" class="button primary" id="calendar-download">Download calendar (.ics)</button></div><p class="notice" id="calendar-message" role="status" hidden></p></section>`;
      const grid = document.getElementById('my-grid');
      if (!rows.length) grid.innerHTML = '<div class="course-section"><h2>No courses yet</h2><p>Add the courses you are taking this term to see practice, old exams and exam countdowns in one place.</p></div>';
      for (const row of rows) grid.append(card(row));
      materials(rows);
      document.getElementById('mc-add-open').onclick = () => addDialog(options);
      document.getElementById('reminder-time').onchange = event => { reminderTime = event.target.value || '20:00'; };
      document.getElementById('calendar-download').onclick = calendar;
    }

    function addDialog(options) {
      const form = document.createElement('form');
      form.id = 'mc-add-form';
      form.className = 'login-form';
      form.noValidate = true;
      form.innerHTML = `<label><span>Course code</span><input id="mc-add" list="mc-options" placeholder="ICS 108" autocomplete="off" autofocus></label><datalist id="mc-options">${options.map(([id, item]) => `<option value="${item.code}">${escape(item.title)}</option>`).join('')}</datalist>
        <p class="notice" id="mc-message" role="alert" hidden></p><div class="card-actions"><button class="button primary" type="submit">Add</button><button type="button" class="button quiet" data-cancel>Cancel</button></div>`;
      const dialog = window.KfupmUI.modal({title: 'Add a course', body: form});
      form.querySelector('[data-cancel]').onclick = dialog.close;
      form.onsubmit = event => {
        event.preventDefault();
        const typed = form.querySelector('#mc-add').value.toLowerCase().replace(/\s+/g, '');
        if (!info[typed]) { const message = form.querySelector('#mc-message'); message.textContent = 'No archive course matches that code.'; message.hidden = false; return; }
        store.addCourse(typed);
        dialog.close();
        render();
      };
    }

    function card(row) {
      const item = info[row.id];
      const final = finalFor(row.id);
      const days = final ? daysUntil(final.date) : null;
      const progress = store.infiniteState(row.id);
      const total = item.distinct;
      const cleared = Math.min(progress.cleared, total);
      const percent = total ? Math.round(100 * cleared / total) : 0;
      const open = store.mistakes({course: row.id}).length;
      const remaining = Math.max(total - cleared, 0);
      const suggestion = days !== null && days > 0 && remaining ? Math.ceil(remaining / days) : 0;
      const goal = row.goal || 0;
      const today = store.answeredToday(row.id);
      const article = document.createElement('article');
      article.className = 'my-card course-card';
      article.dataset.course = row.id;
      let countdown;
      if (final) {
        const when = parseDay(final.date).toLocaleDateString(undefined, {weekday: 'short', day: 'numeric', month: 'short'});
        const phrase = days > 1 ? `in ${days} days` : days === 1 ? 'tomorrow' : days === 0 ? 'today' : 'passed';
        countdown = `<p class="countdown${days >= 0 && days <= 7 ? ' soon' : ''}"><strong>Final ${phrase}</strong> <span class="meta">${escape(when)}${final.time ? ' · ' + escape(final.time) : ''}${final.official ? ' · official' : ' · your date'}</span></p>`;
      } else countdown = '<p class="meta countdown">No final date yet.</p>';
      const dateField = final?.official ? '' : `<label class="inline-field"><span>Your exam date</span><input type="date" class="my-date" value="${final?.date || ''}"></label>`;
      const practice = total ? `<a class="button primary big" href="${escape(url(`courses/${row.id}/exam/?mode=infinite`))}">Practice</a>` : '';
      const exams = `<a class="button quiet big" href="${escape(url(`courses/${row.id}/#exams`))}">Old exams</a>`;
      const syllabus = item.syllabus ? `<a class="button quiet big" href="${escape(url(item.syllabus))}">Syllabus${item.syllabus_term ? ` (${item.syllabus_term})` : ''}</a>` : `<a class="button quiet big" href="${escape(item.source_url)}">Bulletin</a>`;
      const thin = !total && !item.exams;
      const telegram = item.telegram[0] ? `<a class="button quiet" href="${escape(item.telegram[0])}">Telegram group</a>` : '';
      article.innerHTML = `<div class="card-heading"><a class="course-code" href="${escape(url(`courses/${row.id}/`))}">${item.code}</a><span class="meta">${item.credits ?? ''}${item.credits != null ? ' credits' : ''}</span><button type="button" class="text-button remove-course" aria-label="Remove ${item.code}">Remove</button></div>
        <h2>${escape(item.title)}</h2>${countdown}${dateField}
        ${total ? `<div class="progress-line">${ring(percent, `${cleared} of ${total} questions cleared`)}<div><strong>${cleared} of ${total}</strong> questions cleared<br><a href="${escape(url(`mistakes/?course=${row.id}`))}">${open} open ${open === 1 ? 'mistake' : 'mistakes'}</a></div></div>` : ''}
        <div class="my-actions">${practice}${exams}${syllabus}</div>
        ${thin ? `<div class="card-actions thin-links">${telegram}<a class="button quiet" href="${escape(item.source_url)}">Official bulletin</a></div>` : ''}
        ${total ? `<div class="goal-line"><label class="inline-field"><span>Daily goal</span><input type="number" class="my-goal" min="0" max="500" value="${goal || ''}" placeholder="${suggestion || 10}"></label><span class="meta">Today ${today}${goal ? ` / ${goal}` : ''}${suggestion ? ` · about ${suggestion} a day finishes everything before the final` : ''}</span></div>` : ''}`;
      article.querySelector('.remove-course').onclick = () => { store.removeCourse(row.id); render(); };
      const date = article.querySelector('.my-date');
      if (date) date.onchange = () => { store.setUserDate(row.id, date.value); render(); };
      const goalInput = article.querySelector('.my-goal');
      if (goalInput) goalInput.onchange = () => { store.setGoal(row.id, Number(goalInput.value) || 0); render(); };
      return article;
    }

    function materials(rows) {
      const list = document.getElementById('materials-list');
      const withLinks = rows.filter(row => info[row.id].links.length);
      list.innerHTML = withLinks.length
        ? withLinks.map(row => `<h3>${info[row.id].code}</h3><ul>${info[row.id].links.map(link => `<li><a href="${escape(link.url)}" rel="noopener">${escape(link.title)}</a></li>`).join('')}</ul>`).join('')
        : '<p class="meta">No official links have been added for your courses yet. Only links to official publisher or university pages appear here; the archive does not host books.</p>';
    }

    function calendar() {
      const message = document.getElementById('calendar-message');
      const events = [];
      const today = store.today();
      for (const row of store.myCourses().filter(item => info[item.id])) {
        const final = finalFor(row.id);
        if (!final || daysUntil(final.date) < 0) continue;
        const code = info[row.id].code;
        events.push({uid: `final-${row.id}-${compact(final.date)}`, summary: `${code} final exam`, description: final.official ? 'Official final exam date' : 'Date entered by you', date: final.date, time: final.time, minutes: 120});
        const start = nextDay(today);
        if (start < final.date) {
          events.push({uid: `practice-${row.id}-${compact(start)}`, summary: `Practice ${code}`, description: `Open the course archive and practice ${code}.`, date: start, time: reminderTime, minutes: 30, repeatUntil: store.today(new Date(parseDay(final.date).getTime() - DAY))});
        }
      }
      if (!events.length) { message.textContent = 'Add an exam date to a course first.'; message.hidden = false; return; }
      download('kfupm-study-plan.ics', buildIcs(events), 'text/calendar');
      message.textContent = `Calendar downloaded with ${events.length} events.`;
      message.hidden = false;
    }
    render();
  }

  window.KfupmStudy = {buildIcs, suggestSemester, daysUntil, semesterLabel};

  // ------------------------------------------------------------ Completion (developer view)
  function completionPage() {
    const toggles = document.getElementById('level-toggles');
    if (!toggles) return;
    const major = document.getElementById('level-major');
    const blocks = [...document.querySelectorAll('.level-block')];
    function update() {
      const levels = [...toggles.querySelectorAll('input:checked')].map(input => input.value);
      let total = 0, complete = 0;
      for (const block of blocks) {
        let count = 0, done = 0;
        for (const item of block.querySelectorAll('li')) {
          item.hidden = Boolean(major.value) && !item.dataset.majors.split(' ').includes(major.value);
          if (item.hidden) continue;
          count++;
          if (item.dataset.status === 'complete') done++;
        }
        block.hidden = !levels.includes(block.dataset.level) || !count;
        block.querySelector('.level-count').textContent = `${done} of ${count} complete`;
        if (!block.hidden) { total += count; complete += done; }
      }
      document.getElementById('level-total').textContent = total
        ? `${complete} of ${total} selected courses complete (${Math.round(100 * complete / total)}%)`
        : 'Select at least one level.';
    }
    toggles.onchange = major.onchange = update;
    update();
  }

  ({mistakes: mistakesPage, completion: completionPage, profile: profilePage, 'my-courses': myCoursesPage}[page] || (() => {}))();
})();
