/**
 * Code over several lines in a lab: when the shell asks for more, and whether two Python blocks are
 * the same. Mirrors src/sparkquill/labcode.py; tests/fixtures/labs/code.json keeps them in step.
 * Nothing here runs code. It only looks at brackets, quotes, block words and indentation.
 */
import { codeKey, trim } from './matching.js';

/** What each shell shows in front of the next line of an unfinished command. */
export const CONTINUATION = Object.freeze({
  python: '... ',
  csharp: '* ',
  rust: '.. ',
  javascript: '... ',
  go: '..... ',
  bash: '> ',
  zsh: '> ',
  powershell: '>> ',
});
const SHELL_BLOCKS = new Set(['for', 'while', 'until', 'select', 'if', 'case']);
const LINE_COMMENT = { python: '#', powershell: '#', csharp: '//', rust: '//', javascript: '//', go: '//' };
/** Text between backticks may run over several lines. */
const BACKTICKS = ['javascript', 'go'];
const CHAR = /'(?:\\[^\n]{1,9}|[^\\\n])'/uy;
const HEAD = /^(async def|async for|async with|def|class|[a-z]+)/;

/** The text with quoted text and comments blanked out, and whether a long quote is still open. */
function stripCode(shell, text) {
  let out = '';
  let i = 0;
  const n = text.length;
  const comment = LINE_COMMENT[shell];
  const triples = shell === 'python' ? ['"""', "'''"] : [];
  while (i < n) {
    const ch = text[i];
    if (comment && text.startsWith(comment, i)) {
      while (i < n && text[i] !== '\n') i += 1;
      continue;
    }
    const at = i;
    const triple = triples.find((t) => text.startsWith(t, at));
    if (triple) {
      const end = text.indexOf(triple, i + 3);
      if (end < 0) return [out, true];
      out += '_';
      i = end + 3;
      continue;
    }
    if (ch === '`' && BACKTICKS.includes(shell)) {
      let end = i + 1;
      while (end < n && text[end] !== '`') end += text[end] === '\\' && shell === 'javascript' ? 2 : 1;
      if (end >= n) return [out, true];
      out += '_';
      i = end + 1;
      continue;
    }
    if (ch === '"' || (ch === "'" && shell !== 'rust' && shell !== 'csharp')) {
      let j = i + 1;
      while (j < n && text[j] !== ch && text[j] !== '\n') j += text[j] === '\\' && shell !== 'powershell' ? 2 : 1;
      out += '_';
      i = j + 1;
      continue;
    }
    if (ch === "'") {
      CHAR.lastIndex = i;
      const m = CHAR.exec(text);
      if (m) {
        out += '_';
        i += m[0].length;
        continue;
      }
    }
    out += ch;
    i += 1;
  }
  return [out, false];
}

function openBrackets(code) {
  let depth = 0;
  for (const ch of code) {
    if ('([{'.includes(ch)) depth += 1;
    else if (')]}'.includes(ch)) depth -= 1;
  }
  return depth;
}

/** Whether the shell waits for another line after the text. An empty line always ends it. */
export function needsMore(shell, text) {
  if (!Object.hasOwn(CONTINUATION, shell) || !trim(text)) return false;
  const lines = text.split('\n');
  if (lines.length > 1 && !trim(lines[lines.length - 1])) return false;
  if (shell === 'bash' || shell === 'zsh') {
    const words = text.replace(/'[^']*'|"[^"]*"/g, '_').replace(/([;\n]|&&|\|\|)/g, ' ; ');
    let depth = 0;
    let start = true;
    for (const word of words.split(/\s+/).filter(Boolean)) {
      if (start && SHELL_BLOCKS.has(word)) depth += 1;
      else if (start && ['done', 'fi', 'esac'].includes(word)) depth -= 1;
      else if (start && /^[A-Za-z_][A-Za-z0-9_]*\(\)$/.test(word)) continue;
      else if (start && word === '{') depth += 1;
      else if (start && word === '}') depth -= 1;
      start = [';', 'do', 'then', 'else', '{', '|', '!'].includes(word);
    }
    return depth > 0 || /(?:&&|\|)[ \t]*$/.test(text);
  }
  const [code, openQuote] = stripCode(shell, text);
  if (openQuote || openBrackets(code) > 0) return true;
  if (shell === 'powershell') return /\|[ \t]*$/.test(code);
  if (shell === 'python') return code.split('\n').some((line) => /:[ \t]*$/.test(line));
  return false;
}

