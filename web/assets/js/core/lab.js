/**
 * Terminal Lab: simulated shells with a scenario, objectives and realistic output.
 *
 * Mirrors src/sparkquill/labs.py. tests/fixtures/lab-*.json is checked by both
 * test suites, so a lab validates and answers the same way in the browser and
 * in the terminal. See that module for how a typed line is answered.
 *
 * Nothing is executed: every output is text from the lab file, shown with
 * textContent. This module has no DOM dependencies.
 */
import { InvalidArgumentError, LabStateError, LabValidationError, DeckLoadError, ErrorCode } from './errors.js';
import { CASE_SENSITIVE_DEFAULT, DEFAULT_MODE, MATCH_MODES, MAX_INPUT, isMatch, regexProblem, trim } from './matching.js';
import { DIFFICULTIES, ITEM_ID, LIMITS as DECK_LIMITS, SLUG, isPlainObject, text, unknownKeys } from './schema.js';
import { fetchJson } from './decks.js';

export const LAB_SCHEMA = 'sparkquill.lab/1';
export const LAB_CATALOG_SCHEMA = 'sparkquill.labs/1';
export const PLATFORMS = Object.freeze(['linux', 'macos', 'windows', 'any']);
export const SHELLS = Object.freeze(['bash', 'zsh', 'cmd', 'powershell', 'python', 'csharp', 'rust']);
/** Interactive language consoles: Python ">>>", C# ">" (csi / dotnet-script), Rust ">>" (evcxr). */
export const CODE_SHELLS = Object.freeze(['python', 'csharp', 'rust']);
/** The shells that make sense on each platform. Code consoles run anywhere, so their platform is "any". */
export const PLATFORM_SHELLS = Object.freeze({ linux: ['bash', 'zsh'], macos: ['zsh', 'bash'], windows: ['cmd', 'powershell'], any: CODE_SHELLS });
export const SESSION_VERSION = 1;

export const LAB_LIMITS = Object.freeze({
  maxTitle: DECK_LIMITS.maxTitle,
  maxDescription: DECK_LIMITS.maxDescription,
  maxTags: DECK_LIMITS.maxTags,
  maxTag: DECK_LIMITS.maxTag,
  maxBriefing: 4000,
  minObjectives: 1,
  maxObjectives: 20,
  maxCommands: 120,
  maxTask: 500,
  maxHint: 500,
  maxExplanation: 2000,
  maxOutput: 8000,
  maxCwd: 200,
  maxAccept: DECK_LIMITS.maxAccept,
  maxAcceptText: DECK_LIMITS.maxAcceptText,
  minTimeLimit: 30,
  maxTimeLimit: 3600,
  maxHistory: 200,
});

export const LAB_KEYS = Object.freeze(['$schema', 'schema', 'id', 'title', 'description', 'tags', 'platform', 'shell', 'difficulty', 'host', 'user', 'cwd', 'timeLimit', 'briefing', 'objectives', 'commands']);
export const OBJECTIVE_KEYS = Object.freeze(['id', 'task', 'hint', 'accept', 'match', 'caseSensitive', 'in', 'output', 'cwd', 'explanation']);
export const COMMAND_KEYS = Object.freeze(['accept', 'match', 'caseSensitive', 'in', 'output', 'cwd']);

