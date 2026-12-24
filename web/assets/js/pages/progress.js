/** Exam topics (progress.html?exam=<tag>): how much of each topic is covered, understood and mastered. */
import { boot } from '../ui/shell.js';
import { h, mount, $, param } from '../ui/dom.js';
import { medal, topicPanel } from '../ui/profile.js';
import { toastError } from '../ui/fault.js';
import { loadCatalog } from '../core/decks.js';
import { EXAM_PREFIX, TOPIC_PREFIX, examProgress, loadExam, loadExams, saveLevels } from '../core/exams.js';
import { TOPIC_LEVELS } from '../core/gamify.js';
import { loadLabCatalog } from '../core/lab.js';
import { SITE_NAME } from '../core/site.js';
import { loadProfile } from '../core/storage.js';
import { loadCards } from '../core/study.js';

const BARS = ['covered', 'understood', 'mastered'];
const play = (id) => `play.html?deck=${encodeURIComponent(id)}`;

boot(async ({ store }) => {
  const stage = $('#stage');
  const exams = await loadExams();
  if (!exams.length) {
    mount(stage, h('p', { class: 'empty' }, 'No exam has its topics listed yet.'));
    return;
  }
  const labs = await loadLabCatalog().catch(() => null);
  const labTitles = new Map((labs?.labs ?? []).map((l) => [l.id, l.title]));
  const catalog = await loadCatalog().catch(() => null);
  const guidesOf = new Map((catalog?.decks ?? []).map((d) => [d.id, d.guides ?? []]));
  const guideTitles = new Map([...guidesOf.values()].flat().map((g) => [g.url, g.title]));

  const picker = h(
    'select',
    { name: 'exam' },
    exams.map((e) => h('option', { value: e.id }, e.title)),
  );
  const news = h('div', { 'aria-live': 'polite' });
  const body = h('div');
  mount(stage, h('label', { class: 'field topic-exam' }, h('span', { class: 'field__label' }, 'Exam'), picker), news, body);

  const bar = (name, value, label) =>
    h(
      'div',
      { class: 'bar topic-bar' },
      h('span', { class: 'bar__label' }, name),
      h(
        'span',
        { class: 'bar__track', role: 'progressbar', 'aria-label': label, 'aria-valuemin': '0', 'aria-valuemax': '100', 'aria-valuenow': String(value) },
        h('span', { class: ['bar__fill', `topic-bar__${name.toLowerCase()}`], style: { width: `${value}%` } }),
      ),
      h('span', { class: 'bar__value' }, `${value}%`),
    );
  const bars = (values, title) => BARS.map((key, i) => bar(TOPIC_LEVELS[i][0], Math.floor(values[key]), `${title}: ${key}`));

  function topicItem(topic) {
    const { now } = topic;
    const left = now.total - now.seen;
    return h(
      'li',
      { class: 'topic', id: `topic-${topic.id}` },
      h('div', { class: 'topic__head' }, h('h3', { class: 'topic__title' }, topic.title), medal(topic.level)),
      h('div', { class: 'topic__bars' }, bars(now, topic.title)),
      h(
        'p',
        { class: 'muted topic__counts' },
        `${now.seen} of ${now.total} questions answered, ${now.right} right last time${now.labs ? ` · ${now.labsDone} of ${now.labs} lab${now.labs === 1 ? '' : 's'} cleared` : ''}`,
      ),
      h(
        'div',
        { class: 'topic__links' },
        h(
          'a',
          { class: 'btn btn--small', href: play(`${TOPIC_PREFIX}${topic.key}`) },
          left === now.total ? 'Start' : 'Practise',
          h('span', { class: 'visually-hidden' }, ` ${topic.title}`),
        ),
        (topic.labs ?? []).map((id) => h('a', { class: 'topic__lab', href: `terminal.html?lab=${encodeURIComponent(id)}` }, `Lab: ${labTitles.get(id) ?? id}`)),
        (topic.guides ?? [])
          .map((id) => `academy/${id}.html`)
          .filter((url) => guideTitles.has(url))
          .map((url) => h('a', { class: 'topic__guide', href: url }, `Guide: ${guideTitles.get(url)}`)),
      ),
    );
  }

  function draw(exam) {
    const profile = loadProfile(store);
    const all = examProgress(exam, loadCards(store), profile.cleared, profile.topics);
    const guides = [
      ...new Map(
        exams
          .find((e) => e.id === exam.id)
          .decks.flatMap((d) => guidesOf.get(d) ?? [])
          .map((g) => [g.url, g]),
      ).values(),
    ];
    document.title = `${exam.name} topics · ${SITE_NAME}`;
    mount(
      body,
      h(
        'section',
        { class: 'panel topic-total' },
        h('div', { class: 'topic__head' }, h('h2', { class: 'panel__title' }, `${exam.name} ${exam.version}`), medal(all.level)),
        bars(all.bars, exam.name),
        h(
          'p',
          { class: 'muted' },
          `Of ${all.topics} topics: ${TOPIC_LEVELS.map(([name], i) => `${all.reached[i]} ${name.toLowerCase()}`).join(' · ')}.${exam.domains.some((d) => d.weight) ? ' The bars count each domain by its weight in the exam.' : ''}`,
        ),
        h(
          'div',
          { class: 'topic__links' },
          h('a', { class: 'btn btn--primary btn--small', href: play(`${EXAM_PREFIX}${exam.id}`) }, exam.mock ? 'All topics and mock exam' : 'All topics'),
          h('a', { href: exam.source, rel: 'noopener' }, 'Official topic list'),
        ),
        guides.length
          ? h(
              'details',
              { class: 'guides' },
              h('summary', {}, `Study guides (${guides.length})`),
              h(
                'ul',
                {},
                guides.map((g) => h('li', {}, h('a', { href: g.url }, g.title))),
              ),
            )
          : null,
      ),
      all.domains.map((d) =>
        h(
          'section',
          { class: 'topic-domain' },
          h(
            'div',
            { class: 'topic__head' },
            h(
              'h2',
              { class: 'section-title' },
              d.title,
              h('span', { class: 'muted topic-domain__weight' }, d.weight ? ` ${d.weight}%` : d.isAsked ? '' : ' not in this version'),
            ),
            medal(d.level),
          ),
          h('ul', { class: 'topics' }, d.topics.map(topicItem)),
        ),
      ),
    );
  }

  async function show(id) {
    const exam = await loadExam(id, { exams });
    // Answers given in a run that was never finished count too, so look for new levels here as well.
    const gained = saveLevels(store, [exam]);
    mount(news, gained ? topicPanel(gained, { link: false }) : null);
    draw(exam);
  }

  const wanted = param('exam');
  picker.value = exams.some((e) => e.id === wanted) ? wanted : exams[0].id;
  picker.addEventListener('change', () => {
    history.replaceState(null, '', `?exam=${encodeURIComponent(picker.value)}`);
    show(picker.value).catch(toastError);
  });
  await show(picker.value);
});
