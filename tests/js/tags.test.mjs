/** Tags mean the same in the browser as in Python (tests/fixtures/tags.json), and the filters built on them. */
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { describeTag, examNames, fits, hasTag, options, sortTags, tagWords } from '../../web/assets/js/core/tags.js';

const CASES = JSON.parse(readFileSync(new URL('../fixtures/tags.json', import.meta.url), 'utf8'));

test('tags sort, match and read as they do in Python', () => {
  for (const c of CASES) {
    assert.deepEqual(sortTags(c.tags), c.sorted);
    assert.deepEqual(examNames(c.tags), c.exams);
    assert.deepEqual(c.tags.map(describeTag), c.about);
    assert.deepEqual(
      c.wanted.filter((w) => hasTag(c.tags, w)),
      c.under,
    );
  }
});

test('a choice in one group narrows the counts of the others', () => {
  const lists = [['routing', 'cisco-ios', 'ccna', 'ospf'], ['switching', 'cisco-ios', 'ccnp'], ['administration', 'linux'], undefined];
  const counts = (group, picked) => Object.fromEntries(options(lists, group, picked).map((o) => [o.tag, o.count]));
  assert.deepEqual(counts('area'), { networking: 2, switching: 1, routing: 1, 'command-line': 1, administration: 1 });
  assert.deepEqual(counts('exam', { area: 'routing', exam: 'ccnp' }), { ccna: 1, ccnp: 0 });
  assert.deepEqual(counts('topic'), { ospf: 1 });
  assert.equal(fits(lists[0], { area: 'networking', system: 'cisco-ios', exam: '' }), true);
  assert.equal(fits(undefined, { area: 'networking' }), false);
});

test('tags can be searched by label', () => {
  assert.match(tagWords(['cisco-ios', 'security-plus']), /Cisco IOS.*CompTIA Security\+/);
  assert.equal(tagWords(undefined), '');
});