const HOST = /^[A-Za-z0-9](?:[A-Za-z0-9.-]{0,38}[A-Za-z0-9])?$/;
const USER = /^[A-Za-z0-9._-]{1,32}$/;
export const DEFAULT_HOST = 'sparkbox';
export const DEFAULT_USER = 'analyst';
const BUILTINS = ['help', 'hint', 'tasks', 'history', 'clear', 'cls', 'clear-host', 'exit', 'logout'];
/** Real commands of each shell (lower case). Mirrors COMMON_COMMANDS in labs.py. */
export const COMMON_COMMANDS = Object.freeze({
  bash: Object.freeze(new Set(['adduser', 'apt', 'at', 'atq', 'atrm', 'awk', 'cargo', 'cat', 'cd', 'chage', 'chmod', 'chown', 'cp', 'crontab', 'curl', 'cut', 'date', 'deluser', 'df', 'dig', 'dnf', 'du', 'echo', 'env', 'export', 'file', 'find', 'free', 'gpasswd', 'grep', 'groupadd', 'groups', 'head', 'history', 'hostname', 'htop', 'id', 'ifconfig', 'ip', 'journalctl', 'kill', 'last', 'lastlog', 'less', 'ls', 'lsof', 'man', 'mkdir', 'more', 'mv', 'netstat', 'nslookup', 'passwd', 'ping', 'pkill', 'ps', 'pwd', 'python3', 'rm', 'rustc', 'rustup', 'sed', 'sort', 'ss', 'stat', 'sudo', 'systemctl', 'tail', 'tee', 'top', 'touch', 'tree', 'uname', 'uniq', 'uptime', 'useradd', 'userdel', 'usermod', 'w', 'wc', 'wget', 'who', 'whoami', 'xargs'])),
  zsh: Object.freeze(new Set(['awk', 'cat', 'cd', 'chmod', 'chown', 'cp', 'crontab', 'csrutil', 'curl', 'cut', 'date', 'defaults', 'df', 'dig', 'dscl', 'du', 'echo', 'env', 'export', 'file', 'find', 'free', 'grep', 'head', 'history', 'hostname', 'htop', 'id', 'ifconfig', 'ip', 'journalctl', 'kill', 'last', 'lastlog', 'launchctl', 'less', 'log', 'ls', 'lsof', 'man', 'mdfind', 'mkdir', 'more', 'mv', 'netstat', 'nslookup', 'open', 'osascript', 'pbcopy', 'pbpaste', 'ping', 'pkill', 'plutil', 'pmset', 'profiles', 'ps', 'pwd', 'rm', 'say', 'scutil', 'sed', 'shortcuts', 'sort', 'spctl', 'ss', 'stat', 'sudo', 'sw_vers', 'system_profiler', 'systemctl', 'tail', 'top', 'touch', 'tree', 'uname', 'uniq', 'uptime', 'w', 'wc', 'wget', 'who', 'whoami', 'xargs'])),
  cmd: Object.freeze(new Set(['arp', 'attrib', 'cd', 'chdir', 'cls', 'copy', 'del', 'dir', 'dotnet', 'echo', 'find', 'findstr', 'hostname', 'ipconfig', 'more', 'move', 'net', 'netstat', 'nslookup', 'ping', 'qprocess', 'query', 'quser', 'reg', 'sc', 'schtasks', 'set', 'systeminfo', 'taskkill', 'tasklist', 'tree', 'type', 'ver', 'wevtutil', 'whoami', 'wmic'])),
  powershell: Object.freeze(new Set(['cat', 'cd', 'clear-host', 'dir', 'disable-scheduledtask', 'dotnet', 'echo', 'enable-scheduledtask', 'export-scheduledtask', 'gci', 'gcm', 'get-acl', 'get-childitem', 'get-ciminstance', 'get-command', 'get-content', 'get-date', 'get-eventlog', 'get-filehash', 'get-help', 'get-item', 'get-localgroupmember', 'get-localuser', 'get-location', 'get-member', 'get-netipaddress', 'get-nettcpconnection', 'get-process', 'get-scheduledtask', 'get-scheduledtaskinfo', 'get-service', 'get-winevent', 'gps', 'gsv', 'ls', 'measure-object', 'new-scheduledtaskaction', 'new-scheduledtasktrigger', 'ps', 'pwd', 'register-scheduledtask', 'schtasks', 'select-object', 'select-string', 'set-location', 'sort-object', 'start-scheduledtask', 'stop-process', 'test-netconnection', 'type', 'unregister-scheduledtask', 'where-object', 'whoami'])),
  python: Object.freeze(new Set(['abs', 'all', 'any', 'bool', 'chr', 'class', 'def', 'dict', 'dir', 'divmod', 'enumerate', 'filter', 'float', 'for', 'format', 'from', 'help', 'hex', 'if', 'import', 'int', 'isinstance', 'lambda', 'len', 'list', 'map', 'max', 'min', 'open', 'ord', 'print', 'range', 'repr', 'reversed', 'round', 'set', 'sorted', 'str', 'sum', 'tuple', 'type', 'while', 'zip'])),
  csharp: Object.freeze(new Set(['array', 'bool', 'char', 'class', 'console', 'convert', 'datetime', 'decimal', 'dictionary', 'double', 'enumerable', 'for', 'foreach', 'guid', 'if', 'int', 'list', 'math', 'new', 'record', 'string', 'timespan', 'using', 'var', 'while'])),
  rust: Object.freeze(new Set(['box', 'enum', 'err', 'fn', 'for', 'format', 'if', 'impl', 'let', 'loop', 'match', 'mut', 'none', 'ok', 'option', 'print', 'println', 'result', 'some', 'string', 'struct', 'use', 'vec', 'while'])),
});

