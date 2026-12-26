/**
 * Academy lesson and section pages (academy/<section>/<slug>.html and …/index.html).
 *
 * The pages are plain HTML written by `sparkquill build`; this module adds the
 * interactive parts: Copy, Run and Edit on code blocks, Mark as done (with XP),
 * notes, and done marks on the section index.
 */
import { boot } from '../ui/shell.js';
import { h, mount } from '../ui/dom.js';
import { noteView } from '../ui/notes.js';
import { toast, toastError } from '../ui/fault.js';
import { awardPanel } from '../ui/profile.js';
import { achievementCard, showUnlocked } from '../ui/achievements.js';
import { achievementProgress, achievementState, loadAchievements } from '../core/achievements.js';
import { awardLesson, loadAcademy, loadProfile, saveAcademy } from '../core/storage.js';
import { MAX_NOTE, deleteNote, markDone, progress, saveNote, unmarkDone } from '../core/academy.js';
import { runnerFrame } from '../ui/offline.js';

const ROOT = '../../';
const QUIET_MS = 1500;

boot(({ store, main }) => {
  // On small screens the contents list starts folded, so the lesson comes first.
  const toc = main.querySelector('[data-toc]');
  if (toc && window.matchMedia('(max-width: 56rem)').matches) toc.open = false;
  setUpCodeBlocks(main);
  if (main.querySelector('[data-graph]')) import('../ui/graph.js').then(({ drawGraphs }) => drawGraphs(main), toastError);
  if (main.dataset.page === 'lesson') setUpLesson(store, main);
  else if (main.dataset.page === 'section') setUpSection(store, main);
});

// ------------------------------------------------------------------ code blocks

function setUpCodeBlocks(main) {
  main.addEventListener('click', async (e) => {
    const copy = e.target.closest('[data-copy]');
    if (copy) {
      const block = copy.closest('.code');
      const editor = block.querySelector('.code__editor');
      const text = editor ? editor.value : block.querySelector('pre code').textContent;
      try {
        await navigator.clipboard.writeText(text);
        copy.textContent = 'Copied';
      } catch {
        copy.textContent = 'Select + copy';
      }
      setTimeout(() => {
        copy.textContent = 'Copy';
      }, 1500);
      return;
    }
    const edit = e.target.closest('[data-edit]');
    if (edit) toggleEditor(edit.closest('.code'), edit);
    const run = e.target.closest('[data-run-btn]');
    if (run) runBlock(run.closest('.code'));
  });
  for (const btn of main.querySelectorAll('[data-run-btn], [data-edit]')) btn.hidden = false;
}

function toggleEditor(block, button) {
  const pre = block.querySelector('pre');
  const existing = block.querySelector('.code__editor');
  if (existing) {
    existing.remove();
    pre.hidden = false;
    button.textContent = 'Edit';
    return;
  }
  const source = pre.querySelector('code').textContent;
  const editor = h('textarea', {
    class: 'code__editor',
    spellcheck: 'false',
    autocomplete: 'off',
    'aria-label': 'Edit the example, then press Run',
    rows: String(Math.min(30, source.split('\n').length + 1)),
  });
  editor.value = source;
  editor.addEventListener('keydown', (ev) => {
    if (ev.key === 'Enter' && (ev.metaKey || ev.ctrlKey)) {
      ev.preventDefault();
      runBlock(block);
    }
  });
  pre.hidden = true;
  pre.after(editor);
  button.textContent = 'Reset';
  editor.focus();
}

let nextRun = 1;

const PHONE_WIDTH = 390;

/** The line above a preview: a phone-sized view, and the whole screen where the browser allows it (iPhones don't). */
function previewBar(wrap, frame) {
  const phone = h('button', { class: 'btn btn--ghost btn--small', type: 'button', 'aria-pressed': 'false' }, 'Phone width');
  phone.addEventListener('click', () => {
    const on = phone.getAttribute('aria-pressed') !== 'true';
    phone.setAttribute('aria-pressed', String(on));
    wrap.style.width = on ? `${PHONE_WIDTH}px` : '';
  });
  const full = h('button', { class: 'btn btn--ghost btn--small', type: 'button' }, 'Full screen');
  full.addEventListener('click', async () => {
    try {
      await wrap.requestFullscreen();
      frame.focus();
    } catch {
      toast('This browser refused to show the preview on the full screen.', 'error');
    }
  });
  return h('div', { class: 'run-output__bar' }, h('p', { class: 'run-output__label' }, 'Preview'), phone, document.fullscreenEnabled ? full : null);
}

