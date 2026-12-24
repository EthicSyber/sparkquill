/** "Report a problem with this question": the address of a GitHub issue with the details filled in. No DOM. */
import { REPOSITORY } from './site.js';

const NEW_ISSUE = `https://github.com/${REPOSITORY}/issues/new`;
const MAX_PROMPT = 400;

/**
 * Nothing is sent by making the address: GitHub shows the issue as a draft, and the visitor decides.
 * @param {{id: string, title: string}} deck  A published deck.
 * @param {{id: string, prompt: string}} question
 * @param {string} version  The version of the site, e.g. "1.22.3".
 */
export function reportUrl(deck, question, version) {
  const prompt = question.prompt.length > MAX_PROMPT ? `${question.prompt.slice(0, MAX_PROMPT)}…` : question.prompt;
  const quoted = prompt
    .split('\n')
    .map((line) => `> ${line}`)
    .join('\n');
  const body = [
    '**What is wrong?**',
    '',
    '(A wrong answer, a typo, something out of date. A link to a source helps.)',
    '',
    '---',
    '',
    quoted,
    '',
    `Deck: \`${deck.id}\``,
    `Question: \`${question.id}\``,
    `SparkQuill: v${version}`,
  ].join('\n');
  return `${NEW_ISSUE}?${new URLSearchParams({ title: `Question ${question.id} in ${deck.title}`, body })}`;
}