/* ------------------------------------------------------------- validation */

function checkLines(raw, path, add) {
  const out = {};
  let mode = raw.match === undefined ? DEFAULT_MODE : raw.match;
  if (!MATCH_MODES.includes(mode)) {
    add(`${path}.match`, `must be one of ${MATCH_MODES.join(', ')}`);
    mode = DEFAULT_MODE;
  }
  const accept = [];
  if (!Array.isArray(raw.accept) || raw.accept.length === 0) {
    add(`${path}.accept`, 'must be a non-empty array of accepted commands');
  } else {
    if (raw.accept.length > LAB_LIMITS.maxAccept) add(`${path}.accept`, `at most ${LAB_LIMITS.maxAccept} accepted commands`);
    raw.accept.slice(0, LAB_LIMITS.maxAccept).forEach((a, i) => {
      const ap = `${path}.accept[${i}]`;
      const t = text(a, ap, LAB_LIMITS.maxAcceptText, add, true);
      if (!t) return;
      if (accept.includes(t)) {
        add(ap, 'duplicate accepted command');
        return;
      }
      if (mode === 'regex') {
        const problem = regexProblem(t);
        if (problem) add(ap, problem);
      }
      accept.push(t);
    });
  }
  out.accept = accept;
  if (mode !== DEFAULT_MODE) out.match = mode;
  if (raw.caseSensitive !== undefined && raw.caseSensitive !== null) {
    if (typeof raw.caseSensitive !== 'boolean') add(`${path}.caseSensitive`, 'must be true or false');
    else if (raw.caseSensitive !== CASE_SENSITIVE_DEFAULT[mode]) out.caseSensitive = raw.caseSensitive;
  }
  return out;
}

/** in / output / cwd: where an entry applies, what it prints and where it moves the prompt. */
function checkOutput(raw, path, add) {
  const out = {};
  const where = text(raw.in, `${path}.in`, LAB_LIMITS.maxCwd, add, false);
  if (where) out.in = where;
  const output = text(raw.output, `${path}.output`, LAB_LIMITS.maxOutput, add, false, { keepWhitespace: true });
  if (output) out.output = output;
  const cwd = text(raw.cwd, `${path}.cwd`, LAB_LIMITS.maxCwd, add, false);
  if (cwd) out.cwd = cwd;
  return out;
}

/**
 * Validate a lab without throwing.
 * @returns {{lab: object|null, issues: {path:string,message:string}[]}}
 */
