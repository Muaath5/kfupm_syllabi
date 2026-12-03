(() => {
  'use strict';
  // Normalize older generated course pages when only the shared assets are replaced.
  document.querySelectorAll('a.download-button[data-term]').forEach(link => {
    const term = link.dataset.term;
    if (!/^\d{3}$/.test(term)) return;
    const label = link.dataset.kind === 'lab' || link.classList.contains('lab-button') ? 'Lab' : 'Syllabus';
    const caption = link.querySelector('span:not(.file-meta)');
    if (caption) caption.textContent = `${label} (${term})`;
    link.querySelectorAll('.file-meta').forEach(node => node.remove());
  });
  const root = document.documentElement;
  const toggle = document.querySelector('.theme-toggle');
  const preference = matchMedia('(prefers-color-scheme: dark)');
  let saved;
  try { saved = localStorage.getItem('syllabi-theme'); } catch (_) {}
  let manual = saved === 'light' || saved === 'dark';
  function setTheme(value) {
    root.dataset.theme = value;
    toggle.setAttribute('aria-label', `Switch to ${value === 'dark' ? 'light' : 'dark'} mode`);
    document.querySelector('meta[name="theme-color"]').content = value === 'dark' ? '#171a18' : '#ffffff';
  }
  setTheme(manual ? saved : preference.matches ? 'dark' : 'light');
  toggle.addEventListener('click', () => {
    const value = root.dataset.theme === 'dark' ? 'light' : 'dark';
    manual = true;
    setTheme(value);
    try { localStorage.setItem('syllabi-theme', value); } catch (_) {}
  });
  preference.addEventListener('change', event => {
    if (!manual) setTheme(event.matches ? 'dark' : 'light');
  });

  const search = document.querySelector('#search');
  const department = document.querySelector('#department');
  const normalize = value => value.toLowerCase().replace(/[^a-z0-9]/g, '');
  const cards = Array.from(document.querySelectorAll('.course-card'));
  const index = cards.map(card => ({ card, text: normalize(card.dataset.search) }));
  function filter() {
    const tokens = search.value.toLowerCase().split(/\s+/).map(normalize).filter(Boolean);
    let visible = 0;
    index.forEach(({ card, text }) => {
      const matchesDepartment = !department || department.value === 'all' || department.value === card.dataset.department;
      card.hidden = !matchesDepartment || !tokens.every(token => text.includes(token));
      if (!card.hidden) visible++;
    });
    document.querySelector('.empty-state').hidden = visible > 0;
    document.querySelector('#result-count').textContent = `${visible} ${visible === 1 ? 'course' : 'courses'}`;
  }
  search?.addEventListener('input', filter);
  department?.addEventListener('change', filter);
  const controls = document.querySelector('.catalog-controls');
  if (controls) controls.hidden = false;
  cards.forEach(card => {
    const picker = card.querySelector('.term-picker');
    if (!picker) return;
    const select = picker.querySelector('select');
    const update = () => card.querySelectorAll('[data-term-panel]').forEach(panel => {
      panel.hidden = panel.dataset.termPanel !== select.value;
    });
    picker.hidden = false;
    select.addEventListener('change', update);
    update();
  });
  document.addEventListener('keydown', event => {
    if (!search) return;
    const editing = event.target.closest('input, textarea, select, [contenteditable="true"]');
    if (event.key === '/' && !editing && !event.ctrlKey && !event.metaKey && !event.altKey) {
      event.preventDefault();
      search.focus();
    }
    if (event.key === 'Escape' && event.target === search) {
      search.value = '';
      filter();
    }
  });
  document.addEventListener('click', event => {
    const link = event.target.closest('a[data-course][data-term][data-kind]');
    if (!link || typeof window.gtag !== 'function') return;
    window.gtag('event', 'syllabus_download', {
      course_id: link.dataset.course,
      term: link.dataset.term,
      syllabus_type: link.dataset.kind,
      transport_type: 'beacon'
    });
  });
  if (search) filter();
})();
