/**
 * The lab builder's editable draft: turning a lab into form fields and back, and trying every
 * objective the way a player would. No DOM, so Node tests it with the published labs.
 */
import { CASE_SENSITIVE_DEFAULT, DEFAULT_MODE } from './matching.js';
import { CODE_SHELLS, LAB_LIMITS, LAB_SCHEMA, LabSession, checkLab } from './lab.js';
import { FS_SHELLS } from './labfs.js';
import { sectionHeads } from './iosconf.js';
import { slugify } from './schema.js';

/** Where a lab can run, as "platform/shell". */
export const PLACES = Object.freeze([
  'linux/bash',
  'linux/zsh',
  'macos/zsh',
  'macos/bash',
  'windows/cmd',
  'windows/powershell',
  'cisco/ios',
  'any/python',
  'any/csharp',
  'any/rust',
  'any/javascript',
  'any/go',
]);

const str = (value) => (value === undefined || value === null ? '' : String(value));

/** Answers in a text box: one per line, or parted by lines with --- when an answer has several lines. */
export function splitAnswers(text) {
  const lines = text.split('\n');
  if (!lines.some((l) => l.trim() === '---')) return lines.filter((l) => l.trim());
  const answers = [[]];
  for (const l of lines) {
    if (l.trim() === '---') answers.push([]);
    else answers[answers.length - 1].push(l);
  }
  return answers.map((a) => a.join('\n').replace(/^\n+|\s+$/g, '')).filter((a) => a.trim());
}

export const joinAnswers = (accept) => (accept.some((a) => a.includes('\n')) ? `${accept.join('\n---\n')}\n---` : accept.join('\n'));

export const blankObjective = () => ({
  id: '',
  task: '',
  hint: '',
  acceptText: '',
  match: DEFAULT_MODE,
  caseMode: '',
  in: '',
  output: '',
  cwd: '',
  explanation: '',
  after: '',
  section: '',
});
export const blankCommand = () => ({ acceptText: '', match: DEFAULT_MODE, caseMode: '', in: '', output: '', cwd: '' });
export const blankFile = () => ({ path: '', kind: 'text', content: '', size: '', modified: '', owner: '', mode: '', hidden: false });

export function blankLab() {
  return {
    originalId: null,
    id: '',
    idTouched: false,
    title: '',
    description: '',
    tags: '',
    place: 'linux/bash',
    difficulty: '',
    host: '',
    user: '',
    cwd: '',
    timeLimit: '',
    briefing: '',
    objectives: [{ ...blankObjective(), id: 't1' }],
    commands: [],
    files: [],
    config: '',
  };
}

function toLines(entry) {
  return {
    acceptText: joinAnswers(entry.accept),
    match: entry.match || DEFAULT_MODE,
    caseMode: entry.caseSensitive === undefined ? '' : entry.caseSensitive ? 'yes' : 'no',
    in: str(entry.in),
    output: str(entry.output),
    cwd: str(entry.cwd),
  };
}

/** Lab → draft. */
export function toDraft(lab, { asCopy = false } = {}) {
  return {
    ...blankLab(),
    originalId: asCopy ? null : lab.id,
    id: asCopy ? `${lab.id.slice(0, 58)}-remix` : lab.id,
    idTouched: true,
    title: asCopy ? `${lab.title} (remix)`.slice(0, LAB_LIMITS.maxTitle) : lab.title,
    description: str(lab.description),
    tags: (lab.tags || []).join(', '),
    place: `${lab.platform}/${lab.shell}`,
    difficulty: str(lab.difficulty),
    host: str(lab.host),
    user: str(lab.user),
    cwd: str(lab.cwd),
    timeLimit: str(lab.timeLimit),
    briefing: lab.briefing,
    objectives: lab.objectives.map((o) => ({
      id: o.id,
      task: o.task,
      hint: str(o.hint),
      ...toLines(o),
      explanation: str(o.explanation),
      after: str(o.after),
      section: str(o.section),
    })),
    commands: (lab.commands || []).map(toLines),
    files: (lab.files || []).map((f) => ({
      path: f.path,
      kind: f.dir ? 'folder' : f.size !== undefined ? 'binary' : 'text',
      content: str(f.content),
      size: str(f.size),
      modified: str(f.modified),
      owner: str(f.owner),
      mode: str(f.mode),
      hidden: Boolean(f.hidden),
    })),
    config: str(lab.config),
  };
}