export function checkLab(raw) {
  const issues = [];
  const add = (path, message) => issues.push({ path, message });
  if (!isPlainObject(raw)) return { lab: null, issues: [{ path: 'lab', message: 'must be a JSON object' }] };

  if (raw.schema !== LAB_SCHEMA) add('schema', `must be "${LAB_SCHEMA}"`);
  unknownKeys(raw, LAB_KEYS, 'deck', add); // "deck" = report top-level keys without a prefix
  if (raw.$schema !== undefined && typeof raw.$schema !== 'string') add('$schema', 'must be a string');

  const id = typeof raw.id === 'string' ? raw.id.trim() : '';
  if (!SLUG.test(id)) add('id', 'must be a lowercase slug such as "linux-triage"');
  const title = text(raw.title, 'title', LAB_LIMITS.maxTitle, add, true);
  const description = text(raw.description, 'description', LAB_LIMITS.maxDescription, add, false);

  const tags = [];
  if (raw.tags !== undefined) {
    if (!Array.isArray(raw.tags)) add('tags', 'must be an array of strings');
    else {
      if (raw.tags.length > LAB_LIMITS.maxTags) add('tags', `at most ${LAB_LIMITS.maxTags} tags`);
      raw.tags.slice(0, LAB_LIMITS.maxTags).forEach((t, i) => {
        const tag = text(t, `tags[${i}]`, LAB_LIMITS.maxTag, add, true);
        if (tag && !tags.includes(tag.toLowerCase())) tags.push(tag.toLowerCase());
      });
    }
  }

  let platform = raw.platform;
  if (!PLATFORMS.includes(platform)) {
    add('platform', `must be one of ${PLATFORMS.join(', ')}`);
    platform = null;
  }
  let shell = raw.shell;
  if (!SHELLS.includes(shell)) {
    add('shell', `must be one of ${SHELLS.join(', ')}`);
    shell = null;
  } else if (platform && !PLATFORM_SHELLS[platform].includes(shell)) {
    add('shell', `${shell} does not run on ${platform}; use ${PLATFORM_SHELLS[platform].join(' or ')}`);
  }

  let difficulty;
  if (raw.difficulty !== undefined && raw.difficulty !== null && raw.difficulty !== '') {
    difficulty = DIFFICULTIES.includes(raw.difficulty) ? raw.difficulty : undefined;
    if (!difficulty) add('difficulty', `must be one of ${DIFFICULTIES.join(', ')}`);
  }

  let host = '';
  if (raw.host !== undefined && raw.host !== null) {
    host = typeof raw.host === 'string' ? raw.host.trim() : '';
    if (!HOST.test(host)) add('host', 'must be a host name of 1-40 letters, digits, "." or "-"');
  }
  let user = '';
  if (raw.user !== undefined && raw.user !== null) {
    user = typeof raw.user === 'string' ? raw.user.trim() : '';
    if (!USER.test(user)) add('user', 'must be a user name of 1-32 letters, digits, ".", "_" or "-"');
  }
  const cwd = text(raw.cwd, 'cwd', LAB_LIMITS.maxCwd, add, false);

  let timeLimit;
  if (raw.timeLimit !== undefined && raw.timeLimit !== null) {
    const v = raw.timeLimit;
    const { minTimeLimit: lo, maxTimeLimit: hi } = LAB_LIMITS;
    if (typeof v !== 'number' || !Number.isInteger(v) || v < lo || v > hi) add('timeLimit', `must be a whole number of seconds from ${lo} to ${hi}`);
    else timeLimit = v;
  }

  const briefing = text(raw.briefing, 'briefing', LAB_LIMITS.maxBriefing, add, true);

  const objectives = [];
  if (!Array.isArray(raw.objectives)) add('objectives', 'must be an array');
  else if (raw.objectives.length < LAB_LIMITS.minObjectives || raw.objectives.length > LAB_LIMITS.maxObjectives) {
    add('objectives', `must have ${LAB_LIMITS.minObjectives}-${LAB_LIMITS.maxObjectives} objectives`);
  } else {
    const seen = new Set();
    raw.objectives.forEach((o, i) => {
      const p = `objectives[${i}]`;
      if (!isPlainObject(o)) return add(p, 'must be an object');
      unknownKeys(o, OBJECTIVE_KEYS, p, add);
      const oid = typeof o.id === 'string' ? o.id.trim() : '';
      if (!ITEM_ID.test(oid)) add(`${p}.id`, 'must be 1-40 letters, digits, "-" or "_"');
      else if (seen.has(oid)) add(`${p}.id`, `duplicate objective id "${oid}"`);
      seen.add(oid);
      const obj = { id: oid, task: text(o.task, `${p}.task`, LAB_LIMITS.maxTask, add, true) };
      const hint = text(o.hint, `${p}.hint`, LAB_LIMITS.maxHint, add, false);
      if (hint) obj.hint = hint;
      Object.assign(obj, checkLines(o, p, add), checkOutput(o, p, add));
      const explanation = text(o.explanation, `${p}.explanation`, LAB_LIMITS.maxExplanation, add, false);
      if (explanation) obj.explanation = explanation;
      objectives.push(obj);
      return undefined;
    });
  }

  const commands = [];
  if (raw.commands !== undefined) {
    if (!Array.isArray(raw.commands)) add('commands', 'must be an array');
    else if (raw.commands.length > LAB_LIMITS.maxCommands) add('commands', `at most ${LAB_LIMITS.maxCommands} commands`);
    else {
      raw.commands.forEach((c, i) => {
        const p = `commands[${i}]`;
        if (!isPlainObject(c)) return add(p, 'must be an object');
        unknownKeys(c, COMMAND_KEYS, p, add);
        const cmd = { ...checkLines(c, p, add), ...checkOutput(c, p, add) };
        if (!('output' in c) && !('cwd' in c)) add(p, 'needs an output or a cwd');
        commands.push(cmd);
        return undefined;
      });
    }
  }

  if (issues.length) return { lab: null, issues };
  // Key order matches the Python writer.
  const lab = { schema: LAB_SCHEMA, id, title };
  if (description) lab.description = description;
  if (tags.length) lab.tags = tags;
  lab.platform = platform;
  lab.shell = shell;
  if (difficulty) lab.difficulty = difficulty;
  if (host) lab.host = host;
  if (user) lab.user = user;
  if (cwd) lab.cwd = cwd;
  if (timeLimit) lab.timeLimit = timeLimit;
  lab.briefing = briefing;
  lab.objectives = objectives;
  if (commands.length) lab.commands = commands;
  return { lab, issues };
}

