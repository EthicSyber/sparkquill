/**
 * Exam topics: which questions and labs cover which topic of an exam, and how far you are in each.
 * The build writes exams/index.json and one file per exam from exams/ (see sparkquill.exams, which
 * checks them). No DOM.
 *
 * Everything is worked out from what the browser keeps anyway: the card of each question
 * (core/study.js) and the cleared labs in the profile. Only the levels you reached are saved, so
 * new questions in a topic lower its bars but never take a level away.
 */
import { DeckLoadError, ErrorCode, ExamTopicsError } from './errors.js';
import { fetchJson, loadCatalog, loadDeck } from './decks.js';
import { TOPIC_LEVELS } from './gamify.js';
import { isPlainObject } from './schema.js';
import { awardTopics, loadProfile } from './storage.js';
import { loadCards } from './study.js';

export const EXAM_FORMAT = 'sparkquill.exam/1';
export const EXAMS_FORMAT = 'sparkquill.exams/1';
export const TOPIC_PREFIX = 'topic:';
export const EXAM_PREFIX = 'exam:';
/** A topic is understood, or mastered, when this share of its questions is. */
export const ENOUGH = 80;
/** From this memory box on, a question was right again on a later day. */
export const STRONG_BOX = 3;

const isStrings = (v) => Array.isArray(v) && v.every((s) => typeof s === 'string');

function isTopic(t) {
  return (
    isPlainObject(t) &&
    typeof t.id === 'string' &&
    typeof t.title === 'string' &&
    isPlainObject(t.questions) &&
    Object.values(t.questions).every(isStrings) &&
    (t.labs === undefined || isStrings(t.labs)) &&
    (t.guides === undefined || isStrings(t.guides))
  );
}

/** The index: every exam with the decks and labs it uses. */
export async function loadExams({ base = 'exams/', ...opts } = {}) {
  const raw = await fetchJson(`${base}index.json`, opts);
  if (!isPlainObject(raw) || raw.schema !== EXAMS_FORMAT || !Array.isArray(raw.exams)) throw new ExamTopicsError('The list of exams is damaged.');
  return raw.exams;
}

/** The domains and topics of one exam. */
export async function loadExam(id, { base = 'exams/', exams = null, ...opts } = {}) {
  const entry = (exams ?? (await loadExams({ base, ...opts }))).find((e) => e.id === id);
  if (!entry)
    throw new DeckLoadError(`There are no topics for an exam called "${id}".`, {
      code: ErrorCode.DECK_NOT_FOUND,
      hint: 'Pick an exam on the topic progress page.',
    });
  const raw = await fetchJson(`${base}${entry.file}`, opts);
  const isFine =
    isPlainObject(raw) &&
    raw.schema === EXAM_FORMAT &&
    raw.id === id &&
    Array.isArray(raw.domains) &&
    raw.domains.every((d) => isPlainObject(d) && Array.isArray(d.topics) && d.topics.length && d.topics.every(isTopic));
  if (!isFine) throw new ExamTopicsError(`The topics of ${entry.name} are damaged.`);
  return { ...raw, name: entry.name, title: entry.title };
}

/** The domains the exam asks about: the ones with a weight, or all of them when none has one. */
export function examDomains(exam) {
  const weighted = exam.domains.filter((d) => d.weight);
  return weighted.length ? weighted : exam.domains;
}

const percent = (n, of) => (of ? Math.floor((n * 100) / of) : 0);

/**
 * How far you are in one topic: counts, the three bars in percent, and the level (0 to 3).
 * @param {object} cards    loadCards(store)
 * @param {string[]} cleared  Ids of cleared labs, from the profile.
 */
export function topicProgress(topic, cards, cleared) {
  const labs = topic.labs ?? [];
  const out = { total: 0, seen: 0, right: 0, strong: 0, labs: labs.length, labsDone: labs.filter((id) => cleared.includes(id)).length };
  for (const [deckId, ids] of Object.entries(topic.questions)) {
    const deck = Object.hasOwn(cards, deckId) ? cards[deckId] : {};
    for (const id of ids) {
      const card = Object.hasOwn(deck, id) ? deck[id] : null;
      out.total += 1;
      if (!card) continue;
      out.seen += 1;
      if (card.recent.endsWith('1')) out.right += 1;
      if (card.box >= STRONG_BOX) out.strong += 1;
    }
  }
  out.covered = percent(out.seen + out.labsDone, out.total + out.labs);
  out.understood = percent(out.right, out.total);
  out.mastered = percent(out.strong, out.total);
  out.level = out.covered < 100 ? 0 : out.mastered >= ENOUGH ? 3 : out.understood >= ENOUGH ? 2 : 1;
  return out;
}

const lowest = (levels) => (levels.length ? Math.min(...levels) : 0);

/**
 * Every topic with its progress, and the medals that follow. `saved` holds the levels reached
 * before (profile.topics). A domain has the lowest level of its topics and an exam the lowest of
 * the domains it asks about. The bars of the exam use the weights of its domains.
 */
