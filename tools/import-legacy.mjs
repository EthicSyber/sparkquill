#!/usr/bin/env node
/**
 * Convert the old CCNA_STUDY / Quiz question files into SparkQuill decks.
 *
 *   node tools/import-legacy.mjs <legacy-root> [--manifest tools/legacy-manifest.json] [--out site/decks]
 *
 * <legacy-root> is a folder containing the unpacked CCNA_STUDY/ and Quiz/ projects.
 * Every automatic repair is printed. Fails (exit 1) if any deck is invalid.
 */
import { readFile, writeFile, mkdir } from 'node:fs/promises';
import path from 'node:path';
import { convertLegacy } from '../site/assets/js/core/legacy.js';
import { validateDeck } from '../site/assets/js/core/schema.js';
import { isSparkQuillError } from '../site/assets/js/core/errors.js';
import { writeCatalog } from './catalog.mjs';

const args = process.argv.slice(2);
const opt = (name, fallback) => {
  const i = args.indexOf(name);
  return i >= 0 ? args[i + 1] : fallback;
};
const root = args.find((a, i) => !a.startsWith('--') && !(i > 0 && args[i - 1].startsWith('--')));
if (!root) {
  console.error('usage: node tools/import-legacy.mjs <legacy-root> [--manifest file] [--out dir]');
  process.exit(2);
}
const manifestPath = opt('--manifest', 'tools/legacy-manifest.json');
const outDir = opt('--out', 'site/decks');

/** The old files are hand-written; tolerate trailing commas but say so. */
function lenientParse(text, file, fixes) {
  try {
    return JSON.parse(text);
  } catch {
    const repaired = text.replace(/,(\s*[}\]])/g, '$1');
    const parsed = JSON.parse(repaired);
    fixes.push(`${file}: removed trailing comma(s) that made the JSON invalid`);
    return parsed;
  }
}

const manifest = JSON.parse(await readFile(manifestPath, 'utf8'));
await mkdir(outDir, { recursive: true });
let failed = false;
let total = 0;
for (const entry of manifest.decks) {
  const fixes = [];
  try {
    const text = await readFile(path.join(root, entry.source), 'utf8');
    const raw = lenientParse(text, entry.source, fixes);
    const { deck, fixes: convFixes } = convertLegacy(raw, entry);
    fixes.push(...convFixes);
    const valid = validateDeck(deck, { source: entry.source });
    await writeFile(path.join(outDir, `${valid.id}.json`), `${JSON.stringify(valid, null, 2)}\n`);
    total += valid.questions.length;
    console.log(`✓ ${valid.id.padEnd(20)} ${String(valid.questions.length).padStart(4)} questions  <- ${entry.source}`);
    for (const f of fixes) console.log(`    fix: ${f}`);
  } catch (err) {
    failed = true;
    console.error(`✗ ${entry.id}: ${isSparkQuillError(err) ? err.userMessage : err.message}`);
  }
}
await writeCatalog(outDir);
console.log(`\n${total} questions across ${manifest.decks.length} decks.`);
process.exit(failed ? 1 : 0);