/** Validate and normalise a lab, throwing LabValidationError with every issue. */
export function validateLab(raw, { source = 'lab' } = {}) {
  const { lab, issues } = checkLab(raw);
  if (issues.length) {
    const notObject = issues.length === 1 && issues[0].path === 'lab';
    throw new LabValidationError(notObject ? `${source} is not a SparkQuill lab.` : `${source} failed validation with ${issues.length} problem(s).`, issues, {
      details: { source },
    });
  }
  return lab;
}

/* ------------------------------------------------------- the simulated shell */

export function homeDir(lab) {
  const user = lab.user || DEFAULT_USER;
  if (lab.shell === 'cmd' || lab.shell === 'powershell' || lab.platform === 'windows') return `C:\\Users\\${user}`;
  return lab.platform === 'macos' ? `/Users/${user}` : `/home/${user}`;
}

export function startDir(lab) {
  return lab.cwd || homeDir(lab);
}

/** The prompt each shell shows, e.g. "analyst@web01:~$ " or "PS C:\Users\analyst> ". */
export function prompt(lab, cwd) {
  const user = lab.user || DEFAULT_USER;
  const host = lab.host || DEFAULT_HOST;
  const home = homeDir(lab);
  if (CODE_PROMPTS[lab.shell]) return CODE_PROMPTS[lab.shell];
  if (lab.shell === 'cmd') return `${cwd}>`;
  if (lab.shell === 'powershell') return `PS ${cwd}> `;
  const short = cwd === home || cwd.startsWith(`${home}/`) ? `~${cwd.slice(home.length)}` : cwd;
  if (lab.shell === 'zsh') {
    const base = short === '~' ? '~' : short.replace(/\/+$/, '').split('/').pop() || '/';
    return `${user}@${host} ${base} % `;
  }
  return `${user}@${host}:${short}${user === 'root' ? '#' : '$'} `;
}

/** The prompt of each language console. */
export const CODE_PROMPTS = Object.freeze({ python: '>>> ', csharp: '> ', rust: '>> ' });
export const CODE_NO_OUTPUT = '[sim] This lab has no output for that line. Type hint if you are stuck.';

/**
 * The shell's own error for an unknown command (or, in a language console, an unknown name).
 * In a console `word` is the name the line starts with, or "" when it starts with something else.
 */
export function notFound(shell, word) {
  if (CODE_SHELLS.includes(shell)) {
    if (!word) return CODE_NO_OUTPUT;
    if (shell === 'python') return `Traceback (most recent call last):\n  File "<stdin>", line 1, in <module>\nNameError: name '${word}' is not defined`;
    if (shell === 'csharp') return `(1,1): error CS0103: The name '${word}' does not exist in the current context`;
    return `error[E0425]: cannot find value \`${word}\` in this scope`;
  }
  if (shell === 'zsh') return `zsh: command not found: ${word}`;
  if (shell === 'cmd') return `'${word}' is not recognized as an internal or external command,\noperable program or batch file.`;
  if (shell === 'powershell') {
    return (
      `${word}: The term '${word}' is not recognized as a name of a cmdlet, function, script file, ` +
      'or executable program.\nCheck the spelling of the name, or if a path was included, ' +
      'verify that the path is correct and try again.'
    );
  }
  return `bash: ${word}: command not found`;
}

