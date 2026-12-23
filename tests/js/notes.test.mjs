/** Markdown notes (core/notemd.js), the notes Markdown export, and backups (core/backup.js). */
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { inlineText, parseInline, parseNote, safeHref } from '../../web/assets/js/core/notemd.js';
import { BACKUP_SCHEMA, checkBackup, exportBackup, mergeBackup } from '../../web/assets/js/core/backup.js';
import { EXPORT_SCHEMA, newAcademyState, notesMarkdown, saveNote, markDone } from '../../web/assets/js/core/academy.js';
import { newProfile, normaliseProfile } from '../../web/assets/js/core/gamify.js';
import { ErrorCode, ImportExportError } from '../../web/assets/js/core/errors.js';

const AT = '2026-12-22T09:30:00.000Z';
const KEY = 'sentinel/s02-parsing-log-lines';

test('inline Markdown: code, bold, italic, links', () => {
  assert.deepEqual(parseInline('use `a*b*c` **now**'), [
    { t: 'text', text: 'use ' },
    { t: 'code', text: 'a*b*c' },
    { t: 'text', text: ' ' },
    { t: 'strong', children: [{ t: 'text', text: 'now' }] },
  ]);
  assert.deepEqual(parseInline('*it* and _it_ but snake_case_name and 2 * 3'), [
    { t: 'em', children: [{ t: 'text', text: 'it' }] },
    { t: 'text', text: ' and ' },
    { t: 'em', children: [{ t: 'text', text: 'it' }] },
    { t: 'text', text: ' but snake_case_name and 2 * 3' },
  ]);
  assert.deepEqual(parseInline('[docs](https://learn.microsoft.com/dotnet)'), [
    { t: 'link', href: 'https://learn.microsoft.com/dotnet', children: [{ t: 'text', text: 'docs' }] },
  ]);
  assert.equal(inlineText(parseInline('see https://example.com/a_b.')), 'see https://example.com/a_b.');
  assert.equal(parseInline('see https://example.com/a_b.')[1].href, 'https://example.com/a_b');
  assert.deepEqual(parseInline('\\*not italic\\*'), [{ t: 'text', text: '*not italic*' }]);
});

test('unsafe links stay text, and nothing becomes HTML', () => {
  for (const bad of ['javascript:alert(1)', 'data:text/html,x', '//evil.example', 'vbscript:x', 'https://a b']) assert.equal(safeHref(bad), false, bad);
  assert.deepEqual(parseInline('[click](javascript:alert(1))'), [
    { t: 'text', text: 'click' },
    { t: 'text', text: ')' },
  ]);
  const blocks = parseNote('<img src=x onerror=alert(1)> <b>hi</b>');
  assert.deepEqual(blocks, [{ type: 'p', inline: [{ t: 'text', text: '<img src=x onerror=alert(1)> <b>hi</b>' }] }]);
});

test('blocks: headings, lists, quotes, fenced code and line breaks', () => {
  const blocks = parseNote(
    [
      '# Why TryParse',
      '',
      'line one',
      'line two',
      '',
      '- a',
      '- **b**',
      '  more of b',
      '',
      '3. third',
      '4. fourth',
      '',
      '> quoted',
      '> again',
      '',
      '```csharp',
      'if (x) { }',
      '',
      '**not bold**',
      '```',
      'after',
    ].join('\n'),
  );
  assert.deepEqual(
    blocks.map((b) => b.type),
    ['h', 'p', 'ul', 'ol', 'quote', 'code', 'p'],
  );
  assert.equal(blocks[0].level, 1);
  assert.deepEqual(blocks[1].inline, [{ t: 'text', text: 'line one' }, { t: 'br' }, { t: 'text', text: 'line two' }]);
  assert.equal(blocks[2].items.length, 2);
  assert.equal(inlineText(blocks[2].items[1]), 'b\nmore of b');
  assert.equal(blocks[3].start, 3);
  assert.equal(inlineText(blocks[4].inline), 'quoted\nagain');
  assert.deepEqual(blocks[5], { type: 'code', lang: 'csharp', text: 'if (x) { }\n\n**not bold**' });
  assert.deepEqual(parseNote(''), []);
  assert.deepEqual(parseNote('```\nnever closed'), [{ type: 'code', lang: '', text: 'never closed' }]);
});

