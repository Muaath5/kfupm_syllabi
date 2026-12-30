(() => {
  'use strict';
  // One versioned module owns every piece of study data kept in the browser.
  // Older keys (preferences, theme, exam attempts, Infinite progress) stay where they are and are
  // never deleted; migrations copy what is needed into the versioned record below.
  const VERSION = 2;
  const DATA_KEY = 'kfupm-user-data';
  const EXPORT_FORMAT = 'kfupm-syllabi-export';
  const KEY_PATTERN = /^kfupm-[A-Za-z0-9:_.-]{1,80}$/;
  const MAX_VALUE = 3 * 1024 * 1024;
  const MAX_TOTAL = 6 * 1024 * 1024;
  const MAX_HISTORY = 50;
  const MASTERED_STREAK = 2;
  const memory = new Map();

  function rawGet(key) {
    try { return localStorage.getItem(key); } catch { return memory.get(key) ?? null; }
  }
  function rawSet(key, value) {
    try { localStorage.setItem(key, value); } catch { memory.set(key, value); }
  }
  function storedKeys() {
    try {
      const keys = [];
      for (let i = 0; i < localStorage.length; i++) keys.push(localStorage.key(i));
      return keys.filter(key => KEY_PATTERN.test(key));
    } catch { return [...memory.keys()].filter(key => KEY_PATTERN.test(key)); }
  }
  function parse(text, fallback) {
    try {
      const value = JSON.parse(text);
      return value ?? fallback;
    } catch { return fallback; }
  }
  function today(date = new Date()) {
    const pad = value => String(value).padStart(2, '0');
    return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
  }
  const isObject = value => value !== null && typeof value === 'object' && !Array.isArray(value);

  // ---------------------------------------------------------------- migrations
  // migrations[n] upgrades a record from version n-1 to version n. Never edit a shipped migration;
  // add a new one and raise VERSION.
  const migrations = {
    2(data) {
      // Version 1 was "no versioned record": mistakes lived in kfupm-exams:<course>:missed as bare
      // question keys. Keep them as stubs; the exam page fills in the text the next time it loads the course.
      for (const key of storedKeys()) {
        const match = /^kfupm-exams:([a-z]+\d{3}):missed$/.exec(key);
        if (!match) continue;
        const list = parse(rawGet(key), []);
        if (!Array.isArray(list)) continue;
        for (const questionKey of list) {
          if (typeof questionKey !== 'string' || !questionKey || data.mistakes[questionKey]) continue;
          data.mistakes[questionKey] = {
            key: questionKey, course: match[1], stub: true, wrong: 1, right: 0, streak: 0,
            mastered: false, manual: false, last: 0,
          };
        }
      }
    },
  };
  function blank() {
    return {version: 1, bookmarks: {}, mistakes: {}, stats: {}, history: {}, profile: {}, courses: {}, dates: {}, activity: {}, pins: {}, answered: {}, recent: null};
  }
  function normalize(value) {
    const data = isObject(value) ? value : blank();
    for (const [field, empty] of Object.entries(blank())) {
      if (field === 'recent') continue;
      if (!isObject(data[field])) data[field] = empty;
    }
    if (!Number.isInteger(data.version) || data.version < 1) data.version = 1;
    return data;
  }
  function migrate(data) {
    while (data.version < VERSION) {
      const step = data.version + 1;
      migrations[step](data);
      data.version = step;
    }
    return data;
  }

  let cacheRaw = null;
  let cacheData = null;
  function read() {
    const raw = rawGet(DATA_KEY);
    if (cacheData && raw === cacheRaw) return cacheData;
    const parsed = raw === null ? null : parse(raw, null);
    if (parsed && Number.isInteger(parsed.version) && parsed.version > VERSION) {
      // Written by a newer release: read it without touching it.
      cacheRaw = raw; cacheData = normalize(parsed); cacheData.readOnly = true;
      return cacheData;
    }
    const data = migrate(normalize(parsed));
    if (raw === null || data.version !== (parsed?.version)) write(data);
    else { cacheRaw = raw; cacheData = data; }
    return data;
  }
  function write(data) {
    if (data.readOnly) return;
    const text = JSON.stringify(data);
    rawSet(DATA_KEY, text);
    cacheRaw = text; cacheData = data;
  }
  function update(change) {
    const data = read();
    const result = change(data);
    write(data);
    return result;
  }

  // ---------------------------------------------------------------- helpers
  function excerpt(text, limit = 160) {
    const plain = String(text ?? '')
      .replace(/!\[[^\]]*\]\([^)]*\)/g, '[figure]')
      .replace(/\[([^\]]+)\]\([^)]*\)/g, '$1')
      .replace(/```[^\n]*\n?/g, '')
      .replace(/\$\$?/g, '')
      .replace(/\s+/g, ' ')
      .trim();
    return plain.length > limit ? plain.slice(0, limit - 1).trimEnd() + '…' : plain;
  }
  const chapterOf = section => /^\d+(?=\.|$)/.exec(String(section ?? '').trim())?.[0] ?? '';
  const safeId = value => typeof value === 'string' && /^[0-9a-f]{12}(?:-\d+)?$/.test(value);
  const safeKey = value => typeof value === 'string' && /^[0-9a-f]{32}$|^[\w:.-]{1,80}$/.test(value);

  // ---------------------------------------------------------------- question bookmarks
  function bookmarks() {
    return Object.values(read().bookmarks).sort((a, b) => (b.t || 0) - (a.t || 0));
  }
  function hasBookmark(id) { return Boolean(read().bookmarks[id]); }
  function toggleBookmark(meta) {
    if (!safeId(meta?.id)) return false;
    return update(data => {
      if (data.bookmarks[meta.id]) { delete data.bookmarks[meta.id]; return false; }
      data.bookmarks[meta.id] = {
        id: meta.id, key: meta.key || '', course: meta.course, exam: meta.exam, format: meta.format,
        section: meta.section || '', text: excerpt(meta.text), t: Date.now(),
      };
      return true;
    });
  }

  // ---------------------------------------------------------------- mistakes and accuracy
  function recordAnswer(meta, correct) {
    if (!meta?.key || !meta.course) return;
    update(data => {
      const day = today();
      const counts = data.activity[day] ||= {};
      counts[meta.course] = (counts[meta.course] || 0) + 1;
      for (const old of Object.keys(data.activity).sort().slice(0, -60)) delete data.activity[old];
      (data.answered[meta.course] ||= {})[meta.key] = correct ? 1 : 0;
      const chapter = meta.chapter ?? chapterOf(meta.section);
      if (chapter) {
        const stats = data.stats[meta.course] ||= {};
        const slot = stats[`${meta.chapterSet || ''}:${chapter}`] ||= {answered: 0, correct: 0};
        slot.answered++;
        if (correct) slot.correct++;
      }
      const record = data.mistakes[meta.key];
      if (correct) {
        if (!record) return;
        record.right = (record.right || 0) + 1;
        record.streak = (record.streak || 0) + 1;
        record.last = Date.now();
        if (record.streak >= MASTERED_STREAK) { record.mastered = true; record.manual = false; }
        return;
      }
      const next = {
        wrong: (record?.wrong || 0) + 1, right: record?.right || 0, streak: 0, mastered: false, manual: false,
      };
      data.mistakes[meta.key] = {
        ...record, ...next, key: meta.key, id: meta.id || record?.id || '', course: meta.course,
        exam: meta.exam || record?.exam || '', format: meta.format || record?.format || 'mcq',
        chapterSet: meta.chapterSet ?? record?.chapterSet ?? '', chapter: chapter || record?.chapter || '',
        section: meta.section || record?.section || '', text: excerpt(meta.text) || record?.text || '',
        stub: false, last: Date.now(),
      };
    });
    mirrorMissed(meta.course);
  }
  // Older releases read this list; keeping it current lets a tester switch branches without losing the queue.
  function mirrorMissed(course) {
    try { rawSet(`kfupm-exams:${course}:missed`, JSON.stringify([...activeKeys(course)])); } catch {}
  }
  function mistakes({course, exam, chapterSet, chapter, mastered = false} = {}) {
    return Object.values(read().mistakes).filter(record =>
      (!course || record.course === course) && (!exam || record.exam === exam) &&
      (chapter === undefined || chapter === '' || (record.chapter === chapter && (chapterSet === undefined || record.chapterSet === chapterSet))) &&
      (mastered === 'all' || Boolean(record.mastered) === mastered)
    ).sort((a, b) => (b.last || 0) - (a.last || 0));
  }
  function activeKeys(course) {
    return new Set(mistakes({course}).map(record => record.key));
  }
  function setMastered(key, flag) {
    update(data => {
      const record = data.mistakes[key];
      if (!record) return;
      record.mastered = Boolean(flag);
      record.manual = Boolean(flag);
      if (!flag) record.streak = 0;
    });
  }
  function removeMistake(key) {
    update(data => { delete data.mistakes[key]; });
  }
  // Fill in text and ids on records that came from older, text-less storage once the course's questions are loaded.
  function enrich(items) {
    const data = read();
    const pending = items.filter(item => data.mistakes[item.key]?.stub);
    if (!pending.length) return;
    update(current => {
      for (const item of pending) {
        const record = current.mistakes[item.key];
        if (!record?.stub) continue;
        Object.assign(record, {
          id: item.id || '', exam: item.exam || '', format: item.format || 'mcq', chapterSet: item.chapterSet || '',
          chapter: item.chapter || chapterOf(item.section), section: item.section || '', text: excerpt(item.text), stub: false,
        });
      }
    });
  }
  function chapterStats(course) { return read().stats[course] || {}; }

  // ---------------------------------------------------------------- My courses
  const COURSE_ID = /^[a-z]+\d{3}$/;
  function myCourses() {
    return Object.entries(read().courses).filter(([id, row]) => COURSE_ID.test(id) && row?.added).map(([id, row]) => ({id, ...row}));
  }
  function addCourse(id) {
    if (COURSE_ID.test(id)) update(data => { data.courses[id] = {...data.courses[id], added: true}; });
  }
  function removeCourse(id) {
    update(data => { if (data.courses[id]) data.courses[id].added = false; });
  }
  function setGoal(id, perDay) {
    if (!COURSE_ID.test(id)) return;
    update(data => { data.courses[id] = {...data.courses[id], goal: Number.isInteger(perDay) && perDay > 0 ? Math.min(perDay, 500) : 0}; });
  }
  function setUserDate(id, date) {
    if (!COURSE_ID.test(id)) return;
    update(data => {
      if (/^\d{4}-\d{2}-\d{2}$/.test(date)) data.dates[id] = date; else delete data.dates[id];
    });
  }
  const answeredToday = course => read().activity[today()]?.[course] || 0;
  function infiniteState(course) {
    const state = parse(rawGet(`kfupm-exams:${course}:infinite`), {});
    return {cleared: Array.isArray(state.cleared) ? state.cleared.length : 0, seen: Array.isArray(state.seen) ? state.seen.length : 0};
  }

  // ---------------------------------------------------------------- pinned courses and progress
  // Pins keep the order they were added in.
  const pins = () => Object.entries(read().pins).filter(([id]) => COURSE_ID.test(id)).sort((a, b) => a[1] - b[1]).map(([id]) => id);
  function togglePin(id) {
    if (!COURSE_ID.test(id)) return false;
    return update(data => {
      if (data.pins[id]) { delete data.pins[id]; return false; }
      data.pins[id] = Date.now();
      return true;
    });
  }
  // Distinct questions answered in a course, and how many are still open mistakes.
  function progress(course) {
    const answered = new Set(Object.keys(read().answered[course] || {}));
    const state = parse(rawGet(`kfupm-exams:${course}:infinite`), {});
    for (const key of Array.isArray(state.seen) ? state.seen : []) answered.add(key);
    const open = activeKeys(course);
    for (const key of open) answered.add(key);
    return {answered: answered.size, retry: open.size};
  }

  // ---------------------------------------------------------------- Infinite history
  function history(course) {
    const list = read().history[course];
    return Array.isArray(list) ? list : [];
  }
  function pushHistory(course, entry) {
    update(data => {
      const list = Array.isArray(data.history[course]) ? data.history[course] : [];
      list.push(entry);
      data.history[course] = list.slice(-MAX_HISTORY);
    });
  }
  function clearHistory(course) { update(data => { delete data.history[course]; }); }

  // ---------------------------------------------------------------- export and import
  function exportData() {
    read();
    const keys = {};
    for (const key of storedKeys()) {
      const value = rawGet(key);
      if (typeof value === 'string') keys[key] = value;
    }
    return {format: EXPORT_FORMAT, version: VERSION, exportedAt: new Date().toISOString(), keys};
  }
  function validateExport(value) {
    if (!isObject(value) || value.format !== EXPORT_FORMAT) throw new Error('This is not a Course Archive export file.');
    if (!Number.isInteger(value.version) || value.version < 1 || value.version > VERSION) {
      throw new Error('This export was made by a newer version of the site.');
    }
    if (!isObject(value.keys)) throw new Error('The export file has no data.');
    let total = 0;
    for (const [key, text] of Object.entries(value.keys)) {
      if (!KEY_PATTERN.test(key) || typeof text !== 'string') throw new Error(`Unexpected entry: ${String(key).slice(0, 40)}`);
      if (text.length > MAX_VALUE) throw new Error('An entry in the export file is too large.');
      total += text.length;
      if (key === DATA_KEY) {
        const inner = parse(text, null);
        if (!isObject(inner) || !Number.isInteger(inner.version) || inner.version > VERSION) throw new Error('The saved study data is not readable.');
      }
    }
    if (total > MAX_TOTAL) throw new Error('The export file is too large.');
    return value;
  }
  function mergeData(base, incoming) {
    const result = migrate(normalize(base));
    const other = migrate(normalize(incoming));
    for (const [id, record] of Object.entries(other.bookmarks)) if (!result.bookmarks[id]) result.bookmarks[id] = record;
    for (const [key, record] of Object.entries(other.mistakes)) {
      const mine = result.mistakes[key];
      if (!mine || (record.last || 0) > (mine.last || 0)) result.mistakes[key] = record;
    }
    for (const [course, list] of Object.entries(other.history)) if (!result.history[course]) result.history[course] = list;
    for (const [course, stats] of Object.entries(other.stats)) if (!result.stats[course]) result.stats[course] = stats;
    for (const field of ['profile', 'courses', 'dates', 'activity', 'pins']) result[field] = {...other[field], ...result[field]};
    for (const [course, keys] of Object.entries(other.answered)) result.answered[course] = {...keys, ...result.answered[course]};
    if (!result.recent) result.recent = other.recent;
    return result;
  }
  function importData(value, mode = 'replace') {
    const file = validateExport(typeof value === 'string' ? parse(value, null) : value);
    let imported = 0;
    for (const [key, text] of Object.entries(file.keys)) {
      const current = rawGet(key);
      if (mode === 'merge' && current !== null) {
        if (key === DATA_KEY) rawSet(key, JSON.stringify(mergeData(parse(current, {}), parse(text, {}))));
        else if (key.endsWith(':missed')) {
          const combined = new Set([...parse(current, []), ...parse(text, [])]);
          rawSet(key, JSON.stringify([...combined]));
        } else continue;
      } else rawSet(key, text);
      imported++;
    }
    cacheRaw = null; cacheData = null;
    read();
    return {imported, bookmarks: Object.keys(read().bookmarks).length, mistakes: Object.keys(read().mistakes).length};
  }

  window.KfupmStore = {
    VERSION, DATA_KEY, MAX_HISTORY, MASTERED_STREAK,
    read, update, excerpt, chapterOf, safeId,
    bookmarks, hasBookmark, toggleBookmark,
    recordAnswer, mistakes, activeKeys, setMastered, removeMistake, enrich, chapterStats,
    history, pushHistory, clearHistory,
    exportData, importData, today,
    pins, togglePin, progress,
    myCourses, addCourse, removeCourse, setGoal, setUserDate, answeredToday, infiniteState,
    profile: () => read().profile,
    setProfile: patch => update(data => { Object.assign(data.profile, patch); }),
    // "Logged in" only means a profile exists on this device; there is no server account.
    loggedIn: () => Boolean(read().profile.major),
    logout: () => update(data => { data.profile = {skipped: true}; }),
    remember: recent => update(data => { data.recent = {...recent, t: Date.now()}; }),
    recent: () => read().recent,
    dismissRecent: () => update(data => { if (data.recent) data.recent.dismissed = true; }),
  };
})();