export const NO_OUTPUT = '[sim] This lab has no output for that exact command. Type hint if you are stuck.';
const FIRST_WORD = /^[^ \t|;&<>]+/;
/** In a language console the "command" is the name a line starts with: print in print(x). */
const FIRST_NAME = /^[A-Za-z_][A-Za-z0-9_]*/;

function wordPattern(shell) {
  return CODE_SHELLS.includes(shell) ? FIRST_NAME : FIRST_WORD;
}

function firstWord(s, shell = 'bash') {
  const m = wordPattern(shell).exec(trim(s));
  return m ? m[0].toLowerCase() : '';
}

/** True for labs in a language console (Python, C#, Rust) rather than a system shell. */
export function isCodeLab(lab) {
  return CODE_SHELLS.includes(lab && lab.shell);
}

function matches(entry, typed) {
  return isMatch(typed, entry.accept, entry.match || DEFAULT_MODE, entry.caseSensitive);
}

function reply(kind, output = '', { completed = [], clear = false, finished = false } = {}) {
  return { kind, output, completed, clear, finished };
}

export class LabSession {
  /** Use LabSession.create or LabSession.restore. */
  constructor(lab, state) {
    this.lab = lab;
    this.state = state;
  }

  /** @param {object} lab From validateLab. @param {{timed?: boolean}} [options] */
  static create(lab, { timed = true } = {}) {
    if (!isPlainObject(lab) || lab.schema !== LAB_SCHEMA || !Array.isArray(lab.objectives)) {
      throw new InvalidArgumentError('LabSession.create needs a lab from validateLab.');
    }
    return new LabSession(lab, {
      version: SESSION_VERSION,
      labId: lab.id,
      cwd: startDir(lab),
      done: [],
      hints: 0,
      misses: 0,
      history: [],
      timed: timed !== false,
      timedOut: false,
      startedAt: new Date().toISOString(),
      finishedAt: null,
    });
  }

  static restore(lab, saved) {
    const fail = (why) => {
      throw new LabStateError(`Saved lab cannot be resumed: ${why}.`, { hint: 'Start the lab again.' });
    };
    if (!isPlainObject(saved)) fail('no saved data');
    if (saved.version !== SESSION_VERSION) fail('it was saved by a different SparkQuill version');
    if (saved.labId !== lab.id) fail('it belongs to another lab');
    const ids = lab.objectives.map((o) => o.id);
    const done = saved.done;
    if (!Array.isArray(done) || done.some((d) => !ids.includes(d)) || new Set(done).size !== done.length) fail('the lab has changed');
    if (typeof saved.cwd !== 'string' || !Array.isArray(saved.history)) fail('the saved state is damaged');
    if (!Number.isInteger(saved.hints) || saved.hints < 0) fail('the saved state is damaged');
    const misses = saved.misses === undefined ? 0 : saved.misses;
    if (!Number.isInteger(misses) || misses < 0) fail('the saved state is damaged');
    return new LabSession(lab, JSON.parse(JSON.stringify(saved)));
  }

  get cwd() {
    return this.state.cwd;
  }

  get prompt() {
    return prompt(this.lab, this.state.cwd);
  }

  get done() {
    return [...this.state.done];
  }

  get total() {
    return this.lab.objectives.length;
  }

  get isComplete() {
    return this.state.done.length === this.total;
  }

  /** Complete, or the clock ran out. */
  get isOver() {
    return this.isComplete || this.state.timedOut;
  }

  get timeLimit() {
    return this.state.timed !== false && this.lab.timeLimit ? this.lab.timeLimit : null;
  }

  /** Every objective with whether it is done. */
  objectives() {
    return this.lab.objectives.map((o) => ({ objective: o, done: this.state.done.includes(o.id) }));
  }

  nextObjective() {
    return this.lab.objectives.find((o) => !this.state.done.includes(o.id)) || null;
  }