test('notes as one Markdown file, in Academy order', () => {
  let s = newAcademyState();
  s = saveNote(s, KEY, 'Second **note**', { id: 'b', at: '2026-12-22T10:00:00.000Z' });
  s = saveNote(s, KEY, 'First note', { id: 'a', at: AT });
  s = saveNote(s, 'docs/start', 'On the docs', { id: 'c', at: AT });
  s = saveNote(s, 'gone/page', 'Orphan', { id: 'd', at: AT });
  const entries = [
    { key: 'docs/start', title: 'Start here', sectionTitle: 'Docs', url: 'academy/docs/start.html' },
    { key: KEY, title: 'S2: Parsing log lines safely', sectionTitle: 'Sentinel', url: 'academy/sentinel/s02.html' },
  ];
  const md = notesMarkdown(s, entries, 'https://example.github.io/sparkquill/', '2026-12-22T11:00:00.000Z');
  assert.ok(md.startsWith('# SparkQuill Academy notes\n\n4 notes on 3 pages, exported 2026-12-22.\n'));
  assert.ok(md.indexOf('## Start here') < md.indexOf('## S2: Parsing') && md.indexOf('## S2: Parsing') < md.indexOf('## gone/page'));
  assert.ok(md.includes('Sentinel · [open the lesson](https://example.github.io/sparkquill/academy/sentinel/s02.html)'));
  assert.ok(md.indexOf('First note') < md.indexOf('Second **note**'), 'oldest note first');
  assert.ok(md.includes('### 2026-12-22 09:30 UTC'));
  assert.ok(md.includes('`gone/page` (this page is no longer in the Academy)'));
  assert.ok(md.endsWith('\n'));
});

test('backups: export, check, merge', () => {
  const academy = saveNote(markDone(newAcademyState(), KEY, AT), KEY, 'mine', { id: 'n1', at: AT });
  const profile = { ...newProfile(), xp: 50, lessons: [KEY] };
  const file = exportBackup(profile, academy, AT);
  assert.equal(file.schema, BACKUP_SCHEMA);
  const checked = checkBackup(JSON.parse(JSON.stringify(file)));
  assert.deepEqual(checked.profile, normaliseProfile(profile));
  const again = mergeBackup(profile, academy, checked);
  assert.deepEqual([again.xpGained, again.notesAdded, again.notesUpdated, again.lessonsDone], [0, 0, 0, 0], 'restoring your own backup changes nothing');
  const fresh = mergeBackup(newProfile(), newAcademyState(), checked);
  assert.deepEqual([fresh.xpGained, fresh.notesAdded, fresh.lessonsDone], [50, 1, 1]);
  assert.equal(fresh.academy.notes[KEY][0].text, 'mine');
});

test('a bad backup is refused with every reason', () => {
  assert.throws(() => checkBackup('x'), ImportExportError);
  assert.throws(
    () => checkBackup({ schema: EXPORT_SCHEMA, done: {}, notes: {} }),
    (e) => e.code === ErrorCode.IMPORT_FAILED && /Academy notes file/.test(e.message),
  );
  assert.throws(
    () => checkBackup({ schema: 'nope', extra: 1, profile: { version: 9 }, academy: { done: { 'Bad Key': AT }, notes: {} } }),
    (e) => {
      const paths = e.details.issues.map((i) => i.path);
      return ['schema', 'extra', 'profile', 'academy.done.Bad Key'].every((p) => paths.includes(p));
    },
  );
});

test('a terminal backup (Python export_backup) restores on the website', async () => {
  const raw = JSON.parse(await readFile(new URL('../fixtures/backup.json', import.meta.url), 'utf8'));
  const { profile, academy } = checkBackup(raw);
  assert.equal(profile.xp, 120);
  assert.deepEqual(academy.notes, {});
});
