/*
 * The in-page half of the site editor (tools/edit_site.py).
 *
 * The server puts an HTML comment, <!--ed:N:HASH--> in front of every run of
 * text it can trace to a place in the page file. This script pairs each
 * comment with the text node after it, and in edit mode turns a clicked text
 * node into an editable field. Save posts {run number, old text, new text};
 * the server changes only those characters in the file.
 *
 * Text with no comment was put on the page by a script or comes from another
 * site, so there is nothing in the file to edit. Text whose hash no longer
 * matches was changed by a script after the page loaded, and is treated the
 * same way.
 *
 * A comment that ends in :L<n> marks text one of the repo's tools writes,
 * such as a count or a generated list. Clicking it shows the reason, which
 * is entry n of the data-locks list on this script's tag, and no field.
 *
 * The server writes this script's tag into each page, and data- attributes
 * on the tag carry what the script needs. Among them are the page's path, a
 * hash of the file as it was served (a save is refused when the file has
 * changed since), the token every request must carry, and the reason when
 * the whole page is read-only.
 *
 * The page's own DOM is left alone until a run is clicked: every control
 * lives in one host element with a shadow root (a subtree with its own
 * styles), so the site's CSS cannot reach the editor and the editor's cannot
 * reach the site.
 */
(() => {
  'use strict';

  const cfg = document.currentScript.dataset;
  const LOCKS = JSON.parse(cfg.locks || '[]');
  const MARK = /^ed:(\d+):([0-9a-f]{8})(?::L(\d+))?$/;
  const WS = /[ \t\n\r\f]+/g;
  const MODE_KEY = 'csoh-editor-mode';
  const SCROLL_KEY = 'csoh-editor-scroll';
  const TOAST_KEY = 'csoh-editor-toast';
  const NOT_IN_FILE = 'This text is added by a script or comes from another site, so there is nothing in the page file to edit.';

  // ---- hashing (the same function as srcmap.text_hash) --------------------

  function hash(text) {
    const t = text.replace(WS, ' ').replace(/^ | $/g, '');
    let h = 0x811c9dc5;
    for (let i = 0; i < t.length; i++) h = Math.imul(h ^ t.charCodeAt(i), 0x01000193) >>> 0;
    return h.toString(16).padStart(8, '0');
  }

  // ---- runs ---------------------------------------------------------------

  const runs = [];
  const byNode = new WeakMap();   // text node -> run
  const byField = new WeakMap();  // <ed-t> -> run

  function collect() {
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_COMMENT);
    let c;
    while ((c = walker.nextNode())) {
      const m = MARK.exec(c.data);
      const node = c.nextSibling;
      if (!m || !node || node.nodeType !== Node.TEXT_NODE || hash(node.data) !== m[2]) continue;
      const run = {
        n: Number(m[1]), hash: m[2], node, orig: node.data, field: null, parts: null,
        lock: m[3] === undefined ? null : (LOCKS[Number(m[3])] || 'This text is written by a tool.'),
      };
      runs.push(run);
      byNode.set(node, run);
    }
  }

  // A run's text is split into the whitespace at each edge, which stays in the
  // page where it was, and the core between, which is what the field holds.
  // Outside a <pre>, the core is shown with each whitespace sequence as one
  // space, the way the browser renders it; `starts` and `ends` say where each
  // shown character sits in the original, so an edit can be put back without
  // touching the line breaks and indentation around it.
  function prepare(run) {
    const raw = run.orig;
    const lead = /^[ \t\n\r\f]*/.exec(raw)[0];
    const trail = raw.length > lead.length ? /[ \t\n\r\f]*$/.exec(raw)[0] : '';
    const core = raw.slice(lead.length, raw.length - trail.length);
    const pre = /^(pre|break-spaces)/.test(getComputedStyle(run.node.parentElement).whiteSpace);
    let shown = '';
    const starts = [];
    const ends = [];
    if (pre) {
      shown = core;
    } else {
      let i = 0;
      while (i < core.length) {
        const start = i;
        if (/[ \t\n\r\f]/.test(core[i])) {
          while (i < core.length && /[ \t\n\r\f]/.test(core[i])) i++;
          shown += ' ';
        } else {
          shown += core[i++];
        }
        starts.push(start);
        ends.push(i);
      }
    }
    return {lead, trail, core, pre, shown, starts, ends};
  }

  function typed(run) {
    const text = run.field.textContent;
    return run.parts.pre ? text : text.replace(WS, ' ');
  }

  // The run's full text after the edit, with everything outside the change as it was in the page.
  function newText(run) {
    const {lead, trail, core, pre, shown, starts, ends} = run.parts;
    const now = typed(run);
    if (pre) return lead + now + trail;
    const limit = Math.min(shown.length, now.length);
    let p = 0;
    while (p < limit && shown[p] === now[p]) p++;
    let s = 0;
    while (s < limit - p && shown[shown.length - 1 - s] === now[now.length - 1 - s]) s++;
    const from = p === 0 ? 0 : ends[p - 1];
    const to = s === 0 ? core.length : starts[shown.length - s];
    return lead + core.slice(0, from) + now.slice(p, now.length - s) + core.slice(to) + trail;
  }

  const isChanged = (run) => Boolean(run.field) && typed(run) !== run.parts.shown;
  const isEmpty = (run) => Boolean(run.field) && typed(run).replace(WS, '') === '';
  const hasDash = (run) => Boolean(run.field) && /[\u2014\u2013]/.test(typed(run));
  const changedRuns = () => runs.filter(isChanged);
  const pending = () => changedRuns().map((run) => ({n: run.n, old: run.orig, new: newText(run)}));

  // ---- fields -------------------------------------------------------------

  const plainOnly = (() => {
    const probe = document.createElement('div');
    probe.setAttribute('contenteditable', 'plaintext-only');
    return probe.contentEditable === 'plaintext-only';
  })();

  function openField(run, rawOffset) {
    run.parts = prepare(run);
    const {lead, trail, shown, ends} = run.parts;
    const field = document.createElement('ed-t');
    field.setAttribute('contenteditable', plainOnly ? 'plaintext-only' : 'true');
    field.spellcheck = true;
    field.textContent = shown;
    const pieces = [];
    if (lead) pieces.push(document.createTextNode(lead));
    pieces.push(field);
    if (trail) pieces.push(document.createTextNode(trail));
    run.node.replaceWith(...pieces);
    run.pieces = pieces;
    run.field = field;
    byField.set(field, run);

    field.addEventListener('input', () => { markField(run); renderBar(); });
    field.addEventListener('blur', () => { if (run.field && !isChanged(run)) closeField(run); renderBar(); });
    field.addEventListener('keydown', (e) => onFieldKey(e, run));
    for (const type of ['keyup', 'keypress']) field.addEventListener(type, (e) => e.stopPropagation());
    field.addEventListener('paste', (e) => {
      e.preventDefault();
      let text = (e.clipboardData || window.clipboardData).getData('text/plain');
      if (!run.parts.pre) text = text.replace(/\s*[\r\n]+\s*/g, ' ');
      document.execCommand('insertText', false, text);
    });
    field.addEventListener('drop', (e) => e.preventDefault());
    field.addEventListener('beforeinput', (e) => {
      const breaks = e.inputType === 'insertParagraph' || e.inputType === 'insertLineBreak';
      if ((breaks && !(run.parts.pre && plainOnly)) || e.inputType.startsWith('format')) e.preventDefault();
    });

    field.focus();
    // Put the caret where the click landed. The offset is into the original
    // text; move it past the leading edge and onto the shown characters.
    let at = shown.length;
    const inCore = rawOffset - lead.length;
    if (run.parts.pre) at = Math.max(0, Math.min(shown.length, inCore));
    else for (let i = 0; i < ends.length; i++) if (ends[i] > inCore) { at = i; break; }
    const text = field.firstChild;
    if (text) {
      const range = document.createRange();
      range.setStart(text, Math.min(at, text.length));
      range.collapse(true);
      const sel = getSelection();
      sel.removeAllRanges();
      sel.addRange(range);
    }
    renderBar();
  }

  function closeField(run) {
    const node = document.createTextNode(run.orig);
    run.pieces[0].before(node);
    for (const piece of run.pieces) piece.remove();
    run.node = node;
    run.field = run.parts = run.pieces = null;
    byNode.set(node, run);
  }

  function markField(run) {
    run.field.classList.toggle('changed', isChanged(run));
    run.field.classList.toggle('warn', hasDash(run) || isEmpty(run));
  }

  function onFieldKey(e, run) {
    e.stopPropagation();  // the site's own keyboard shortcuts must not fire while typing
    if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 's') {
      e.preventDefault();
      save();
    } else if (e.key === 'Escape') {
      e.preventDefault();
      closeField(run);
      renderBar();
    } else if (e.key === 'Enter' && !(run.parts.pre && plainOnly)) {
      e.preventDefault();
      run.field.blur();
    }
  }

  // ---- the editor's own controls -----------------------------------------

  const host = document.createElement('div');
  host.id = 'csoh-editor-host';
  const root = host.attachShadow({mode: 'open'});
  root.innerHTML = `
    <link rel="stylesheet" href="/__edit__/editor.css">
    <div class="boxes"></div>
    <div class="tip" hidden></div>
    <div class="toast" role="status" hidden></div>
    <div class="panel" hidden>
      <div class="panel-head"><strong>Changes</strong><button class="close" aria-label="Close">Close</button></div>
      <div class="panel-body"></div>
    </div>
    <div class="bar" hidden>
      <span class="hint">Click text to edit. Cmd-click to use a link or button.</span>
      <span class="msg"></span>
      <span class="count"></span>
      <button class="discard">Discard</button>
      <button class="save">Save</button>
      <button class="changes">Changes</button>
    </div>
    <button class="toggle" aria-pressed="false">Edit</button>`;
  const $ = (sel) => root.querySelector(sel);

  // The only rules the editor adds to the page itself: how a field looks.
  const pageStyle = document.createElement('style');
  pageStyle.textContent = `
    ed-t { outline: 2px solid #2563eb; outline-offset: 2px; border-radius: 2px; white-space: pre-wrap; cursor: text; }
    ed-t.changed { background: rgba(250, 204, 21, 0.35); outline-color: #ca8a04; }
    ed-t.warn { outline-color: #dc2626; }
    html.csoh-editing body::after { content: ""; display: block; height: 72px; }`;

  let mode = false;
  let saving = false;
  let lastToast = '';
  let toastTimer = 0;
  let savedPages = 0;

  function toast(message, ms = 7000) {
    lastToast = message;
    const el = $('.toast');
    el.textContent = message;
    el.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { el.hidden = true; }, ms);
  }

  function renderBar() {
    const changed = changedRuns();
    const empty = changed.some(isEmpty);
    const dash = changed.some(hasDash);
    $('.toggle').textContent = mode ? 'Done' : 'Edit';
    $('.toggle').setAttribute('aria-pressed', String(mode));
    $('.bar').hidden = !mode;
    $('.count').textContent = changed.length ? `${changed.length} unsaved` : '';
    $('.msg').textContent = cfg.readonly ? cfg.readonly
      : empty ? 'Text cannot be emptied here.'
      : dash ? 'The site style does not use em or en dashes.' : '';
    $('.save').disabled = !changed.length || empty || saving;
    $('.discard').disabled = !changed.length;
    $('.changes').textContent = savedPages ? `Changes (${savedPages})` : 'Changes';
    document.documentElement.classList.toggle('csoh-editing', mode);
  }

  function setMode(on) {
    if (!on && changedRuns().length) {
      toast(`Save or discard your ${changedRuns().length} unsaved change(s) first.`);
      return;
    }
    mode = on;
    sessionStorage.setItem(MODE_KEY, on ? '1' : '');
    if (!on) {
      clearBoxes();
      for (const run of runs) if (run.field) closeField(run);
      $('.panel').hidden = true;
    }
    renderBar();
  }

  function discard() {
    for (const run of changedRuns()) closeField(run);
    renderBar();
  }

  // ---- finding the text under the pointer ---------------------------------

  function textAt(x, y) {
    let node = null;
    let offset = 0;
    if (document.caretPositionFromPoint) {
      const pos = document.caretPositionFromPoint(x, y);
      if (pos) { node = pos.offsetNode; offset = pos.offset; }
    } else if (document.caretRangeFromPoint) {
      const range = document.caretRangeFromPoint(x, y);
      if (range) { node = range.startContainer; offset = range.startOffset; }
    }
    if (!node || node.nodeType !== Node.TEXT_NODE || !/[^ \t\n\r\f]/.test(node.data)) return null;
    const range = document.createRange();
    range.selectNodeContents(node);
    const rects = [...range.getClientRects()].filter((r) => r.width > 0 && r.height > 0);
    // The caret lookup returns the nearest text even when the pointer is beside it.
    if (!rects.some((r) => x >= r.left - 2 && x <= r.right + 2 && y >= r.top - 2 && y <= r.bottom + 2)) return null;
    return {node, offset, rects};
  }

  const inEditor = (e) => e.composedPath().includes(host);

  function clearBoxes() {
    $('.boxes').replaceChildren();
    $('.tip').hidden = true;
  }

  let moveQueued = false;
  function onMove(e) {
    if (!mode || moveQueued) return;
    moveQueued = true;
    requestAnimationFrame(() => {
      moveQueued = false;
      clearBoxes();
      if (!mode || inEditor(e)) return;
      const hit = textAt(e.clientX, e.clientY);
      const run = hit && byNode.get(hit.node);
      if (!run) return;
      for (const r of hit.rects.slice(0, 40)) {
        const box = document.createElement('div');
        box.className = run.lock ? 'box locked' : 'box';
        Object.assign(box.style, {left: `${r.left - 2}px`, top: `${r.top - 1}px`, width: `${r.width + 4}px`, height: `${r.height + 2}px`});
        $('.boxes').append(box);
      }
      if (run.lock) {
        const tip = $('.tip');
        tip.textContent = `Locked. ${run.lock}`;
        tip.hidden = false;
        tip.style.left = `${Math.min(e.clientX + 12, innerWidth - 340)}px`;
        tip.style.top = `${Math.min(e.clientY + 16, innerHeight - 90)}px`;
      }
    });
  }

  function onClick(e) {
    if (!mode || inEditor(e)) return;
    if (e.metaKey || e.ctrlKey) return;  // the page's own behaviour: open the link, toggle the details
    e.preventDefault();
    e.stopPropagation();
    if (e.target instanceof Element && e.target.closest('ed-t')) return;
    const hit = textAt(e.clientX, e.clientY);
    if (!hit) return;
    const run = byNode.get(hit.node);
    if (cfg.readonly) return toast(cfg.readonly);
    if (!run || hash(run.node.data) !== run.hash) return toast(NOT_IN_FILE);
    if (run.lock) return toast(`Locked. ${run.lock}`);
    clearBoxes();
    openField(run, hit.offset);
  }

  // ---- talking to the server ----------------------------------------------

  async function api(name, body) {
    const headers = {'X-Site-Editor-Token': cfg.token};
    if (body) headers['Content-Type'] = 'application/json';
    try {
      const res = await fetch(`/__edit__/api/${name}`, {method: body ? 'POST' : 'GET', headers, body: body ? JSON.stringify(body) : undefined});
      let data = {};
      try { data = await res.json(); } catch { /* an empty or non-JSON reply still has a status */ }
      return {...data, ok: res.ok, status: res.status};
    } catch {
      return {ok: false, status: 0, error: 'The editor is not running. Start it again with: python3 tools/edit_site.py'};
    }
  }

  async function save() {
    const edits = pending();
    if (!edits.length || saving || changedRuns().some(isEmpty)) return;
    saving = true;
    renderBar();
    const res = await api('save', {page: cfg.page, sha: cfg.sha, edits});
    if (!res.ok) {
      saving = false;
      renderBar();
      return toast(res.error || 'The save failed.', 15000);
    }
    sessionStorage.setItem(SCROLL_KEY, String(scrollY));
    sessionStorage.setItem(TOAST_KEY, `Saved ${edits.length} change${edits.length === 1 ? '' : 's'}. Checks are running.`);
    location.reload();
  }

  // ---- the Changes panel --------------------------------------------------

  let pollTimer = 0;
  let pushResult = null;   // {text, url} or {text, gates}
  let pushing = false;
  let lastState = null;    // the server's latest answer
  let drawn = '';          // what the panel was last built from

  // The panel is rebuilt only when what it shows has changed. Rebuilding on
  // every poll would replace the buttons under the pointer, which drops a
  // click that is in progress and closes an opened Output section.
  function drawPanel() {
    if (!lastState || $('.panel').hidden) return;
    const key = JSON.stringify([lastState, pushResult, pushing]);
    if (key === drawn) return;
    drawn = key;
    renderPanel(lastState);
  }

  function el(tag, cls, text) {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function button(label, cls, onClickFn) {
    const b = el('button', cls, label);
    b.addEventListener('click', onClickFn);
    return b;
  }

  async function act(name, body, done) {
    const res = await api(name, body);
    if (!res.ok) toast(res.error || 'That did not work.', 15000);
    else if (done) done(res);
    refresh();
    return res;
  }

  function renderPanel(state) {
    const body = $('.panel-body');
    body.replaceChildren();

    body.append(el('h3', '', 'Saved on this Mac'));
    if (!state.changes.length) body.append(el('p', 'muted', state.unpushed ? `Nothing new since the last commit. ${state.unpushed} local commit(s) not pushed yet.` : 'Nothing saved yet.'));
    for (const change of state.changes) {
      const item = el('div', 'change');
      const head = el('div', 'change-head');
      const name = el(change.is_page ? 'a' : 'span', '', change.page);
      if (change.is_page) name.href = `/${change.page}`;
      head.append(name, button(change.is_page ? 'Discard page' : 'Discard file', 'small', () => {
        if (confirm(`Discard every saved change to ${change.page}? This cannot be undone.`)) {
          act('discard', {page: change.page}, () => { if (change.page === cfg.page) location.reload(); });
        }
      }));
      item.append(head);
      for (const pair of change.pairs) {
        item.append(el('div', 'before', pair.before), el('div', 'after', pair.after));
      }
      if (!change.is_page) item.append(el('p', 'muted', `${change.lines} line(s) changed. This is not a page: a fixer or another program changed it.`));
      else if (!change.pairs.length) item.append(el('p', 'muted', `${change.lines} line(s) changed, with no change to visible text (a fixer's update, or data search engines read).`));
      body.append(item);
    }

    body.append(el('h3', '', 'Checks'));
    const results = state.gates.results || [];
    const mine = results.filter((g) => !g.ok && !g.warn_only && !g.was_failing);
    const warnings = results.filter((g) => !g.ok && g.warn_only && !g.was_failing);
    const old = results.filter((g) => !g.ok && g.was_failing);
    if (state.gates.status !== 'done') body.append(el('p', 'muted', 'Checking...'));
    else if (!mine.length && !warnings.length) body.append(el('p', 'good', 'All checks pass.'));
    const listGates = (title, gates, cls) => {
      if (!gates.length) return;
      body.append(el('p', cls, title));
      for (const g of gates) {
        const item = el('div', 'gate');
        item.append(el('strong', '', g.label), el('p', '', g.help));
        if (g.fixable && cls === 'bad') {
          item.append(button('Run fixer', 'small', (e) => { e.target.disabled = true; act('fix', {gate: g.id}, () => { if (!changedRuns().length) location.reload(); }); }));
        }
        const details = el('details');
        details.append(el('summary', '', 'Output'), el('pre', '', g.output));
        item.append(details);
        body.append(item);
      }
    };
    listGates('These checks fail with your edits:', mine, 'bad');
    listGates('Worth knowing:', warnings, 'warn');
    listGates('Already failing before your edits:', old, 'muted');

    const actions = el('div', 'actions');
    const undo = button('Undo last save', '', () => act('undo', {}, (res) => { if (res.page === cfg.page) location.reload(); }));
    undo.disabled = !state.can_undo;
    const push = button(pushing ? 'Pushing...' : 'Push: open a pull request', 'push primary', () => doPush(false));
    push.disabled = pushing || !state.can_push || (!state.changes.length && !state.unpushed);
    actions.append(undo, push);
    body.append(actions);
    if (!state.can_push) body.append(el('p', 'muted', 'Push is off because the editor was started with --here.'));

    if (pushResult) {
      const box = el('div', pushResult.url ? 'result good' : 'result bad');
      box.append(el('p', '', pushResult.text));
      if (pushResult.url) {
        const link = el('a', '', pushResult.url);
        link.href = pushResult.url;
        link.target = '_blank';
        link.rel = 'noopener';
        box.append(link);
      }
      if (pushResult.gates && pushResult.forceable !== false && !pushing) box.append(button('Open the pull request anyway', 'small', () => doPush(true)));
      body.append(box);
    }
  }

  async function doPush(force) {
    if (pushing) return;
    pushing = true;
    pushResult = {text: 'Running the checks, then pushing. This takes a few seconds...'};
    drawPanel();   // at once, from what is already known: progress must not wait on another request
    const res = await api('push', {force});
    pushing = false;
    if (res.ok) pushResult = {text: res.created ? 'Pull request opened:' : 'Added to the open pull request:', url: res.url};
    else pushResult = {text: res.error || `Push failed (the editor answered ${res.status}). The terminal says why.`, gates: res.gates, forceable: res.forceable};
    drawPanel();
    refresh();
  }

  async function refresh() {
    const state = await api('state');
    if (!state.ok) return;
    lastState = state;
    savedPages = state.changes.length;
    renderBar();
    drawPanel();
    clearTimeout(pollTimer);
    if (!$('.panel').hidden || state.gates.status !== 'done') pollTimer = setTimeout(refresh, 1500);
  }

  // ---- start --------------------------------------------------------------

  collect();
  document.head.append(pageStyle);
  document.documentElement.append(host);

  $('.toggle').addEventListener('click', () => setMode(!mode));
  $('.save').addEventListener('click', save);
  $('.discard').addEventListener('click', discard);
  $('.changes').addEventListener('click', () => { $('.panel').hidden = !$('.panel').hidden; refresh(); });
  $('.close').addEventListener('click', () => { $('.panel').hidden = true; });

  document.addEventListener('click', onClick, true);
  document.addEventListener('mousemove', onMove, {passive: true});
  document.addEventListener('scroll', clearBoxes, {passive: true, capture: true});
  document.addEventListener('keydown', (e) => {
    if (mode && (e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 's') {
      e.preventDefault();
      save();
    }
  });
  window.addEventListener('beforeunload', (e) => {
    if (!saving && changedRuns().length) {
      e.preventDefault();
      e.returnValue = '';
    }
  });

  mode = sessionStorage.getItem(MODE_KEY) === '1';
  const scroll = sessionStorage.getItem(SCROLL_KEY);
  if (scroll !== null) {
    sessionStorage.removeItem(SCROLL_KEY);
    scrollTo(0, Number(scroll));
  }
  const note = sessionStorage.getItem(TOAST_KEY);
  if (note) {
    sessionStorage.removeItem(TOAST_KEY);
    toast(note);
  }
  renderBar();
  refresh();

  window.__csohEditor = {
    ready: true, runs, hash, pending, setMode, save,
    get lastToast() { return lastToast; },
  };
})();