/** A saved draft made whole again: fields that are missing or of the wrong type get their blank value. */
export function repairDraft(saved) {
  const mend = (blank, value) => {
    const out = { ...blank };
    for (const key of Object.keys(blank)) {
      if (value && typeof value === 'object' && typeof value[key] === typeof blank[key]) out[key] = value[key];
    }
    return out;
  };
  const list = (value, blank) => (Array.isArray(value) ? value.map((v) => mend(blank(), v)) : []);
  const { objectives, commands, files, originalId, ...fields } = blankLab();
  const draft = { ...mend(fields, saved), originalId: typeof saved?.originalId === 'string' ? saved.originalId : null };
  draft.objectives = list(saved?.objectives, blankObjective);
  if (!draft.objectives.length) draft.objectives = objectives;
  for (const o of draft.objectives) if (!o.id) o.id = freeId(draft);
  draft.commands = list(saved?.commands, blankCommand);
  draft.files = list(saved?.files, blankFile);
  if (!PLACES.includes(draft.place)) [draft.place] = PLACES;
  return draft;
}

/** A number typed in a form. Anything else goes through as text, so the validator says what is wrong. */
const number = (text) => (/^\d+$/.test(text.trim()) ? Number(text) : text.trim());

function fromLines(entry) {
  const out = { accept: splitAnswers(entry.acceptText) };
  if (entry.match !== DEFAULT_MODE) out.match = entry.match;
  if (entry.caseMode) out.caseSensitive = entry.caseMode === 'yes';
  if (entry.in.trim()) out.in = entry.in;
  if (entry.output.trim()) out.output = entry.output;
  if (entry.cwd.trim()) out.cwd = entry.cwd;
  return out;
}

function fromFile(f) {
  const out = { path: f.path };
  if (f.kind === 'folder') out.dir = true;
  else if (f.kind === 'binary') out.size = number(f.size);
  else out.content = f.content;
  for (const key of ['modified', 'owner', 'mode']) if (f[key].trim()) out[key] = f[key].trim();
  if (f.hidden) out.hidden = true;
  return out;
}

/** An id no objective has yet: t1, t2 and so on. */
export function freeId(draft) {
  let n = 1;
  while (draft.objectives.some((o) => o.id === `t${n}`)) n += 1;
  return `t${n}`;
}

/** Take an objective out, along with every "only after" that names it. */
export function removeObjective(draft, objective) {
  draft.objectives = draft.objectives.filter((o) => o !== objective);
  for (const o of draft.objectives) if (o.after === objective.id) o.after = '';
}

/** Draft → raw lab, still to be checked. */
export function toLab(draft) {
  const [platform, shell] = draft.place.split('/');
  const lab = { schema: LAB_SCHEMA, id: draft.id || slugify(draft.title), title: draft.title };
  if (draft.description.trim()) lab.description = draft.description;
  const tags = draft.tags
    .split(',')
    .map((t) => t.trim().toLowerCase())
    .filter(Boolean);
  if (tags.length) lab.tags = tags;
  Object.assign(lab, { platform, shell });
  for (const key of ['difficulty', 'host', 'user', 'cwd']) if (draft[key].trim()) lab[key] = draft[key];
  if (draft.timeLimit.trim()) lab.timeLimit = number(draft.timeLimit);
  lab.briefing = draft.briefing;
  lab.objectives = draft.objectives.map((o) => {
    const out = { id: o.id, task: o.task };
    if (o.hint.trim()) out.hint = o.hint;
    Object.assign(out, fromLines(o));
    if (o.explanation.trim()) out.explanation = o.explanation;
    if (o.after) out.after = o.after;
    if (shell === 'ios' && o.section.trim()) out.section = o.section;
    return out;
  });
  if (draft.commands.length) lab.commands = draft.commands.map(fromLines);
  if (draft.files.length && FS_SHELLS.includes(shell)) lab.files = draft.files.map(fromFile);
  if (draft.config.trim() && shell === 'ios') lab.config = draft.config;
  return lab;
}

