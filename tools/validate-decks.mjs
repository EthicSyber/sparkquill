#!/usr/bin/env node
/**
 * Validate every deck in site/decks and check that index.json is up to date.
 * Used by CI and `npm run validate`. Exit code 1 on any problem.
 */
import { readFile } from 'node:fs/promises';
import path from 'node:path';
import { buildCatalog } from './catalog.mjs';
import { validateCatalog } from '../site/assets/js/core/schema.js';
import { isSparkQuillError } from '../site/assets/js/core/errors.js';

const dir = process.argv[2] || 'site/decks';
try {
  const expected = await buildCatalog(dir);
  const actual = validateCatalog(JSON.parse(await readFile(path.join(dir, 'index.json'), 'utf8')));
  const norm = (c) => JSON.stringify(c.decks.map(({ id, file, title, count }) => ({ id, file, title, count })));
  if (norm(expected) !== norm(actual)) {
    console.error('✗ site/decks/index.json is out of date. Run: npm run catalog');
    process.exit(1);
  }
  const total = expected.decks.reduce((n, d) => n + d.count, 0);
  console.log(`✓ ${expected.decks.length} decks, ${total} questions, catalog up to date.`);
} catch (err) {
  console.error(`✗ ${isSparkQuillError(err) ? err.userMessage : err.message}`);
  process.exit(1);
}
