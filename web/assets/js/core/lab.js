/**
 * Terminal Lab: simulated shells with a scenario, objectives and realistic output.
 *
 * Mirrors src/sparkquill/labs.py. tests/fixtures/lab-*.json is checked by both
 * test suites, so a lab validates and answers the same way in the browser and
 * in the terminal. See that module for how a typed line is answered.
 *
 * Nothing is executed: every output is text from the lab file, or worked out
 * from its files (labfs.js), and shown with textContent. This module has no DOM dependencies.
 */
import { InvalidArgumentError, LabStateError, LabValidationError, DeckLoadError, ErrorCode } from './errors.js';
import { CASE_SENSITIVE_DEFAULT, DEFAULT_MODE, MATCH_MODES, MAX_INPUT, isMatch, regexProblem, trim } from './matching.js';
import { DIFFICULTIES, ITEM_ID, LIMITS as DECK_LIMITS, SLUG, checkGuides, isPlainObject, text, unknownKeys } from './schema.js';
import { fetchJson } from './decks.js';
import { CONTINUATION, indentProblem, needsMore, plainCode, sameBlock } from './labcode.js';
import { IosConfig, MAX_CONFIG, checkConfig, isShowStartup, refused, savedReply, sectionHeads, understand } from './iosconf.js';
import { LabFS, POSIX_COMMANDS, checkFiles } from './labfs.js';
import { CMD_PAGES, POWERSHELL_PAGES, POWERSHELL_SHORT, askedManual, manual, noManual } from './labman.js';

export const LAB_SCHEMA = 'sparkquill.lab/1';
export const LAB_CATALOG_SCHEMA = 'sparkquill.labs/1';
export const PLATFORMS = Object.freeze(['linux', 'macos', 'windows', 'cisco', 'any']);
export const SHELLS = Object.freeze(['bash', 'zsh', 'cmd', 'powershell', 'ios', 'python', 'csharp', 'rust', 'javascript', 'go']);
/** Interactive language consoles: Python ">>>", C# ">" (csi / dotnet-script), Rust ">>" (evcxr). */
export const CODE_SHELLS = Object.freeze(['python', 'csharp', 'rust', 'javascript', 'go']);
/** The shells that make sense on each platform. Code consoles run anywhere, so their platform is "any". */
export const PLATFORM_SHELLS = Object.freeze({
  linux: ['bash', 'zsh'],
  macos: ['zsh', 'bash'],
  windows: ['cmd', 'powershell'],
  cisco: ['ios'],
  any: CODE_SHELLS,
});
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

export const LAB_KEYS = Object.freeze([
  '$schema',
  'schema',
  'id',
  'title',
  'description',
  'tags',
  'platform',
  'shell',
  'difficulty',
  'host',
  'user',
  'cwd',
  'timeLimit',
  'briefing',
  'objectives',
  'commands',
  'files',
  'config',
]);
export const OBJECTIVE_KEYS = Object.freeze([
  'id',
  'task',
  'hint',
  'accept',
  'match',
  'caseSensitive',
  'in',
  'output',
  'cwd',
  'explanation',
  'after',
  'section',
]);
export const COMMAND_KEYS = Object.freeze(['accept', 'match', 'caseSensitive', 'in', 'output', 'cwd']);