  /** Type one line at the prompt and get the shell's reply. */
  run(line) {
    if (this.state.timedOut) throw new LabStateError('Time is up for this lab.', { hint: 'Start the lab again to retry.' });
    if (typeof line !== 'string') throw new InvalidArgumentError('A lab line must be a string.');
    if (line.length > MAX_INPUT) return reply('unknown', `[sim] That line is too long (over ${MAX_INPUT} characters).`);
    const typed = trim(line);
    if (!typed) return reply('empty');
    const history = this.state.history;
    history.push(typed);
    history.splice(0, Math.max(0, history.length - LAB_LIMITS.maxHistory));

    for (const obj of this.lab.objectives) {
      if (this.applies(obj, typed)) {
        const fresh = !this.state.done.includes(obj.id);
        if (fresh) this.state.done.push(obj.id);
        this.move(obj);
        const output = obj.output || this.commandOutput(typed);
        const finished = fresh && this.isComplete;
        if (finished) this.state.finishedAt = new Date().toISOString();
        return reply(fresh ? 'objective' : 'command', output, { completed: fresh ? [obj.id] : [], finished });
      }
    }
    for (const cmd of this.lab.commands || []) {
      if (this.applies(cmd, typed)) {
        this.move(cmd);
        return reply('command', cmd.output || '');
      }
    }
    const shell = this.lab.shell;
    const code = CODE_SHELLS.includes(shell);
    const word = firstWord(typed, shell);
    if (BUILTINS.includes(word) && typed.toLowerCase() === word) return this.builtin(word);
    this.state.misses = (this.state.misses || 0) + 1;
    if (word && (this.knownWords().has(word) || COMMON_COMMANDS[shell].has(word))) return reply('partial', code ? CODE_NO_OUTPUT : NO_OUTPUT);
    if (code) return reply('unknown', notFound(shell, word ? FIRST_NAME.exec(typed)[0] : ''));
    return reply('unknown', notFound(shell, word ? FIRST_WORD.exec(typed)[0] : typed));
  }

  /** The next objective's hint (counted). */
  hint() {
    const next = this.nextObjective();
    if (!next) return 'Every objective is done.';
    this.state.hints += 1;
    return `Hint: ${next.hint || next.task}`;
  }

  /** The countdown hit zero. Further input throws LabStateError. */
  expire() {
    if (!this.isOver) {
      this.state.timedOut = true;
      this.state.finishedAt = new Date().toISOString();
    }
  }

  results() {
    return {
      labId: this.lab.id,
      title: this.lab.title,
      done: this.state.done.length,
      total: this.total,
      complete: this.isComplete,
      timed: this.timeLimit !== null,
      timedOut: this.state.timedOut,
      hints: this.state.hints,
      misses: this.state.misses || 0,
      commands: this.state.history.length,
      startedAt: this.state.startedAt,
      finishedAt: this.state.finishedAt,
    };
  }

  toJSON() {
    return JSON.parse(JSON.stringify(this.state));
  }

  /** @private */
  move(entry) {
    if (entry.cwd) this.state.cwd = entry.cwd;
  }

  /** @private An entry with "in" only applies while the prompt is in that folder. */
  applies(entry, typed) {
    return (entry.in === undefined || entry.in === this.state.cwd) && matches(entry, typed);
  }

  /** @private */
  commandOutput(typed) {
    for (const cmd of this.lab.commands || []) {
      if (this.applies(cmd, typed)) {
        this.move(cmd);
        return cmd.output || '';
      }
    }
    return '';
  }

  /** @private */
  knownWords() {
    const words = new Set();
    for (const entry of [...this.lab.objectives, ...(this.lab.commands || [])]) {
      if (entry.match === 'regex') continue;
      for (const a of entry.accept) {
        const w = firstWord(a, this.lab.shell);
        if (w) words.add(w);
      }
    }
    return words;
  }

  /** @private */
  builtin(word) {
    if (word === 'help') {
      return reply(
        'builtin',
        [
          'SparkQuill Terminal Lab: every output here is simulated. Nothing runs on your machine.',
          '',
          '  help      this list',
          '  tasks     show the objectives',
          '  hint      a nudge for the next objective',
          '  history   commands you have typed',
          '  clear     clear the screen (cls, Clear-Host)',
          '  exit      leave the lab',
          '',
          'Everything else is sent to the simulated shell.',
        ].join('\n'),
      );
    }
    if (word === 'tasks') {
      return reply('builtin', this.objectives().map(({ objective, done }, i) => `[${done ? 'x' : ' '}] ${i + 1}. ${objective.task}`).join('\n'));
    }
    if (word === 'hint') return reply('builtin', this.hint());
    if (word === 'history') {
      return reply('builtin', this.state.history.map((h, i) => `${String(i + 1).padStart(4)}  ${h}`).join('\n'));
    }
    if (['clear', 'cls', 'clear-host'].includes(word)) return reply('builtin', '', { clear: true });
    return reply('exit', this.lab.shell === 'bash' || this.lab.shell === 'zsh' ? 'logout' : '');
  }
}

