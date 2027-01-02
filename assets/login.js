(() => {
  'use strict';
  // A "login" here is a profile saved in this browser (name, batch, major). There is no server account.
  const store = window.KfupmStore;
  const root = document.body.dataset.root || './';
  const abs = path => new URL(root + path, document.baseURI).href;
  const escape = text => String(text).replace(/[&<>"']/g, ch => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[ch]));
  const UI = window.KfupmUI = {};
  let modalCount = 0;

  // ---- Small dialog used by login and Add course (My courses is developer-only).
  UI.modal = ({title, body}) => {
    const id = `modal-title-${++modalCount}`;
    const last = document.activeElement;
    const wrap = document.createElement('div');
    wrap.className = 'modal';
    wrap.innerHTML = `<div class="modal-backdrop"></div><div class="modal-box" role="dialog" aria-modal="true" aria-labelledby="${id}"><div class="modal-head"><h2 id="${id}">${escape(title)}</h2><button type="button" class="icon-button modal-close" aria-label="Close">×</button></div><div class="modal-body"></div></div>`;
    const content = wrap.querySelector('.modal-body');
    if (typeof body === 'string') content.innerHTML = body; else content.append(body);
    document.body.append(wrap);
    const api = {el: wrap, body: content, closed: false, onclose: null};
    function onKey(event) {
      if (event.key === 'Escape') { event.stopPropagation(); api.close(); return; }
      if (event.key !== 'Tab') return;
      const items = [...wrap.querySelectorAll('button, input, select, a[href], textarea')].filter(item => !item.disabled && !item.hidden && item.offsetParent !== null || item === document.activeElement);
      if (!items.length) return;
      const first = items[0], end = items[items.length - 1];
      if (event.shiftKey && document.activeElement === first) { event.preventDefault(); end.focus(); }
      else if (!event.shiftKey && document.activeElement === end) { event.preventDefault(); first.focus(); }
    }
    api.close = () => {
      if (api.closed) return;
      api.closed = true;
      document.removeEventListener('keydown', onKey, true);
      wrap.remove();
      last?.focus?.();
      api.onclose?.();
    };
    document.addEventListener('keydown', onKey, true);
    wrap.querySelector('.modal-backdrop').onclick = api.close;
    wrap.querySelector('.modal-close').onclick = api.close;
    setTimeout(() => (content.querySelector('[autofocus], input, select, button') || wrap.querySelector('.modal-close')).focus(), 0);
    return api;
  };

  // ---- Batch (entry term) to semester number, counting regular terms (1 and 2) only.
  const nextRegular = term => term % 10 === 1 ? term + 1 : (Math.floor(term / 10) + 1) * 10 + 1;
  UI.suggestSemester = (entry, current) => {
    if (!/^\d{2}[123]$/.test(String(entry)) || !current) return null;
    let term = Number(entry);
    if (term % 10 === 3) term = nextRegular(term);
    let count = 1;
    while (term < current && count < 20) { term = nextRegular(term); count++; }
    return Math.min(count, 8);
  };

  let majorsPromise = null;
  const loadMajors = () => majorsPromise ||= fetch(abs('majors.json')).then(response => response.ok ? response.json() : Promise.reject(new Error('majors')));

  UI.openLogin = async () => {
    let info;
    try { info = await loadMajors(); } catch { info = null; }
    const profile = store.profile();
    const form = document.createElement('form');
    form.className = 'login-form';
    form.noValidate = true;
    form.innerHTML = `<p class="meta">Saved on this device only. There is no account or password.</p>
      <label><span>Name</span><input name="name" autocomplete="given-name" maxlength="40" value="${escape(profile.name || '')}" required></label>
      <label><span>Batch</span><input name="batch" inputmode="numeric" maxlength="3" placeholder="251" value="${escape(profile.entryTerm || '')}" required><small>The term you started, like 251</small></label>
      <label><span>Major</span><select name="major" required><option value="">Choose your major</option>${(info?.majors || []).map(major => `<option value="${escape(major.id)}" ${major.id === profile.major ? 'selected' : ''}>${escape(major.title)}</option>`).join('')}</select></label>
      <label><span>Sections</span><select name="gender" required><option value="">Male or female</option><option value="male" ${profile.gender === 'male' ? 'selected' : ''}>Male</option><option value="female" ${profile.gender === 'female' ? 'selected' : ''}>Female</option></select></label>
      <p class="notice" role="alert" hidden></p>
      <div class="card-actions"><button type="submit" class="button primary">Continue</button><button type="button" class="button quiet" data-cancel>Cancel</button></div>`;
    const dialog = UI.modal({title: 'Log in', body: form});
    const message = form.querySelector('.notice');
    const fail = text => { message.textContent = text; message.hidden = false; };
    if (!info) fail('The major list could not be loaded. Check your connection and try again.');
    form.querySelector('[data-cancel]').onclick = () => dialog.close();
    form.onsubmit = event => {
      event.preventDefault();
      const name = form.elements.name.value.trim();
      const batch = form.elements.batch.value.trim();
      const major = form.elements.major.value;
      if (!name) return fail('Enter your name.');
      if (!/^\d{2}[123]$/.test(batch)) return fail('Batch is a three-digit term code such as 251.');
      if (!major) return fail('Choose your major.');
      const gender = form.elements.gender.value;
      if (!gender) return fail('Choose male or female sections.');
      const semester = UI.suggestSemester(batch, info.current_term);
      store.setProfile({name, entryTerm: batch, major, gender, plan: '', passed: undefined, ...(semester ? {semester} : {})});
      location.href = abs('profile/');
    };
    return dialog;
  };

  // ---- Menu: Log in button, or the name once logged in.
  const slot = document.getElementById('account-slot');
  const loggedIn = store.loggedIn();
  if (slot) {
    if (loggedIn) {
      const name = store.profile().name;
      slot.innerHTML = `<a class="account-chip" href="${escape(abs('profile/'))}" title="Your profile"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="8" r="4" fill="none" stroke="currentColor" stroke-width="1.6"/><path d="M4 20c1-4 4-6 8-6s7 2 8 6" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg><span>${escape(name || 'Profile')}</span></a>`;
    } else {
      slot.innerHTML = '<button type="button" id="login-open" class="button quiet login-button">Log in</button>';
      slot.querySelector('button').onclick = () => UI.openLogin();
    }
  }

  // Nothing asks for the student's details until they press Log in.
  const mistakesLink = document.querySelector('.site-menu [data-needs-mistakes]');
  if (mistakesLink && store.mistakes().length) mistakesLink.hidden = false;
})();
