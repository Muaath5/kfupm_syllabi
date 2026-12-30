(() => {
  'use strict';
  // Quick search: Ctrl/Cmd+K, "/" or the header button. The index loads only when first opened.
  const root = document.body.dataset.root || './';
  const button = document.getElementById('palette-open');
  let index = null, loading = null, dialog = null, results = [], active = 0, last = null;
  const pages = [
    ...(document.documentElement.dataset.dev === '1' ? [['My courses', 'my-courses/']] : []),
    ...(window.KfupmStore.loggedIn() ? [['Profile', 'profile/']] : []),
    ['Mistakes', 'mistakes/'], ['Saved questions', 'saved/'],
    ['Compare majors', 'compare/'], ['Departments', 'departments/'], ['Majors', 'majors/'],
  ];
  const norm = text => String(text).toLowerCase().replace(/[^a-z0-9\u0600-\u06ff]+/g, '');
  const words = text => String(text).toLowerCase().split(/[^a-z0-9\u0600-\u06ff]+/).filter(Boolean);
  const escape = text => String(text).replace(/[&<>"']/g, ch => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[ch]));

  function load() {
    loading ||= fetch(new URL(root + 'search-index.json', document.baseURI).href).then(response => response.ok ? response.json() : Promise.reject(new Error('index'))).then(rows => { index = rows; });
    return loading;
  }
  function search(query) {
    const compact = norm(query), terms = words(query);
    if (!compact) return pages.map(([title, path]) => ({code: '', title, path}));
    const scored = [];
    for (const row of (index || []).concat(pages.map(([title, path]) => [title.replace(/\s/g, ''), title, path]))) {
      const [code, title, path] = row;
      const key = norm(code), name = norm(title);
      let score = 0;
      if (key === compact) score = 100;
      else if (key.startsWith(compact)) score = 80 - Math.min(key.length - compact.length, 20);
      else if (terms.length && terms.every(term => name.includes(term) || key.includes(term))) score = 40 - Math.min(name.length / 10, 20);
      else if (name.includes(compact)) score = 30;
      if (score) scored.push({code: pages.some(page => page[1] === path) ? '' : code.toUpperCase(), title, path, score});
    }
    return scored.sort((a, b) => b.score - a.score || a.code.localeCompare(b.code)).slice(0, 8);
  }
  function paint(list) {
    const input = dialog.querySelector('input');
    results = list;
    active = Math.min(active, Math.max(results.length - 1, 0));
    const box = dialog.querySelector('[role=listbox]');
    box.innerHTML = results.length
      ? results.map((row, i) => `<a role="option" id="palette-${i}" href="${escape(root + row.path)}" aria-selected="${i === active}"><strong class="course-code dpt" data-dept="${escape(row.code.replace(/\d.*/, ''))}">${escape(row.code)}</strong><span>${escape(row.title)}</span></a>`).join('')
      : '<p class="meta palette-empty">No matches. Try a course code such as ICS 108.</p>';
    input.setAttribute('aria-activedescendant', results.length ? `palette-${active}` : '');
  }
  function build() {
    dialog = document.createElement('div');
    dialog.className = 'palette';
    dialog.hidden = true;
    dialog.innerHTML = '<div class="palette-backdrop"></div><div class="palette-box" role="dialog" aria-modal="true" aria-label="Search the archive"><input type="search" role="combobox" aria-expanded="true" aria-controls="palette-list" aria-autocomplete="list" placeholder="Search courses or pages" autocomplete="off" spellcheck="false"><div id="palette-list" role="listbox" aria-label="Results"></div><p class="meta palette-hint">↑ ↓ to move · Enter to open · Esc to close</p></div>';
    document.body.append(dialog);
    const input = dialog.querySelector('input');
    dialog.querySelector('.palette-backdrop').onclick = close;
    input.addEventListener('input', () => { active = 0; paint(search(input.value)); });
    input.addEventListener('keydown', event => {
      if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
        event.preventDefault();
        if (results.length) active = (active + (event.key === 'ArrowDown' ? 1 : results.length - 1)) % results.length;
        paint(results);
        dialog.querySelector(`#palette-${active}`)?.scrollIntoView?.({block: 'nearest'});
      } else if (event.key === 'Enter' && results[active]) {
        event.preventDefault();
        location.href = root + results[active].path;
      }
    });
  }
  function open() {
    if (!dialog) build();
    last = document.activeElement;
    dialog.hidden = false;
    const input = dialog.querySelector('input');
    input.value = '';
    active = 0;
    paint(search(''));
    input.focus();
    load().then(() => { if (!dialog.hidden) paint(search(input.value)); }, () => {
      dialog.querySelector('.palette-hint').textContent = 'Course search is unavailable offline until you have visited the site online.';
    });
  }
  function close() {
    if (!dialog || dialog.hidden) return;
    dialog.hidden = true;
    last?.focus?.();
  }
  const typing = target => /^(INPUT|TEXTAREA|SELECT)$/.test(target.tagName) || target.isContentEditable;
  document.addEventListener('keydown', event => {
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k') { event.preventDefault(); dialog && !dialog.hidden ? close() : open(); }
    else if (event.key === '/' && !typing(event.target) && !event.ctrlKey && !event.metaKey && !event.altKey) { event.preventDefault(); open(); }
    else if (event.key === 'Escape') close();
  });
  if (button) button.onclick = open;
  for (const tab of document.querySelectorAll('.tabbar [data-search]')) tab.onclick = open;
  window.KfupmPalette = {search, open, close, ready: load};
})();