/* ----------------------------------------------------------------- loading */

/** Validate labs/index.json (generated by "sparkquill build"). */
export function validateLabCatalog(raw) {
  const issues = [];
  const add = (path, message) => issues.push({ path, message });
  if (!isPlainObject(raw)) add('catalog', 'must be an object');
  else {
    if (raw.schema !== LAB_CATALOG_SCHEMA) add('schema', `must be "${LAB_CATALOG_SCHEMA}"`);
    if (!Array.isArray(raw.labs)) add('labs', 'must be an array');
  }
  const labs = [];
  if (!issues.length) {
    const seen = new Set();
    raw.labs.forEach((l, i) => {
      const p = `labs[${i}]`;
      if (!isPlainObject(l)) return add(p, 'must be an object');
      const id = typeof l.id === 'string' ? l.id : '';
      if (!SLUG.test(id)) add(`${p}.id`, 'must be a slug');
      else if (seen.has(id)) add(`${p}.id`, `duplicate lab id "${id}"`);
      seen.add(id);
      const file = typeof l.file === 'string' ? l.file : '';
      if (!/^[a-z0-9-]+\.json$/.test(file)) add(`${p}.file`, 'must be a plain file name like "linux-triage.json"');
      const title = text(l.title, `${p}.title`, LAB_LIMITS.maxTitle, add, true);
      if (!PLATFORMS.includes(l.platform)) add(`${p}.platform`, `must be one of ${PLATFORMS.join(', ')}`);
      if (!SHELLS.includes(l.shell)) add(`${p}.shell`, `must be one of ${SHELLS.join(', ')}`);
      labs.push({
        id,
        file,
        title,
        description: typeof l.description === 'string' ? l.description : '',
        platform: l.platform,
        shell: l.shell,
        difficulty: DIFFICULTIES.includes(l.difficulty) ? l.difficulty : '',
        objectives: Number.isInteger(l.objectives) ? l.objectives : 0,
        timeLimit: Number.isInteger(l.timeLimit) ? l.timeLimit : 0,
        tags: Array.isArray(l.tags) ? l.tags.filter((t) => typeof t === 'string').slice(0, LAB_LIMITS.maxTags) : [],
      });
      return undefined;
    });
  }
  if (issues.length) throw new LabValidationError('Lab catalog failed validation.', issues, { code: ErrorCode.CATALOG_INVALID });
  return { schema: LAB_CATALOG_SCHEMA, labs };
}

export async function loadLabCatalog({ base = 'labs/', ...opts } = {}) {
  return validateLabCatalog(await fetchJson(`${base}index.json`, opts));
}

/** Find a lab by id in the catalog, fetch and validate it. */
export async function loadLab(id, { base = 'labs/', ...opts } = {}) {
  if (typeof id !== 'string' || !id) {
    throw new DeckLoadError('No lab was chosen.', { code: ErrorCode.LAB_NOT_FOUND, hint: 'Pick a lab from the list.' });
  }
  const catalog = await loadLabCatalog({ base, ...opts });
  const entry = catalog.labs.find((l) => l.id === id);
  if (!entry) throw new DeckLoadError(`There is no lab called "${id}".`, { code: ErrorCode.LAB_NOT_FOUND, hint: 'Pick a lab from the list.' });
  const lab = validateLab(await fetchJson(`${base}${entry.file}`, opts), { source: `Lab "${entry.title}"` });
  if (lab.id !== entry.id) {
    throw new LabValidationError(`Lab file ${entry.file} has id "${lab.id}" but the catalog expects "${entry.id}".`, [], {
      code: ErrorCode.CATALOG_INVALID,
    });
  }
  return lab;
}
