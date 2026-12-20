(() => {
  'use strict';
  // Question reports open Telegram's official share dialog (https://t.me/share/url) with a structured
  // message. Nothing is sent automatically: the person picks the chat and can edit the text first.
  const TYPES = [
    ['invalid', 'Invalid Question', 'The question is unclear, incomplete or has a missing figure.'],
    ['spelling', 'Wrong Spelling', 'A word, symbol or formula is typed incorrectly.'],
    ['answer', 'Wrong Answer', 'The answer the site marks as correct looks wrong.'],
    ['other', 'Other', 'Anything else about this question.'],
  ];
  const LIMITS = {excerpt: 220, option: 120, note: 500, message: 3500};
  const escape = value => String(value).replace(/[&<>"']/g, char => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[char]));
  const squash = value => String(value ?? '').replace(/!\[[^\]]*\]\([^)]*\)/g, '[figure]').replace(/\s+/g, ' ').trim();
  const clip = (value, limit) => {
    const text = squash(value);
    return text.length > limit ? text.slice(0, limit - 1).trimEnd() + '…' : text;
  };
  const letter = index => index < 26 ? String.fromCharCode(65 + index) : String(index + 1);
  const typeLabel = type => TYPES.find(row => row[0] === type)?.[1] || 'Other';

  function optionLine(ctx, index) {
    if (!Number.isInteger(index) || index < 0 || !ctx.options?.[index]) return 'none';
    return `options[${index}] (${letter(index)}) "${clip(ctx.options[index], LIMITS.option)}"`;
  }
  // `fields`: {type, note, suggested (original option index), detail}. `withLink` adds the page link to
  // the text itself; the share URL carries it separately, so the shared message leaves it out.
  function compose(ctx, fields, withLink = true) {
    const lines = [`Syllabi Website Question Report: ${typeLabel(fields.type)}`];
    lines.push(`Course: ${ctx.courseCode}`);
    lines.push(`Exam: ${ctx.examTitle} (${ctx.examKey})`);
    lines.push(`Format: ${String(ctx.format).toUpperCase()}`);
    if (ctx.number) lines.push(`Question number: ${ctx.number}`);
    lines.push(`Question ID: ${ctx.id}`);
    lines.push(`File: ${ctx.filePath} [${ctx.index}]`);
    lines.push(`Question: "${clip(ctx.questionText, LIMITS.excerpt)}"`);
    if (ctx.format === 'mcq') {
      lines.push(`Site marks correct: ${optionLine(ctx, ctx.correctIndex)}`);
      if (Number.isInteger(ctx.chosen)) lines.push(`I answered: ${optionLine(ctx, ctx.chosen)}`);
      if (fields.type === 'answer') lines.push(`I think the correct answer is: ${optionLine(ctx, fields.suggested)}`);
    }
    if (fields.type === 'spelling' && fields.detail) lines.push(`What is wrong: ${clip(fields.detail, LIMITS.note)}`);
    if (fields.note) lines.push(`Note: ${clip(fields.note, LIMITS.note)}`);
    if (withLink) lines.push(`Link: ${ctx.link}`);
    lines.push(`Site version: ${ctx.version}`);
    return lines.join('\n').slice(0, LIMITS.message);
  }
  function shareUrl(ctx, text) {
    // Telegram treats a leading "@" as a mention; a space keeps the report text literal.
    const body = text.startsWith('@') ? ' ' + text : text;
    return `https://t.me/share/url?url=${encodeURIComponent(ctx.link)}&text=${encodeURIComponent(body)}`;
  }
  async function copy(text, field) {
    try {
      await navigator.clipboard.writeText(text);
      return true;
    } catch {
      field.focus(); field.select();
      try { return document.execCommand('copy'); } catch { return false; }
    }
  }

  function open(host, ctx) {
    if (host.querySelector('.report-panel')) { host.querySelector('.report-panel').remove(); return; }
    const panel = document.createElement('section');
    panel.className = 'report-panel';
    panel.setAttribute('aria-label', 'Report this question');
    const id = `report-${ctx.id}`;
    const choices = (ctx.options || []).map((_, i) => `<option value="${i}"> ${letter(i)}. ${escape(clip(ctx.options[i], 90))}</option>`).join('');
    panel.innerHTML = `<h3>Report this question</h3>
      <fieldset class="report-types"><legend>What is the problem?</legend>${TYPES.map(([value, label, hint], i) =>
        `<label><input type="radio" name="${id}-type" value="${value}" ${i === 0 ? 'checked' : ''}> <span>${escape(label)}<small>${escape(hint)}</small></span></label>`).join('')}</fieldset>
      <label class="report-field" data-for="answer" hidden><span>Which option do you think is correct?</span><select class="report-suggested"><option value="">Choose an option</option>${choices}</select></label>
      <label class="report-field" data-for="spelling" hidden><span>What is wrong, and where?</span><input class="report-detail" type="text" maxlength="${LIMITS.note}" placeholder="e.g. “recieve” in the third line"></label>
      <label class="report-field"><span>Details (optional)</span><textarea class="report-note" rows="3" maxlength="${LIMITS.note}" placeholder="Anything that helps me fix it"></textarea></label>
      <label class="report-field"><span>Message preview</span><textarea class="report-preview" rows="9" readonly></textarea></label>
      <p class="meta report-help">Opens Telegram so you choose the chat and can edit the message. Nothing is sent from this site.</p>
      <p class="notice report-error" role="alert" hidden></p>
      <div class="card-actions"><a class="button primary report-send" target="_blank" rel="noopener" href="#">Open in Telegram</a><button type="button" class="button quiet report-copy">Copy report</button><button type="button" class="button quiet report-cancel">Cancel</button></div>`;
    host.append(panel);
    const typeInputs = [...panel.querySelectorAll('input[type=radio]')];
    const suggested = panel.querySelector('.report-suggested');
    const detail = panel.querySelector('.report-detail');
    const note = panel.querySelector('.report-note');
    const preview = panel.querySelector('.report-preview');
    const send = panel.querySelector('.report-send');
    const error = panel.querySelector('.report-error');
    const read = () => ({
      type: typeInputs.find(input => input.checked).value,
      suggested: suggested.value === '' ? null : Number(suggested.value),
      detail: detail.value, note: note.value,
    });
    function problem(fields) {
      if (fields.type === 'answer' && ctx.format === 'mcq' && fields.suggested === null) return 'Choose the option you think is correct.';
      if (fields.type === 'spelling' && !fields.detail.trim()) return 'Say what is wrong so it can be found.';
      if (fields.type === 'other' && !fields.note.trim()) return 'Add a short description.';
      return '';
    }
    function update() {
      const fields = read();
      for (const row of panel.querySelectorAll('[data-for]')) {
        row.hidden = row.dataset.for !== fields.type || (row.dataset.for === 'answer' && ctx.format !== 'mcq');
      }
      preview.value = compose(ctx, fields, true);
      send.href = shareUrl(ctx, compose(ctx, fields, false));
      error.hidden = true;
    }
    panel.addEventListener('input', update);
    panel.addEventListener('change', update);
    send.addEventListener('click', event => {
      const message = problem(read());
      if (message) { event.preventDefault(); error.textContent = message; error.hidden = false; }
    });
    panel.querySelector('.report-copy').onclick = async () => {
      const message = problem(read());
      if (message) { error.textContent = message; error.hidden = false; return; }
      const done = await copy(preview.value, preview);
      error.textContent = done ? `Report copied. Paste it into a Telegram message to ${ctx.contact}.` : 'Copy failed. Select the preview text and copy it manually.';
      error.hidden = false;
    };
    panel.querySelector('.report-cancel').onclick = () => panel.remove();
    update();
    panel.querySelector('input[type=radio]').focus();
  }

  window.KfupmReport = {TYPES, compose, shareUrl, open};
})();