export function examProgress(exam, cards, cleared, saved = {}) {
  const asked = examDomains(exam);
  const domains = exam.domains.map((domain) => {
    const topics = domain.topics.map((topic) => {
      const now = topicProgress(topic, cards, cleared);
      const key = `${exam.id}/${topic.id}`;
      return { ...topic, key, now, level: Math.max(now.level, Object.hasOwn(saved, key) ? saved[key] : 0) };
    });
    const mean = (bar) => topics.reduce((n, t) => n + t.now[bar], 0) / topics.length;
    return {
      id: domain.id,
      title: domain.title,
      weight: domain.weight ?? null,
      isAsked: asked.includes(domain),
      topics,
      level: lowest(topics.map((t) => t.level)),
      bars: { covered: mean('covered'), understood: mean('understood'), mastered: mean('mastered') },
    };
  });
  const counted = domains.filter((d) => d.isAsked);
  const share = (d) => d.weight ?? 1;
  const all = counted.reduce((n, d) => n + share(d), 0);
  const bar = (name) => Math.floor(counted.reduce((n, d) => n + d.bars[name] * share(d), 0) / all);
  const levels = counted.flatMap((d) => d.topics.map((t) => t.level));
  return {
    domains,
    level: lowest(levels),
    bars: { covered: bar('covered'), understood: bar('understood'), mastered: bar('mastered') },
    topics: levels.length,
    reached: TOPIC_LEVELS.map((_, i) => levels.filter((n) => n > i).length),
  };
}

/** The topics of `exam` that are at a higher level now than in `saved`: [{ key, title, level, exam }]. */
export function newLevels(exam, cards, cleared, saved) {
  return examProgress(exam, cards, cleared, saved)
    .domains.flatMap((d) => d.topics)
    .filter((t) => t.level > (Object.hasOwn(saved, t.key) ? saved[t.key] : 0))
    .map((t) => ({ key: t.key, title: t.title, level: t.level, exam: exam.name }));
}

/** Save the levels reached in these exams. Returns { award, reached }, or null when nothing is new. */
export function saveLevels(store, exams) {
  const profile = loadProfile(store);
  const cards = loadCards(store);
  const reached = exams.flatMap((exam) => newLevels(exam, cards, profile.cleared, profile.topics));
  if (!reached.length) return null;
  return { reached, award: awardTopics(store, Object.fromEntries(reached.map((t) => [t.key, t.level]))) };
}

/** After a run or a lab: check the exams that use one of these decks or labs. */
export async function checkTopics(store, { deckIds = [], labIds = [] }, opts = {}) {
  const exams = await loadExams(opts);
  const touched = exams.filter((e) => e.decks.some((d) => deckIds.includes(d)) || e.labs.some((l) => labIds.includes(l)));
  return saveLevels(store, await Promise.all(touched.map((e) => loadExam(e.id, { exams, ...opts }))));
}

/** The questions of some topics, from all their decks. Each keeps a `source`, like in a study run. */
async function collect(topics, { category = null, store, ...opts }) {
  const catalog = await loadCatalog(opts);
  const ids = [...new Set(topics.flatMap((t) => Object.keys(t.questions)))];
  const decks = new Map(await Promise.all(ids.map(async (id) => [id, (await loadDeck(id, { store, catalog, ...opts })).deck])));
  return topics.flatMap((topic) =>
    Object.entries(topic.questions).flatMap(([deckId, list]) => {
      const deck = decks.get(deckId);
      const byId = new Map(deck.questions.map((q) => [q.id, q]));
      return list
        .filter((id) => byId.has(id))
        .map((id) => ({
          ...byId.get(id),
          id: `${deckId}/${id}`,
          source: { deckId, id, title: deck.title },
          ...(category ? { category: category(topic) } : {}),
        }));
    }),
  );
}

/**
 * The deck behind "topic:ccna/1.1" (one topic) or "exam:ccna" (every topic the exam asks about,
 * by domain, with a mock exam when the file describes one). Mirrors topic_deck and exam_deck.
 */
export async function loadTopicDeck(id, opts) {
  const isWhole = id.startsWith(EXAM_PREFIX);
  const [examId, topicId] = id.slice(id.indexOf(':') + 1).split('/');
  const exam = await loadExam(examId, { timeoutMs: opts.timeoutMs, fetchImpl: opts.fetchImpl });
  if (!isWhole) {
    const topic = exam.domains.flatMap((d) => d.topics).find((t) => t.id === topicId);
    if (!topic)
      throw new DeckLoadError(`${exam.name} has no topic "${topicId}".`, { code: ErrorCode.DECK_NOT_FOUND, hint: 'Pick one on the topic progress page.' });
    return { id, title: topic.title, description: '', tags: [exam.id], questions: await collect([topic], opts) };
  }
  const asked = examDomains(exam);
  const domainOf = new Map(asked.flatMap((d) => d.topics.map((t) => [t, d.title])));
  const { mock } = exam;
  return {
    id,
    title: `${exam.name}: every topic`,
    description: '',
    tags: [exam.id],
    questions: await collect([...domainOf.keys()], { ...opts, category: (t) => domainOf.get(t) }),
    ...(mock
      ? { exam: { questions: mock.questions, minutes: mock.minutes, note: mock.note, domains: asked.map((d) => ({ category: d.title, weight: d.weight })) } }
      : {}),
  };
}