const HOST = /^[A-Za-z0-9](?:[A-Za-z0-9.-]{0,38}[A-Za-z0-9])?$/;
const USER = /^[A-Za-z0-9._-]{1,32}$/;
export const DEFAULT_HOST = 'sparkbox';
export const DEFAULT_USER = 'analyst';
const BUILTINS = ['help', 'hint', 'tasks', 'history', 'clear', 'cls', 'clear-host', 'exit', 'logout'];
/** Real commands of each shell (lower case). Mirrors COMMON_COMMANDS in labs.py. */
// prettier-ignore
export const COMMON_COMMANDS = Object.freeze({
  bash: Object.freeze(new Set(['adduser', 'apt', 'at', 'atq', 'atrm', 'awk', 'cargo', 'cat', 'cd', 'chage', 'chmod', 'chown', 'cp', 'crontab', 'curl', 'cut', 'date', 'deluser', 'df', 'dig', 'dnf', 'du', 'echo', 'env', 'export', 'file', 'find', 'free', 'gpasswd', 'grep', 'groupadd', 'groups', 'head', 'history', 'hostname', 'htop', 'id', 'ifconfig', 'ip', 'journalctl', 'kill', 'last', 'lastlog', 'less', 'ls', 'lsof', 'man', 'mkdir', 'more', 'mv', 'netstat', 'nslookup', 'passwd', 'ping', 'pkill', 'ps', 'pwd', 'python3', 'rm', 'rustc', 'rustup', 'sed', 'sort', 'ss', 'stat', 'sudo', 'systemctl', 'tail', 'tee', 'top', 'touch', 'tree', 'uname', 'uniq', 'uptime', 'useradd', 'userdel', 'usermod', 'w', 'wc', 'wget', 'who', 'whoami', 'xargs'])),
  zsh: Object.freeze(new Set(['awk', 'cat', 'cd', 'chmod', 'chown', 'cp', 'crontab', 'csrutil', 'curl', 'cut', 'date', 'defaults', 'df', 'dig', 'dscl', 'du', 'echo', 'env', 'export', 'file', 'find', 'free', 'grep', 'head', 'history', 'hostname', 'htop', 'id', 'ifconfig', 'ip', 'journalctl', 'kill', 'last', 'lastlog', 'launchctl', 'less', 'log', 'ls', 'lsof', 'man', 'mdfind', 'mkdir', 'more', 'mv', 'netstat', 'nslookup', 'open', 'osascript', 'pbcopy', 'pbpaste', 'ping', 'pkill', 'plutil', 'pmset', 'profiles', 'ps', 'pwd', 'rm', 'say', 'scutil', 'sed', 'shortcuts', 'sort', 'spctl', 'ss', 'stat', 'sudo', 'sw_vers', 'system_profiler', 'systemctl', 'tail', 'top', 'touch', 'tree', 'uname', 'uniq', 'uptime', 'w', 'wc', 'wget', 'who', 'whoami', 'xargs'])),
  cmd: Object.freeze(new Set(['arp', 'attrib', 'cd', 'chdir', 'cls', 'copy', 'del', 'dir', 'dotnet', 'echo', 'find', 'findstr', 'hostname', 'ipconfig', 'more', 'move', 'net', 'netstat', 'nslookup', 'ping', 'qprocess', 'query', 'quser', 'reg', 'sc', 'schtasks', 'set', 'systeminfo', 'taskkill', 'tasklist', 'tree', 'type', 'ver', 'wevtutil', 'whoami', 'wmic'])),
  powershell: Object.freeze(new Set(['cat', 'cd', 'clear-host', 'dir', 'disable-scheduledtask', 'dotnet', 'echo', 'enable-scheduledtask', 'export-scheduledtask', 'gci', 'gcm', 'get-acl', 'get-childitem', 'get-ciminstance', 'get-command', 'get-content', 'get-date', 'get-eventlog', 'get-filehash', 'get-help', 'get-item', 'get-localgroupmember', 'get-localuser', 'get-location', 'get-member', 'get-netipaddress', 'get-nettcpconnection', 'get-process', 'get-scheduledtask', 'get-scheduledtaskinfo', 'get-service', 'get-winevent', 'gps', 'gsv', 'ls', 'measure-object', 'new-scheduledtaskaction', 'new-scheduledtasktrigger', 'ps', 'pwd', 'register-scheduledtask', 'schtasks', 'select-object', 'select-string', 'set-location', 'sort-object', 'start-scheduledtask', 'stop-process', 'test-netconnection', 'type', 'unregister-scheduledtask', 'where-object', 'whoami'])),
  ios: Object.freeze(new Set(['access-class', 'access-list', 'area', 'auto-cost', 'banner', 'cdp', 'channel-group', 'clear', 'clock', 'configure', 'copy', 'crypto', 'debug', 'default', 'default-information', 'description', 'disable', 'do', 'duplex', 'enable', 'encapsulation', 'end', 'erase', 'exec-timeout', 'exit', 'hostname', 'interface', 'ip', 'ipv6', 'line', 'lldp', 'logging', 'login', 'network', 'no', 'ntp', 'passive-interface', 'password', 'ping', 'redistribute', 'reload', 'router', 'service', 'show', 'shutdown', 'snmp-server', 'spanning-tree', 'speed', 'standby', 'switchport', 'terminal', 'traceroute', 'transport', 'undebug', 'username', 'vlan', 'write'])),
  python: Object.freeze(new Set(['abs', 'all', 'any', 'bool', 'chr', 'class', 'def', 'dict', 'dir', 'divmod', 'enumerate', 'filter', 'float', 'for', 'format', 'from', 'help', 'hex', 'if', 'import', 'int', 'isinstance', 'lambda', 'len', 'list', 'map', 'max', 'min', 'open', 'ord', 'print', 'range', 'repr', 'reversed', 'round', 'set', 'sorted', 'str', 'sum', 'tuple', 'type', 'while', 'zip'])),
  csharp: Object.freeze(new Set(['array', 'bool', 'char', 'class', 'console', 'convert', 'datetime', 'decimal', 'dictionary', 'double', 'enumerable', 'for', 'foreach', 'guid', 'if', 'int', 'list', 'math', 'new', 'record', 'string', 'timespan', 'using', 'var', 'while'])),
  rust: Object.freeze(new Set(['box', 'enum', 'err', 'fn', 'for', 'format', 'if', 'impl', 'let', 'loop', 'match', 'mut', 'none', 'ok', 'option', 'print', 'println', 'result', 'some', 'string', 'struct', 'use', 'vec', 'while'])),
  javascript: Object.freeze(new Set(['array', 'async', 'await', 'boolean', 'break', 'class', 'console', 'const', 'date', 'delete', 'error', 'for', 'function', 'if', 'import', 'json', 'let', 'map', 'math', 'new', 'number', 'object', 'parsefloat', 'parseint', 'promise', 'regexp', 'require', 'return', 'set', 'string', 'structuredclone', 'switch', 'throw', 'try', 'typeof', 'var', 'while'])),
  go: Object.freeze(new Set(['append', 'bool', 'byte', 'cap', 'close', 'const', 'copy', 'defer', 'delete', 'errors', 'float64', 'fmt', 'for', 'func', 'go', 'if', 'int', 'len', 'make', 'map', 'max', 'min', 'new', 'os', 'panic', 'range', 'return', 'rune', 'sort', 'strconv', 'string', 'strings', 'struct', 'switch', 'time', 'type', 'var'])),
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
      if (o.after !== undefined && o.after !== null) {
        const after = typeof o.after === 'string' ? o.after.trim() : '';
        if (after && after !== oid && objectives.some((x) => x.id === after)) obj.after = after;
        else add(`${p}.after`, 'must be the id of an objective above this one');
      }
      if (o.section !== undefined && o.section !== null) {
        const section = typeof o.section === 'string' ? o.section.trim() : '';
        if (!('config' in raw)) add(`${p}.section`, "needs the lab's config");
        else if (!sectionHeads(section).length) add(`${p}.section`, 'must be a line that opens a section, such as "interface GigabitEthernet0/1"');
        else obj.section = section;
      }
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

  const files = raw.files !== undefined ? checkFiles(raw.files, shell, add) : [];
  let config = '';
  if (raw.config !== undefined) {
    if (shell && shell !== 'ios') add('config', 'is only for ios labs');
    else config = checkConfig(raw.config, add);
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
  if (files.length) lab.files = files;
  if (config) lab.config = config;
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
  if (lab.shell === 'ios') return lab.cwd || '>';
  return lab.cwd || homeDir(lab);
}

/** The prompt each shell shows, e.g. "analyst@web01:~$ " or "PS C:\Users\analyst> ". */
export function prompt(lab, cwd) {
  const user = lab.user || DEFAULT_USER;
  const host = lab.host || DEFAULT_HOST;
  const home = homeDir(lab);
  if (CODE_PROMPTS[lab.shell]) return CODE_PROMPTS[lab.shell];
  if (lab.shell === 'ios') return `${lab.host || IOS_HOST}${cwd}`;
  if (lab.shell === 'cmd') return `${cwd}>`;
  if (lab.shell === 'powershell') return `PS ${cwd}> `;
  const short = cwd === home || cwd.startsWith(`${home}/`) ? `~${cwd.slice(home.length)}` : cwd;
  if (lab.shell === 'zsh') {
    const base = short === '~' ? '~' : short.replace(/\/+$/, '').split('/').pop() || '/';
    return `${user}@${host} ${base} % `;
  }
  return `${user}@${host}:${short}${user === 'root' ? '#' : '$'} `;
}

/* ------------------------------------------------------- Cisco IOS modes */

/** Default host name in a Cisco IOS prompt (Router>). */
export const IOS_HOST = 'Router';
/** User EXEC and privileged EXEC. Every other mode is a configuration mode. */
export const IOS_EXEC_MODES = Object.freeze(['>', '#']);
export const IOS_EXIT = 'exit';
export const IOS_DO_TIP = '[sim] show is an EXEC command. In configuration mode, put do in front: do show ...';
const IOS_CONF_T = ['configure terminal', 'conf t', 'config t', 'configure t', 'conf term', 'config terminal'];
const INT = 'int(?:e|er|erf|erfa|erfac|erface)?';
/** Built-in moves into configuration sub-modes, tried in order. Mirrors IOS_SUBMODES in labs.py. */
export const IOS_SUBMODES = Object.freeze(
  [
    [`${INT}[ \\t]+range[ \\t]+[^ \\t].*`, '(config-if-range)#'],
    [`${INT}[ \\t]*[A-Za-z-]+[0-9/]+\\.[0-9]+`, '(config-subif)#'],
    [`${INT}[ \\t]*[A-Za-z-]+[ \\t]*[0-9/.:]+`, '(config-if)#'],
    ['ipv6[ \\t]+router[ \\t]+(?:ospf|eigrp)[ \\t]+[0-9]+', '(config-rtr)#'],
    ['router[ \\t]+(?:ospf|eigrp|bgp|rip)(?:[ \\t]+[0-9]+)?', '(config-router)#'],
    ['line[ \\t]+(?:con|console|vty|aux)(?:[ \\t]+[0-9]+)*', '(config-line)#'],
    ['vlan[ \\t]+[0-9]+(?:[,-][0-9]+)*', '(config-vlan)#'],
    ['ip[ \\t]+access-list[ \\t]+standard[ \\t]+[^ \\t]+', '(config-std-nacl)#'],
    ['ip[ \\t]+access-list[ \\t]+extended[ \\t]+[^ \\t]+', '(config-ext-nacl)#'],
    ['ip[ \\t]+dhcp[ \\t]+pool[ \\t]+[^ \\t]+', '(dhcp-config)#'],
    ['route-map[ \\t]+[^ \\t]+(?:[ \\t]+(?:permit|deny))?(?:[ \\t]+[0-9]+)?', '(config-route-map)#'],
    ['tacacs[ \\t]+server[ \\t]+[^ \\t]+', '(config-server-tacacs)#'],
  ].map(([pattern, mode]) => Object.freeze([pattern, mode])),
);
const IOS_SUBMODE_RES = IOS_SUBMODES.map(([pattern, mode]) => [new RegExp(`^(?:${pattern})$`, 'i'), mode]);
const IOS_HOSTNAME = /^(?:hostname|hostnam|hostna|hostn|host|hos|ho)[ \t]+([A-Za-z0-9](?:[A-Za-z0-9-]{0,38}[A-Za-z0-9])?)$/i;

/**
 * Cisco IOS mode changes every lab gets for free: enable, disable, configure terminal,
 * end, exit and the sub-mode commands in IOS_SUBMODES. Returns the new mode, IOS_EXIT
 * to leave the lab, or null when the line is not a mode change. Mirrors ios_navigate.
 */
export function iosNavigate(mode, typed) {
  const t = trim(typed);
  const config = !IOS_EXEC_MODES.includes(mode);
  if (mode === '>' && isMatch(t, ['enable'], 'abbrev')) return '#';
  if (mode === '#' && isMatch(t, ['disable'], 'abbrev')) return '>';
  if (mode === '#' && isMatch(t, IOS_CONF_T, 'abbrev')) return '(config)#';
  if (config && isMatch(t, ['end'], 'abbrev')) return '#';
  if (isMatch(t, ['exit'], 'abbrev') || (!config && isMatch(t, ['logout'], 'abbrev'))) {
    if (mode === '(config)#') return '#';
    return config ? '(config)#' : IOS_EXIT;
  }
  if (config) {
    for (const [re, target] of IOS_SUBMODE_RES) if (re.test(t)) return target;
  }
  return null;
}

/** The prompt of each language console. */
export const CODE_PROMPTS = Object.freeze({ python: '>>> ', csharp: '> ', rust: '>> ', javascript: '> ', go: 'gore> ' });
/** How some consoles are left in real life. `exit` works in every lab. */
export const CODE_EXITS = Object.freeze({ javascript: ['.exit'], go: [':quit', ':q'] });
export const CODE_NO_OUTPUT = '[sim] This lab has no output for that line. Type hint if you are stuck.';

/**
 * The shell's own error for an unknown command (or, in a language console, an unknown name).
 * In a console `word` is the name the line starts with, or "" when it starts with something else.
 * For Cisco IOS, `mode` is the prompt suffix and `pad` the prompt's width, so the ^ lines up.
 */
export function notFound(shell, word, { mode = '', pad = 0 } = {}) {
  if (shell === 'ios') {
    if (IOS_EXEC_MODES.includes(mode)) return '% Unknown command or computer name, or unable to find computer address';
    return `${' '.repeat(pad)}^\n% Invalid input detected at '^' marker.`;
  }
  if (CODE_SHELLS.includes(shell)) {
    if (!word) return CODE_NO_OUTPUT;
    if (shell === 'python') return `Traceback (most recent call last):\n  File "<stdin>", line 1, in <module>\nNameError: name '${word}' is not defined`;
    if (shell === 'csharp') return `(1,1): error CS0103: The name '${word}' does not exist in the current context`;
    if (shell === 'javascript') return `Uncaught ReferenceError: ${word} is not defined`;
    if (shell === 'go') return `undefined: ${word}`;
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

const IOS_DO = /^[ \t]*do[ \t]+/i;
const LETTERS = /^[A-Za-z-]+$/;
const NAME = /^[A-Za-z][A-Za-z0-9_-]*$/;
export const NO_OUTPUT = '[sim] This lab has no output for that exact command. Type hint if you are stuck.';
const FIRST_WORD = /^[^ \t\n|;&<>]+/;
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

function matches(entry, typed, shell) {
  if (shell === 'python' && entry.match === 'code') {
    // indentation is part of the code
    return entry.accept.some((a) =>
      typed.includes('\n') || a.split('\n').length > 2 ? sameBlock(typed, a, entry.caseSensitive !== false) : isMatch(typed, [a], 'code', entry.caseSensitive),
    );
  }
  if (entry.match === 'code')
    return isMatch(
      plainCode(shell, typed),
      entry.accept.map((a) => plainCode(shell, a)),
      'code',
      entry.caseSensitive,
    );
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
    /** The lab's files, or null when it has none. */
    this.fs =
      lab.files && lab.files.length
        ? new LabFS(lab, { home: homeDir(lab), start: startDir(lab), user: lab.user || DEFAULT_USER, host: lab.host || DEFAULT_HOST })
        : null;
    /** The running configuration of a Cisco lab with config, or null. */
    this.config = lab.config ? new IosConfig(state.config ?? lab.config) : null;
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
    if ('config' in saved) {
      const texts = [saved.config, saved.startup ?? ''];
      if (
        !lab.config ||
        texts.some((t) => typeof t !== 'string' || t.length > 2 * MAX_CONFIG) ||
        new IosConfig(saved.config).unknown.length ||
        !Array.isArray(saved.section ?? [])
      ) {
        fail('the saved state is damaged');
      }
    }
    const misses = saved.misses === undefined ? 0 : saved.misses;
    if (!Number.isInteger(misses) || misses < 0) fail('the saved state is damaged');
    if ('host' in saved && !(typeof saved.host === 'string' && HOST.test(saved.host))) fail('the saved state is damaged');
    return new LabSession(lab, JSON.parse(JSON.stringify(saved)));
  }

  get cwd() {
    return this.state.cwd;
  }

  get prompt() {
    return prompt(this.state.host ? { ...this.lab, host: this.state.host } : this.lab, this.state.cwd);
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

    const attempts = this.attempts(typed);
    const renamed = this.iosHostname(typed);
    for (const obj of this.inTurn()) {
      const hit = this.hit(obj, attempts);
      if (hit !== null && !this.cameUpEmpty(obj, typed, attempts)) {
        const fresh = !this.state.done.includes(obj.id);
        if (fresh) this.state.done.push(obj.id);
        const here = this.state.cwd;
        this.arrive(hit, obj);
        this.rename(renamed);
        const shown = this.iosExec(attempts);
        let output = obj.output || this.commandOutput(attempts) || shown || '';
        this.configure(typed, here, output);
        const found = output || !this.fs ? null : this.fs.run(typed, here);
        if (found) {
          output = found[0];
          if (!obj.cwd && this.state.cwd === here) this.state.cwd = found[1];
        }
        const finished = fresh && this.isComplete;
        if (finished) this.state.finishedAt = new Date().toISOString();
        return reply(fresh ? 'objective' : 'command', output, { completed: fresh ? [obj.id] : [], finished });
      }
    }
    for (const cmd of this.lab.commands || []) {
      const hit = this.hit(cmd, attempts);
      if (hit !== null) {
        const here = this.state.cwd;
        this.arrive(hit, cmd);
        this.rename(renamed);
        const shown = this.iosExec(attempts);
        this.configure(typed, here, cmd.output || '');
        return reply('command', cmd.output || shown || '');
      }
    }
    const shell = this.lab.shell;
    if (shell === 'ios') {
      const shown = this.iosExec(attempts);
      if (shown !== null) return reply('command', shown);
      if (this.configure(typed, this.state.cwd, '')) {
        this.rename(renamed);
        return reply('command');
      }
      if (this.config && !IOS_EXEC_MODES.includes(this.state.cwd) && sectionHeads(typed).length) {
        // no such interface
        this.state.misses = (this.state.misses || 0) + 1;
        return reply('unknown', notFound(shell, '', { mode: this.state.cwd, pad: this.prompt.length }));
      }
      const target = iosNavigate(this.state.cwd, typed);
      if (target === IOS_EXIT) return reply('exit');
      if (target !== null) {
        this.state.cwd = target;
        this.leaveSection();
        return reply('command');
      }
      if (renamed) {
        this.rename(renamed);
        this.state.cwd = '(config)#';
        return reply('command');
      }
    }
    const topic = askedManual(shell, typed);
    if (topic) return reply('command', manual(shell, topic) || noManual(shell, topic, this.isKnown(topic.toLowerCase())));
    const found = this.fs ? this.fs.run(typed, this.state.cwd) : null;
    if (found) {
      this.state.cwd = found[1];
      return reply('command', found[0]);
    }
    const wrong = shell === 'python' && typed.includes('\n') ? indentProblem(typed) : '';
    if (wrong) {
      this.state.misses = (this.state.misses || 0) + 1;
      return reply('unknown', wrong);
    }
    const code = CODE_SHELLS.includes(shell);
    if ((CODE_EXITS[shell] || []).includes(typed)) return this.builtin('exit');
    const word = firstWord(typed, shell);
    if (BUILTINS.includes(word) && typed.toLowerCase() === word) return this.builtin(word);
    this.state.misses = (this.state.misses || 0) + 1;
    const iosConfig = shell === 'ios' && !IOS_EXEC_MODES.includes(this.state.cwd);
    if (iosConfig && word.length >= 2 && 'show'.startsWith(word)) {
      return reply('unknown', `${notFound(shell, word, { mode: this.state.cwd, pad: this.prompt.length })}\n${IOS_DO_TIP}`);
    }
    if (word && this.isKnown(word)) return reply('partial', code ? CODE_NO_OUTPUT : NO_OUTPUT);
    if (shell === 'ios') return reply('unknown', notFound(shell, word, { mode: this.state.cwd, pad: this.prompt.length }));
    if (code) return reply('unknown', notFound(shell, word ? FIRST_NAME.exec(typed)[0] : ''));
    return reply('unknown', notFound(shell, word ? FIRST_WORD.exec(typed)[0] : typed));
  }

  /**
   * Whether the shell waits for another line after the text (the lines so far, joined with \n).
   * Show `continuation` as the prompt then, and run everything at once when this is false.
   */
  needsMore(text) {
    return needsMore(this.lab.shell, text);
  }

  /** The prompt for the next line of an unfinished command, such as "... ". */
  get continuation() {
    return CONTINUATION[this.lab.shell] || '> ';
  }

  /**
   * What Tab does: { line, choices }. The line comes back longer when there is one way to go on,
   * or a shared beginning; several ways are listed in choices. Objectives are never used, so Tab
   * does not give answers away. Language consoles have no completion.
   */
  complete(line) {
    const shell = this.lab.shell;
    if (CODE_SHELLS.includes(shell) || line.length > MAX_INPUT) return { line, choices: [] };
    const posix = shell === 'bash' || shell === 'zsh';
    let start = 0;
    if (shell === 'ios') {
      const lead = IOS_EXEC_MODES.includes(this.state.cwd) ? null : IOS_DO.exec(line);
      start = lead ? lead[0].length : 0;
      const typed = line.slice(start);
      const words = LETTERS.test(typed) ? [...COMMON_COMMANDS.ios].sort() : [];
      return this.completed(
        line,
        start,
        words.filter((w) => w.startsWith(typed.toLowerCase())).map((w) => [w, false]),
      );
    }
    let quote = '';
    for (let i = 0; i < line.length; i += 1) {
      // find where the word under the cursor starts
      const ch = line[i];
      if (quote) quote = ch === quote ? '' : quote;
      else if (ch === '"' || (ch === "'" && shell !== 'cmd')) quote = ch;
      else if (' \t|;'.includes(ch) && !(posix && i && line[i - 1] === '\\')) start = i + 1;
    }
    let before = trim(line.slice(0, start).split(/[|;]/).pop());
    const part = line.slice(start);
    if (posix && before === 'sudo') before = '';
    if (!before && NAME.test(part)) {
      const low = posix ? part : part.toLowerCase();
      const names = this.commandNames().filter((n) => (posix ? n : n.toLowerCase()).startsWith(low));
      return this.completed(
        line,
        start,
        names.map((n) => [n, false]),
      );
    }
    if (!this.fs) return { line, choices: [] };
    const mark = part[0] === '"' || part[0] === "'" ? part[0] : '';
    let bare = part;
    if (mark) bare = part.slice(1);
    else if (posix) bare = part.replaceAll('\\ ', ' ');
    const folders = ['cd', 'chdir', 'sl', 'set-location'].includes(firstWord(before, shell));
    return this.completed(line, start, this.fs.complete(bare, this.state.cwd, folders), mark, bare);
  }

  /** @private Write the completion of line.slice(start) (bare: without its quotes) into the line. */
  completed(line, start, found, mark = '', bare = line.slice(start)) {
    if (!found.length) return { line, choices: [] };
    const posix = this.lab.shell === 'bash' || this.lab.shell === 'zsh';
    const sep = posix ? '/' : '\\';
    const written = (text, whole) => {
      if (!mark && posix) return text.replaceAll(' ', '\\ ');
      const edge = mark || (text.includes(' ') ? '"' : '');
      return edge + text + (whole ? edge : '');
    };
    if (found.length === 1) {
      const [text, isDir] = found[0];
      return { line: line.slice(0, start) + (isDir ? written(text + sep, false) : `${written(text, true)} `), choices: [] };
    }
    let shared = found[0][0];
    for (const [text] of found.slice(1)) {
      let k = 0;
      while (k < Math.min(shared.length, text.length) && (shared[k] === text[k] || (!posix && shared[k].toLowerCase() === text[k].toLowerCase()))) k += 1;
      shared = shared.slice(0, k);
    }
    return {
      line: shared.length > bare.length ? line.slice(0, start) + written(shared, false) : line,
      choices: found.map(([text, isDir]) => text.slice(text.lastIndexOf(sep) + 1) + (isDir ? sep : '')),
    };
  }

  /** @private Every command name Tab knows, as the shell writes it. Objectives are left out. */
  commandNames() {
    const shell = this.lab.shell;
    const names = new Map([...COMMON_COMMANDS[shell]].map((w) => [w, w]));
    for (const entry of this.lab.commands || []) {
      if (entry.match === 'regex') continue;
      for (const a of entry.accept) {
        const w = firstWord(a, shell);
        if (NAME.test(w) && !names.has(w)) names.set(w, w);
      }
    }
    if (shell === 'powershell') {
      for (const w of Object.keys(POWERSHELL_SHORT)) if (NAME.test(w)) names.set(w, w);
      for (const w of Object.keys(POWERSHELL_PAGES)) names.set(w.toLowerCase(), w);
    }
    return [...names.keys()].sort().map((w) => names.get(w));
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

  /**
   * @private [text, folder] pairs to match, in order. In an IOS configuration sub-mode a line
   * is also tried as a global (config)# command, and `do CMD` runs CMD as if at #.
   */
  attempts(typed) {
    const cwd = this.state.cwd;
    const out = [[typed, cwd]];
    if (this.lab.shell === 'ios' && !IOS_EXEC_MODES.includes(cwd)) {
      if (cwd !== '(config)#') out.push([typed, '(config)#']);
      if (typed.slice(0, 3).toLowerCase() === 'do ' && trim(typed.slice(3))) out.push([trim(typed.slice(3)), '#']);
    }
    return out;
  }

  /** @private The folder (mode) an entry matched in, or null. An entry with "in" only applies there. */
  hit(entry, attempts) {
    for (const [text, where] of attempts) {
      if (
        (entry.in === undefined || entry.in === where) &&
        this.inSection(entry) &&
        (matches(entry, text, this.lab.shell) || this.sameFiles(entry, text, where) || this.sameConfig(entry, text, where))
      )
        return where;
    }
    return null;
  }

  /** @private The same command on the same files, with the paths written another way (only in labs with files). */
  sameFiles(entry, text, where) {
    if (!this.fs || (entry.match || DEFAULT_MODE) !== DEFAULT_MODE) return false;
    const base = entry.in === undefined ? this.fs.start : entry.in;
    return isMatch(
      this.fs.canonical(text, where),
      entry.accept.map((a) => this.fs.canonical(a, base)),
      DEFAULT_MODE,
      entry.caseSensitive,
    );
  }

  /** @private A do command stays put; a global one leaves the sub-mode. */
  arrive(hit, entry) {
    if (hit !== this.state.cwd) {
      if (hit === '#') return;
      this.state.cwd = hit;
    }
    this.move(entry);
  }

  /** @private The new name when this line is "hostname NAME" in IOS configuration mode. */
  iosHostname(typed) {
    if (this.lab.shell !== 'ios' || IOS_EXEC_MODES.includes(this.state.cwd)) return null;
    const m = IOS_HOSTNAME.exec(typed);
    return m ? m[1] : null;
  }

  /** @private */
  rename(name) {
    if (name) this.state.host = name;
  }

  /** @private Put a configuration command typed in `mode` into the running configuration. False when it isn't one. */
  configure(typed, mode, output) {
    if (!this.config) return false;
    const done = IOS_EXEC_MODES.includes(mode) || refused(output) ? null : this.config.apply(typed, this.state.section ?? []);
    if (done) {
      const { opened, heads, isGlobal } = done;
      if (opened) {
        this.state.cwd = heads.length > 1 && heads[0].startsWith('interface ') ? '(config-if-range)#' : iosNavigate('(config)#', heads[0]) || this.state.cwd;
      } else if (isGlobal) this.state.cwd = '(config)#';
      this.state.section = heads;
      this.state.config = this.config.text({ everything: true });
    }
    this.leaveSection();
    return done !== null;
  }

  /** @private */
  leaveSection() {
    if (this.config && (this.state.cwd === '(config)#' || IOS_EXEC_MODES.includes(this.state.cwd))) this.state.section = [];
  }

  /** @private The output of an EXEC command that reads or saves the configuration, else null. */
  iosExec(attempts) {
    if (!this.config) return null;
    for (const [line, where] of attempts) {
      if (where !== '#') continue;
      const shown = this.config.show(line);
      if (shown !== null) return shown;
      const saved = savedReply(line);
      if (saved) {
        this.state.startup = this.config.text();
        return saved;
      }
      if (isShowStartup(line)) {
        const startup = this.state.startup || new IosConfig(this.lab.config).text();
        return `Using ${Array.from(startup).length + 1} out of 262136 bytes\n${startup}`;
      }
    }
    return null;
  }

  /** @private The same configuration command, written another way (only in labs with config). */
  sameConfig(entry, line, where) {
    if (!this.config || IOS_EXEC_MODES.includes(where) || entry.match !== 'abbrev') return false;
    const heads = this.state.section ?? [];
    const kind = where === '(config)#' || !heads.length ? 'global' : understand('global', heads[0]).opens;
    const typed = understand(kind, line);
    if (typed === null || typed.text.includes('<removed>')) return false; // a password has to be the right one
    return entry.accept.some((a) => understand(kind, a)?.text === typed.text);
  }

  /** @private Whether the player is in the section an objective asks for (section). */
  inSection(entry) {
    return entry.section === undefined || sectionHeads(entry.section).every((h) => (this.state.section ?? []).includes(h));
  }

  /**
   * Objectives in the order a line is tried: open ones, then solved ones with the newest answer first.
   * One that waits for another (after) is left out until that one is solved.
   */
  inTurn() {
    const { done } = this.state;
    const byId = new Map(this.lab.objectives.map((o) => [o.id, o]));
    const open = this.lab.objectives.filter((o) => !done.includes(o.id) && (o.after === undefined || done.includes(o.after)));
    return [...open, ...[...done].reverse().map((id) => byId.get(id))];
  }

  /** An accepted line that found nothing in the lab's files, such as the right name in the wrong folder. */
  cameUpEmpty(obj, typed, attempts) {
    if (this.config && !obj.output && attempts.some(([line, where]) => where === '#' && this.config.show(line) === '')) return true;
    if (!this.fs || obj.output || obj.cwd) return false;
    if ((this.lab.commands || []).some((cmd) => this.hit(cmd, attempts) !== null)) return false;
    return this.fs.run(typed, this.state.cwd) !== null && this.fs.failed;
  }

  commandOutput(attempts) {
    for (const cmd of this.lab.commands || []) {
      const hit = this.hit(cmd, attempts);
      if (hit !== null) {
        this.arrive(hit, cmd);
        return cmd.output || '';
      }
    }
    return '';
  }

  /** @private A command this shell or lab knows. IOS also knows abbreviations of 2+ letters. */
  isKnown(word) {
    const known = new Set([...this.knownWords(), ...COMMON_COMMANDS[this.lab.shell]]);
    if (this.lab.shell === 'powershell') for (const w of [...Object.keys(POWERSHELL_SHORT), ...Object.keys(POWERSHELL_PAGES)]) known.add(w.toLowerCase());
    else if (this.lab.shell === 'cmd') for (const w of Object.keys(CMD_PAGES)) known.add(w);
    else if (this.fs) for (const w of POSIX_COMMANDS) known.add(w);
    if (known.has(word)) return true;
    return this.lab.shell === 'ios' && word.length >= 2 && [...known].some((k) => k.startsWith(word));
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

  /** @private The lines of help about manual pages and Tab, where the shell has them. */
  helpExtras() {
    const shell = this.lab.shell;
    if (CODE_SHELLS.includes(shell)) return [];
    const ask = { bash: 'man ls', zsh: 'man ls', cmd: 'dir /?', powershell: 'Get-Help Get-ChildItem' }[shell];
    return ['', ...(ask ? [`  ${ask}: a short manual page (works for most commands)`] : []), '  Tab: finish the word you are typing'];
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
          ...this.helpExtras(),
          '',
          'Everything else is sent to the simulated shell.',
        ].join('\n'),
      );
    }
    if (word === 'tasks') {
      return reply(
        'builtin',
        this.objectives()
          .map(({ objective, done }, i) => `[${done ? 'x' : ' '}] ${i + 1}. ${objective.task}`)
          .join('\n'),
      );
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
        guides: checkGuides(l.guides, `${p}.guides`, add),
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

/** Find a lab by id in the catalog (fetched unless it is given), fetch and validate it. */
export async function loadLab(id, { base = 'labs/', catalog = null, ...opts } = {}) {
  if (typeof id !== 'string' || !id) {
    throw new DeckLoadError('No lab was chosen.', { code: ErrorCode.LAB_NOT_FOUND, hint: 'Pick a lab from the list.' });
  }
  const { labs } = catalog ?? (await loadLabCatalog({ base, ...opts }));
  const entry = labs.find((l) => l.id === id);
  if (!entry) throw new DeckLoadError(`There is no lab called "${id}".`, { code: ErrorCode.LAB_NOT_FOUND, hint: 'Pick a lab from the list.' });
  const lab = validateLab(await fetchJson(`${base}${entry.file}`, opts), { source: `Lab "${entry.title}"` });
  if (lab.id !== entry.id) {
    throw new LabValidationError(`Lab file ${entry.file} has id "${lab.id}" but the catalog expects "${entry.id}".`, [], {
      code: ErrorCode.CATALOG_INVALID,
    });
  }
  return lab;
}