/** What "Case" means when it is left alone, for the match mode. */
export const caseDefault = (match) => (CASE_SENSITIVE_DEFAULT[match] ? 'capitals count' : 'capitals are ignored');

/**
 * Try every objective of a valid lab with each of its accepted commands, in order.
 * Returns one { id, ok, line, output, problems } per objective. `problems` are sentences for the author.
 */
export function tryObjectives(lab) {
  const session = LabSession.create(lab, { timed: false });
  const code = CODE_SHELLS.includes(lab.shell);
  return lab.objectives.map((obj) => {
    const problems = [];
    if (obj.match === 'regex') {
      if (!obj.hint) problems.push('A pattern needs a hint, because the lab report has no answer to show.');
      if (!obj.output && !obj.explanation && !lab.files) problems.push('Nothing is printed when it is solved. Add an output or an explanation.');
      session.state.done.push(obj.id);
      if (obj.cwd) session.state.cwd = obj.cwd;
      return { id: obj.id, ok: !problems.length, line: '', output: obj.output || '', problems };
    }
    if (obj.in !== undefined && obj.in !== session.state.cwd) {
      session.state.cwd = obj.in;
      if (session.config) session.state.section = [];
    }
    if (obj.section !== undefined) session.state.section = sectionHeads(obj.section);
    const before = session.toJSON();
    let first = null;
    obj.accept.forEach((line, i) => {
      const run = LabSession.restore(lab, before);
      const reply = run.run(line);
      if (i === 0) first = reply;
      if (reply.completed[0] === obj.id) return;
      const other = lab.objectives.find((o) => o.id === reply.completed[0]);
      if (other) problems.push(`"${line}" solves another objective first: ${other.task}`);
      else if (reply.output) problems.push(`"${line}" does not solve it. It prints: ${reply.output.trim().split('\n')[0]}`);
      else problems.push(`"${line}" does not solve it, because it finds nothing in the files.`);
    });
    if (!problems.length && !first.output && !obj.cwd && !obj.explanation) {
      problems.push(
        `Nothing is printed when it is solved. Add an ${code || lab.shell === 'ios' ? 'output or an explanation' : 'output, an explanation or a file'}.`,
      );
    }
    session.run(obj.accept[0]);
    if (!session.done.includes(obj.id)) session.state.done.push(obj.id);
    return { id: obj.id, ok: !problems.length, line: obj.accept[0], output: first.output, problems };
  });
}

/**
 * A lab that can be tried while it is still being written: missing texts get a stand-in, and
 * objectives, commands and files that aren't right yet are left out. Null when even that fails.
 */
export function playable(raw) {
  const lab = { ...raw, id: 'draft', title: 'Draft', briefing: 'Draft' };
  for (const key of ['description', 'tags', 'timeLimit', 'difficulty']) delete lab[key];
  for (let round = 0; round < 4; round += 1) {
    if (!lab.objectives.length) lab.objectives = [{ id: 'none', task: 'No finished objective yet.', accept: ['(no objective yet)'], explanation: '-' }];
    lab.objectives = lab.objectives.map((o) => (o.after && !lab.objectives.some((x) => x.id === o.after) ? { ...o, after: undefined } : o));
    const { lab: checked, issues } = checkLab(lab);
    if (checked) return checked;
    for (const list of ['objectives', 'commands', 'files']) {
      const bad = new Set(issues.filter((i) => i.path.startsWith(`${list}[`)).map((i) => Number(/\[(\d+)\]/.exec(i.path)[1])));
      if (bad.size) lab[list] = lab[list].filter((_, i) => !bad.has(i));
    }
    for (const key of ['host', 'user', 'cwd', 'config']) if (issues.some((i) => i.path === key)) delete lab[key];
  }
  return null;
}
