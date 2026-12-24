/** XP, ranks, badges and streaks must score exactly like src/sparkquill/gamify.py. */
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import {
  BADGES,
  badgeInfo,
  localDay,
  mergeProfiles,
  newProfile,
  normaliseProfile,
  rank,
  recordAchievements,
  recordLab,
  recordLesson,
  recordQuiz,
  recordSpeedrun,
  recordTopics,
  streakDays,
} from '../../web/assets/js/core/gamify.js';
import { InvalidArgumentError } from '../../web/assets/js/core/errors.js';

const fixture = JSON.parse(await readFile(new URL('../fixtures/gamify.json', import.meta.url), 'utf8'));

test('a run of labs and quizzes earns the same XP, badges and streaks as Python', () => {
  let profile = newProfile();
  assert.ok(fixture.steps.length >= 10);
  for (const step of fixture.steps) {
    const [kind, ...args] = step.event;
    let award;
    if (kind === 'lab') {
      const [name, results, seconds, today] = args;
      [profile, award] = recordLab(profile, fixture.labs[name], results, seconds, today);
    } else if (kind === 'lesson') {
      const [key, today] = args;
      [profile, award] = recordLesson(profile, key, today);
    } else if (kind === 'speedrun') {
      [profile, award] = recordSpeedrun(profile, ...args);
    } else if (kind === 'achievements') {
      [profile, award] = recordAchievements(profile, ...args);
    } else if (kind === 'topics') {
      [profile, award] = recordTopics(profile, ...args);
    } else {
      const [correct, total, today] = args;
      [profile, award] = recordQuiz(profile, correct, total, today);
    }
    assert.deepEqual(award, step.award, JSON.stringify(step.event));
    assert.deepEqual(profile, step.profile, JSON.stringify(step.event));
  }
});

test('a bad list of topic levels is refused', () => {
  for (const bad of [null, [], { ccna: 1 }, { 'ccna/1.1': 0 }, { 'ccna/1.1': 4 }, { 'ccna/1.1': true }]) {
    assert.throws(() => recordTopics(newProfile(), bad), InvalidArgumentError);
  }
});

test('damaged profiles are cleaned the same way', () => {
  for (const { raw, profile } of fixture.normalise) assert.deepEqual(normaliseProfile(raw), profile, JSON.stringify(raw));
});

test('a streak ends after a day without studying', () => {
  for (const c of fixture.streaks) assert.equal(streakDays({ version: 1, streak: c.streak }, c.today), c.days, JSON.stringify(c));
});

test('ranks match', () => {
  for (const { xp, rank: expected } of fixture.ranks) assert.deepEqual(rank(xp), expected, String(xp));
});

test('recording never changes the profile passed in', () => {
  const before = newProfile();
  const copy = JSON.parse(JSON.stringify(before));
  recordQuiz(before, 5, 5, '2026-12-20');
  assert.deepEqual(before, copy);
});

test('lesson keys are checked', () => {
  for (const bad of ['', 'nope', 'A/b', 'a/b/c', `a/${'x'.repeat(70)}`, 5]) {
    assert.throws(() => recordLesson(newProfile(), bad, '2026-12-20'), InvalidArgumentError);
  }
});

test('badges and the local day', () => {
  assert.equal(badgeInfo(BADGES[0][0]).name, BADGES[0][1]);
  assert.throws(() => badgeInfo('nope'), InvalidArgumentError);
  assert.equal(localDay(new Date(2026, 0, 5, 23, 59)), '2026-01-05');
});

test('a bad day counts as today (kept out of the shared fixture, which must not depend on the date)', () => {
  for (const bad of ['not-a-day', '2026-02-30', '', null]) {
    const [p] = recordQuiz(newProfile(), 5, 5, bad);
    assert.equal(p.streak.last, localDay());
    assert.equal(p.streak.days, 1);
  }
});

test('profile merges match Python (fixtures/gamify.json)', () => {
  assert.ok(fixture.merge.length >= 5);
  for (const { current, incoming, profile } of fixture.merge) assert.deepEqual(mergeProfiles(current, incoming), profile, JSON.stringify([current, incoming]));
});
