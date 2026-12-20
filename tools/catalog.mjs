/**
 * Build site/decks/index.json from the deck files in a folder.
 * The catalog is generated: edit the deck files, then run `npm run catalog`.
 */
import { readdir, readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import { validateDeck, CATALOG_SCHEMA } from '../site/assets/js/core/schema.js';

/** Decks listed here come first, in this order; any others follow alphabetically. */
const PREFERRED_ORDER = [
  'ccna-subnetting',
  'ccna-switching',
  'ccna-routing',
  'ccna-security',
  'ccna-labs',
  'ccna-mixed-expert',
  'osi-model',
  'http-status-codes',
  'computing-trivia',
];

export async function buildCatalog(dir) {
  const files = (await readdir(dir)).filter((f) => f.endsWith('.json') && f !== 'index.json').sort();
  const decks = [];
  for (const file of files) {
    const deck = validateDeck(JSON.parse(await readFile(path.join(dir, file), 'utf8')), { source: file });
    if (`${deck.id}.json` !== file) throw new Error(`${file}: file name must be "${deck.id}.json"`);
    decks.push({
      id: deck.id,
      file,
      title: deck.title,
      description: deck.description || '',
      tags: deck.tags || [],
      count: deck.questions.length,
    });
  }
  const rank = (id) => {
    const i = PREFERRED_ORDER.indexOf(id);
    return i < 0 ? PREFERRED_ORDER.length : i;
  };
  decks.sort((a, b) => rank(a.id) - rank(b.id) || a.title.localeCompare(b.title));
  return { schema: CATALOG_SCHEMA, decks };
}

export async function writeCatalog(dir) {
  const catalog = await buildCatalog(dir);
  await writeFile(path.join(dir, 'index.json'), `${JSON.stringify(catalog, null, 2)}\n`);
  return catalog;
}

if (import.meta.url === pathToFileURL(process.argv[1]).href) {
  const dir = process.argv[2] || 'site/decks';
  const c = await writeCatalog(dir);
  console.log(`Wrote ${path.join(dir, 'index.json')} with ${c.decks.length} decks.`);
}