function headName(line) {
  const m = HEAD.exec(line);
  const name = m ? m[1].replace('async ', '') : '';
  return { def: 'function definition', class: 'class definition' }[name] || `'${name}' statement`;
}

/** [depth, code] for each line of a Python block, and the error Python gives for bad indentation. */
function pythonLines(text) {
  const rows = [];
  const stack = [0];
  let head = null;
  let bracket = 0;
  let quoted = false;
  const all = text.replace(/\r\n/g, '\n').split('\n');
  for (let i = 0; i < all.length; i += 1) {
    const line = all[i].replace(/\t/g, '        ').replace(/ +$/, '');
    const body = line.replace(/^ +/, '');
    if (quoted)
      rows[rows.length - 1][1] += `\n${all[i]}`; // inside a long quote everything counts, spaces too
    else if (!stripCode('python', body)[0].replace(/ +$/, '') && !/^("""|''')/.test(body))
      continue; // empty, or only a comment
    else if (bracket > 0)
      rows[rows.length - 1][1] += ` ${body}`; // inside brackets the indentation means nothing
    else {
      const width = line.length - body.length;
      const wrong = (why) => [rows, `  File "<stdin>", line ${i + 1}\n    ${body}\nIndentationError: ${why}`];
      const top = stack[stack.length - 1];
      if (head && width <= top) return wrong(`expected an indented block after ${head[0]} on line ${head[1]}`);
      if (!head && width > top) return wrong('unexpected indent');
      if (width > top) stack.push(width);
      while (width < stack[stack.length - 1]) stack.pop();
      if (width !== stack[stack.length - 1]) return wrong('unindent does not match any outer indentation level');
      rows.push([stack.length - 1, body]);
    }
    let code;
    [code, quoted] = stripCode('python', rows[rows.length - 1][1]);
    code = code.replace(/ +$/, '');
    bracket = openBrackets(code);
    head = bracket <= 0 && code.endsWith(':') ? [headName(rows[rows.length - 1][1]), i + 1] : null;
  }
  return [rows, ''];
}

/** The IndentationError Python prints for a block, or an empty string. */
export const indentProblem = (text) => pythonLines(text)[1];

/** A line of Python without the comment at its end. */
function uncomment(line) {
  let quote = '';
  for (let i = 0; i < line.length; i += 1) {
    const ch = line[i];
    if (quote) {
      if (ch === '\\') i += 1;
      else if (ch === quote) quote = '';
    } else if (ch === "'" || ch === '"') quote = ch;
    else if (ch === '#') return line.slice(0, i);
  }
  return line;
}

/** Whether two Python blocks have the same lines at the same depth. Spacing and comments don't matter. */
export function sameBlock(typed, accepted, caseSensitive = true) {
  const [a, wrongA] = pythonLines(typed);
  const [b, wrongB] = pythonLines(accepted);
  if (wrongA || wrongB || a.length !== b.length) return false;
  const key = ([depth, line]) => {
    const k = `${depth} ${codeKey(uncomment(line))}`;
    return caseSensitive ? k : k.toLowerCase();
  };
  return a.every((row, i) => key(row) === key(b[i]));
}

/**
 * JavaScript or Go code without the choices that change nothing, so two ways to write it compare equal:
 * semicolons at the end of a line, and in JavaScript the brackets around a single arrow function
 * parameter and the kind of quotes.
 */
export function plainCode(shell, text) {
  let out = text;
  if (shell === 'javascript' || shell === 'go') out = out.replace(/;(?=[ \t]*(?:[\n}]|$))/g, '');
  if (shell === 'javascript') {
    out = out.replace(/"([^"'`\\\n]*)"/g, "'$1'").replace(/\([ \t]*([A-Za-z_][A-Za-z0-9_]*)[ \t]*\)[ \t]*=>/g, '$1 =>');
  }
  return out;
}
