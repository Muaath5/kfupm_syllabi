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
        host.innerHTML = '<section class="course-section"><h2>Nothing here yet</h2><p>Wrong answers from old exams and Infinite Questions are collected on this page so you can review and retake them.</p><a class="button quiet" href="' + escape(url('./')) + '">Browse courses</a></section>';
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
      section.innerHTML = `<h2>${escape(course.code)} · Accuracy by chapter</h2><p class="meta">Based on every question you answered in exams and Infinite Questions.</p>`;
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

  // ------------------------------------------------------------ Completion (developer view)
  function completionPage() {
    const table = document.getElementById('work-table');
    if (!table) return;
    const select = document.getElementById('work-major');
    const rows = [...table.tBodies[0].rows];
    function update() {
      let rank = 0;
      for (const row of rows) {
        const show = !select.value || row.dataset.majors.split(' ').includes(select.value);
        row.hidden = !show;
        if (show) row.cells[0].textContent = String(++rank);
      }
    }
    const field = value => `"${String(value).replace(/"/g, '""')}"`;
    document.getElementById('work-csv').onclick = () => {
      const lines = [['Rank', 'Course', 'Title', 'Status', 'Plans', 'Missing', 'Score', 'Majors'].map(field).join(',')];
      for (const row of rows.filter(item => !item.hidden)) {
        const [rank, course, status, plans, missing, score, majors] = [...row.cells].map(cell => cell.textContent.trim());
        const link = row.querySelector('a');
        lines.push([rank, link.textContent, row.querySelector('small').textContent, status, plans, missing, score, majors].map(field).join(','));
      }
      const blob = new Blob([lines.join('\n') + '\n'], {type: 'text/csv'});
      const anchor = document.createElement('a');
      anchor.href = URL.createObjectURL(blob);
      anchor.download = `work-on-next${select.value ? '-' + select.value : ''}.csv`;
      document.body.append(anchor);
      anchor.click();
      anchor.remove();
      setTimeout(() => URL.revokeObjectURL(anchor.href), 1000);
    };
    select.onchange = update;
    update();
  }

  ({mistakes: mistakesPage, completion: completionPage}[page] || (() => {}))();
})();
