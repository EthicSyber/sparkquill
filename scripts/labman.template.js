/**
 * Short manual pages for the commands in a Terminal Lab.
 *
 * Written by scripts/make_fixtures.py from src/sparkquill/labman.py and
 * scripts/labman.template.js. Do not edit the built file: change those two.
 *
 * Each page is [summary, usage, [[option, meaning], ...], [[example, meaning], ...]].
 */

/** bash and zsh. */
export const POSIX_PAGES = Object.freeze(/*POSIX_PAGES*/);

/** Command Prompt. */
export const CMD_PAGES = Object.freeze(/*CMD_PAGES*/);

/** PowerShell, under the full name of each cmdlet. */
export const POWERSHELL_PAGES = Object.freeze(/*POWERSHELL_PAGES*/);

/** Short names PowerShell knows, in lower case. */
export const POWERSHELL_SHORT = Object.freeze(/*POWERSHELL_SHORT*/);

function rows(list, indent) {
  const wide = list.reduce((a, [name]) => (name.length <= 24 ? Math.max(a, name.length) : a), 0);
  return list.flatMap(([a, b]) => (a.length <= 24 ? [`${indent}${a.padEnd(wide)}  ${b}`] : [`${indent}${a}`, `${indent}    ${b}`]));
}

const examples = (list, indent, mark = '') => list.flatMap(([a, b]) => [`${indent}${mark}${a}`, `${indent}    ${b}`]);
const page = (table, name) => (Object.hasOwn(table, name) ? table[name] : null);

/** The manual page of `name` as `shell` shows it, or null when there isn't one. */
export function manual(shell, name) {
  const key = name.toLowerCase();
  if (shell === 'bash' || shell === 'zsh') {
    const found = page(POSIX_PAGES, name);
    if (!found) return null;
    const title = `${name.toUpperCase()}(1)`;
    const middle = 'SparkQuill short manual';
    const gap = ' '.repeat(Math.max(2, Math.floor((76 - 2 * title.length - middle.length) / 2)));
    const out = [title + gap + middle + gap + title, '', 'NAME', `    ${name} - ${found[0]}`, '', 'SYNOPSIS', `    ${found[1]}`];
    if (found[2].length) out.push('', 'OPTIONS', ...rows(found[2], '    '));
    if (found[3].length) out.push('', 'EXAMPLES', ...examples(found[3], '    '));
    return out.join('\n');
  }
  if (shell === 'cmd') {
    const found = page(CMD_PAGES, key);
    if (!found) return null;
    const out = [`${found[0][0].toUpperCase()}${found[0].slice(1)}.`, '', found[1]];
    if (found[2].length) out.push('', ...rows(found[2], '  '));
    if (found[3].length) out.push('', 'Examples:', ...examples(found[3], '  '));
    return out.join('\n');
  }
  if (shell === 'powershell') {
    const full = page(POWERSHELL_SHORT, key) || name;
    const cmdlet = Object.keys(POWERSHELL_PAGES).find((k) => k.toLowerCase() === full.toLowerCase());
    if (!cmdlet) return null;
    const found = POWERSHELL_PAGES[cmdlet];
    const out = ['NAME', `    ${cmdlet}`, '', 'SYNOPSIS', `    ${found[0]}`, '', 'SYNTAX', `    ${found[1]}`];
    if (found[2].length) out.push('', 'PARAMETERS', ...rows(found[2], '    '));
    const short = Object.keys(POWERSHELL_SHORT).filter((a) => POWERSHELL_SHORT[a] === cmdlet).sort();
    if (short.length) out.push('', 'ALIASES', `    ${short.join(', ')}`);
    if (found[3].length) out.push('', 'EXAMPLES', ...examples(found[3], '    ', 'PS> '));
    return out.join('\n');
  }
  return null;
}

const UNIX_ASKS = [/^man[ \t]+(?:[1-9][ \t]+)?([A-Za-z0-9_.+-]+)$/, /^help[ \t]+([A-Za-z0-9_.+-]+)$/, /^([A-Za-z0-9_.+-]+)[ \t]+--help$/];
const ASKS = Object.freeze({
  bash: UNIX_ASKS,
  zsh: UNIX_ASKS,
  cmd: [/^help[ \t]+([A-Za-z0-9_.-]+)$/i, /^([A-Za-z0-9_.-]+)[ \t]*\/\?$/i],
  powershell: [/^(?:get-help|help|man)[ \t]+(?:-name[ \t]+)?([A-Za-z0-9_.?-]+)(?:[ \t]+-(?:examples|full|detailed|online))?$/i, /^([A-Za-z0-9_.-]+)[ \t]+-\?$/i],
});

/** The command a line asks help for (man ls, dir /?, Get-Help Get-Item), or null. */
export function askedManual(shell, typed) {
  for (const re of ASKS[shell] || []) {
    const m = re.exec(typed);
    if (m) return m[1];
  }
  return null;
}

/** What the shell says when `name` has no page. `known`: the lab does know the command. */
export function noManual(shell, name, known) {
  if (known) return `[sim] There is no short manual for ${name} here.`;
  if (shell === 'cmd') return `This command is not supported by the help utility.  Try "${name} /?".`;
  if (shell === 'powershell') return `Get-Help: Get-Help could not find ${name} in a help file in this session.`;
  return `No manual entry for ${name}`;
}