function runBlock(block) {
  const kind = block.dataset.run === 'html' ? 'html' : 'js';
  const editor = block.querySelector('.code__editor');
  const code = editor ? editor.value : block.querySelector('pre code').textContent;
  const out = block.querySelector('.run-output');
  const id = nextRun++;
  const log = h('div', { class: 'run-output__log', role: 'log', 'aria-label': 'Console output' });
  const frame = h('iframe', {
    class: kind === 'html' ? 'run-output__preview' : 'run-output__hidden',
    title: kind === 'html' ? 'Preview of the example' : 'Runs the example',
    ...runnerFrame(ROOT),
    tabindex: kind === 'html' ? null : '-1',
    'aria-hidden': kind === 'html' ? null : 'true',
  });
  if (kind === 'html') {
    const wrap = h('div', { class: 'run-output__wrap', title: 'Drag the bottom-right corner to change the preview width' }, frame);
    mount(out, previewBar(wrap, frame), wrap, h('p', { class: 'run-output__label' }, 'Console'), log);
  } else {
    mount(out, frame, log);
  }
  out.hidden = false;

  let lines = 0;
  const line = (text, cls) => {
    lines += 1;
    log.append(h('div', { class: ['run-output__line', cls] }, text));
  };
  const onMessage = (e) => {
    if (e.source !== frame.contentWindow || !e.data || typeof e.data !== 'object') return;
    const data = e.data;
    if (data.sq === 'ready') {
      frame.contentWindow.postMessage({ sq: 'run', id, kind, code }, '*');
    } else if (data.id !== id) {
      return;
    } else if (data.sq === 'out') {
      line(String(data.text), `run-output__line--${data.level}`);
    } else if (data.sq === 'height' && kind === 'html') {
      frame.style.setProperty('height', `${Math.min(Math.max(Number(data.height) || 0, 80), 640)}px`);
    }
  };
  window.addEventListener('message', onMessage);
  // Stop listening when this output is replaced by the next run.
  const watcher = new MutationObserver(() => {
    if (!frame.isConnected) {
      window.removeEventListener('message', onMessage);
      watcher.disconnect();
    }
  });
  watcher.observe(out, { childList: true });
  setTimeout(() => {
    if (frame.isConnected && !lines && kind === 'js') line('(ran, no console output)', 'run-output__line--muted');
    if (frame.isConnected && !lines && kind === 'html') log.append(h('div', { class: 'run-output__line run-output__line--muted' }, '(no console output)'));
  }, QUIET_MS);
}

// ------------------------------------------------------------------ lesson page

