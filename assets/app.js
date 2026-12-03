(() => {
  'use strict';

  // Everything needed to download syllabi is already in the HTML.
  const themeToggle = document.querySelector('.theme-toggle');
  const systemTheme = window.matchMedia('(prefers-color-scheme: dark)');
  let manualTheme = false;
  try { manualTheme = ['light', 'dark'].includes(localStorage.getItem('syllabi-theme')); } catch (_) {}

  function applyTheme(theme) {
    document.documentElement.dataset.theme = theme;
    themeToggle.setAttribute('aria-label', `Switch to ${theme === 'dark' ? 'light' : 'dark'} mode`);
    document.querySelector('meta[name="theme-color"]').content = theme === 'dark' ? '#111814' : '#fafbf9';
  }

  applyTheme(document.documentElement.dataset.theme || (systemTheme.matches ? 'dark' : 'light'));
  themeToggle.hidden = false;
  themeToggle.addEventListener('click', () => {
    const theme = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
    manualTheme = true;
    applyTheme(theme);
    try { localStorage.setItem('syllabi-theme', theme); } catch (_) {}
  });
  systemTheme.addEventListener('change', event => {
    if (!manualTheme) applyTheme(event.matches ? 'dark' : 'light');
  });

  const cards = Array.from(document.querySelectorAll('.course-card'));
  const search = document.querySelector('#search');
  const availability = document.querySelector('#availability');
  const department = document.querySelector('#department');
  const clear = document.querySelector('#clear-search');
  const resultCount = document.querySelector('#result-count');
  const empty = document.querySelector('.empty-state');
  const normalize = value => value.toLowerCase().replace(/[^a-z0-9]/g, '');
  const index = cards.map(card => ({ card, text: normalize(card.dataset.search) }));

  function filterCourses() {
    const tokens = search.value.trim().split(/\s+/).map(normalize).filter(Boolean);
    let visible = 0;
    index.forEach(({ card, text }) => {
      const hasSyllabi = card.dataset.available === 'true';
      const matchesStatus = availability.value === 'all' ||
        (availability.value === 'available' ? hasSyllabi : !hasSyllabi);
      const matchesDepartment = !department || department.value === 'all' || department.value === card.dataset.department;
      const matches = matchesStatus && matchesDepartment && tokens.every(token => text.includes(token));
      card.hidden = !matches;
      if (matches) visible += 1;
    });
    resultCount.textContent = `Showing ${visible} ${visible === 1 ? 'course' : 'courses'}${visible !== cards.length ? ` of ${cards.length}` : ''}`;
    empty.hidden = visible > 0;
    clear.hidden = search.value.length === 0;
  }

  document.querySelector('.catalog-controls').hidden = false;
  search.addEventListener('input', filterCourses);
  availability.addEventListener('change', filterCourses);
  department?.addEventListener('change', filterCourses);
  clear.addEventListener('click', () => {
    search.value = '';
    filterCourses();
    search.focus();
  });
  document.querySelector('#reset-filters').addEventListener('click', () => {
    search.value = '';
    availability.value = 'all';
    if (department) department.value = 'all';
    filterCourses();
    search.focus();
  });

  cards.forEach(card => {
    const picker = card.querySelector('.term-picker');
    if (!picker) return;
    const select = picker.querySelector('select');
    const update = () => {
      card.querySelectorAll('[data-term-panel]').forEach(panel => {
        panel.hidden = panel.dataset.termPanel !== select.value;
      });
    };
    picker.hidden = false;
    select.addEventListener('change', update);
    update();
  });

  document.addEventListener('keydown', event => {
    const target = event.target;
    const editing = target.closest('input, textarea, select, [contenteditable="true"]');
    if (event.key === '/' && !editing && !event.ctrlKey && !event.metaKey && !event.altKey) {
      event.preventDefault();
      search.focus();
    }
    if (event.key === 'Escape' && target === search) {
      search.value = '';
      filterCourses();
    }
  });
  filterCourses();
})();