function setUpLesson(store, main) {
  const key = main.dataset.key;
  const outline = main.dataset.outline === 'true';
  const box = main.querySelector('[data-progress]');
  const notesBox = main.querySelector('[data-notes]');
  let state = loadAcademy(store);

  const save = (next) => {
    saveAcademy(store, next);
    state = next;
  };

  const achievementSlot = h('div', { 'aria-live': 'polite' });
  const renderProgress = (award = null) => {
    const doneAt = state.done[key];
    if (outline) {
      mount(box, h('p', { class: 'muted' }, 'Outline lessons can be marked done once they are written.'));
    } else {
      const button = h(
        'button',
        { class: ['btn', doneAt ? 'btn--ghost' : 'btn--primary'], type: 'button', 'aria-pressed': doneAt ? 'true' : 'false' },
        doneAt ? 'Done ✓ (undo)' : 'Mark as done',
      );
      button.addEventListener('click', () => {
        try {
          if (state.done[key]) {
            save(unmarkDone(state, key));
            renderProgress();
            return;
          }
          save(markDone(state, key));
          const earned = awardLesson(store, key);
          if (earned.xp) toast(`LESSON COMPLETE: +${earned.xp} XP`, 'success');
          else toast('Marked done. You already earned XP for this lesson.', 'info');
          renderProgress(earned.xp ? earned : null);
        } catch (err) {
          toastError(err);
        }
      });
      mount(
        box,
        h(
          'div',
          { class: 'course__done' },
          button,
          h('span', { class: 'muted', role: 'status' }, doneAt ? `Done on ${new Date(doneAt).toLocaleDateString()}` : 'Earn 10 XP the first time.'),
        ),
        award ? awardPanel(award) : null,
        achievementSlot,
      );
      if (award) showUnlocked(achievementSlot, store, { base: ROOT });
      button.focus({ preventScroll: true });
    }
    box.hidden = false;
  };

  const renderNotes = () => {
    const list = state.notes[key] || [];
    const field = h('textarea', {
      id: 'note-text',
      class: 'notes__input',
      rows: '5',
      maxlength: String(MAX_NOTE),
      placeholder: 'Write a note: an answer in your own words, a bug you hit, a question…',
      'aria-describedby': 'note-help',
    });
    const status = h('span', { class: 'muted', 'aria-live': 'polite' });
    const preview = h('div', { id: 'note-preview', class: 'notes__preview', hidden: true, 'aria-live': 'polite' });
    const previewBtn = h(
      'button',
      {
        class: 'btn btn--ghost btn--small',
        type: 'button',
        'aria-controls': 'note-preview',
        'aria-pressed': 'false',
        onclick: () => {
          const on = preview.hidden;
          preview.hidden = !on;
          field.hidden = on;
          previewBtn.setAttribute('aria-pressed', String(on));
          previewBtn.textContent = on ? 'Write' : 'Preview';
          if (on) mount(preview, field.value.trim() ? noteView(field.value) : h('p', { class: 'empty' }, 'Nothing to preview yet.'));
          else field.focus();
        },
      },
      'Preview',
    );
    let editing = null;
    const form = h(
      'form',
      {
        class: 'notes__form',
        onsubmit: (e) => {
          e.preventDefault();
          try {
            const next = saveNote(state, key, field.value, editing ? { id: editing } : undefined);
            save(next);
            toast(editing ? 'Note updated.' : 'Note saved.', 'success', { timeout: 2500 });
            renderNotes();
            notesBox.querySelector('#note-text').focus();
          } catch (err) {
            toastError(err);
          }
        },
      },
      h('label', { class: 'field__label', for: 'note-text' }, 'New note'),
      field,
      preview,
      h(
        'p',
        { id: 'note-help', class: 'notes__help muted' },
        'Markdown works: **bold**, *italic*, `code`, ``` for a code block, - lists, 1. lists, > quotes, # headings and [links](https://example.com).',
      ),
      h('div', { class: 'actions' }, h('button', { class: 'btn btn--small', type: 'submit' }, 'Save note'), previewBtn, status),
    );
    field.addEventListener('input', () => {
      status.textContent = field.value.length > MAX_NOTE * 0.9 ? `${field.value.length}/${MAX_NOTE}` : '';
    });
    const items = list
      .slice()
      .sort((a, b) => b.at.localeCompare(a.at))
      .map((note) =>
        h(
          'li',
          { class: 'notes__item' },
          noteView(note.text),
          h(
            'div',
            { class: 'notes__meta' },
            h('time', { datetime: note.at, class: 'muted' }, new Date(note.at).toLocaleString()),
            h(
              'button',
              {
                class: 'btn btn--ghost btn--small',
                type: 'button',
                onclick: () => {
                  editing = note.id;
                  if (!preview.hidden) previewBtn.click();
                  field.value = note.text;
                  form.querySelector('.field__label').textContent = 'Edit note';
                  field.focus();
                },
              },
              'Edit',
            ),
            h(
              'button',
              {
                class: 'btn btn--danger btn--small',
                type: 'button',
                onclick: () => {
                  save(deleteNote(state, key, note.id));
                  toast('Note deleted.', 'info', { timeout: 2500 });
                  renderNotes();
                },
              },
              'Delete',
            ),
          ),
        ),
      );
    const title = notesBox.querySelector('.notes__title');
    mount(notesBox, title, items.length ? h('ul', { class: 'notes__list' }, items) : null, form);
    notesBox.hidden = false;
  };

  renderProgress();
  renderNotes();
}

// ------------------------------------------------------------------ section index

/** The achievements of this track, below its lessons. */
async function showAchievements(store, main) {
  const id = main.dataset.section;
  const index = await loadAchievements({ base: ROOT });
  const list = achievementProgress(index, achievementState(store), loadProfile(store).achievements).filter((a) => a.set.id === id);
  if (!list.length) return;
  main.append(
    h(
      'section',
      { class: 'achievement-group' },
      h('h2', { class: 'section-title' }, `Achievements: ${list.filter((a) => a.day).length} of ${list.length}`),
      h(
        'ul',
        { class: 'achievements' },
        list.map((a) => achievementCard(a, { base: ROOT })),
      ),
    ),
  );
}

function setUpSection(store, main) {
  showAchievements(store, main).catch(toastError);
  const state = loadAcademy(store);
  const entries = [];
  for (const li of main.querySelectorAll('.lesson-list__item[data-key]')) {
    const key = li.dataset.key;
    const outline = Boolean(li.querySelector('.tag--outline'));
    entries.push({ key, outline });
    if (state.done[key]) {
      li.classList.add('is-done');
      li.querySelector('[data-done-mark]').hidden = false;
    }
  }
  const meter = main.querySelector('[data-track-meter]');
  if (!meter) return;
  const p = progress(entries, state);
  meter.querySelector('.meter__fill').style.setProperty('width', `${p.percent}%`);
  meter.querySelector('.meter').setAttribute('role', 'progressbar');
  meter.querySelector('.meter').setAttribute('aria-label', 'Lessons done');
  meter.querySelector('.meter').setAttribute('aria-valuenow', String(p.percent));
  meter.querySelector('.track__meter-label').textContent = `${p.done} of ${p.total} done`;
  meter.hidden = false;
}
