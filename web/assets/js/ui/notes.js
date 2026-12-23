/**
 * Render a note's Markdown (core/notemd.js) as DOM nodes. Every string goes in
 * as text; links open in a new tab without a referrer.
 */
import { h } from './dom.js';
import { parseNote } from '../core/notemd.js';

function inline(tokens) {
  return tokens.map((tok) => {
    switch (tok.t) {
      case 'br':
        return h('br');
      case 'code':
        return h('code', {}, tok.text);
      case 'strong':
        return h('strong', {}, inline(tok.children));
      case 'em':
        return h('em', {}, inline(tok.children));
      case 'link':
        return h('a', { href: tok.href, target: '_blank', rel: 'noopener noreferrer nofollow' }, inline(tok.children));
      default:
        return tok.text;
    }
  });
}

function block(b) {
  switch (b.type) {
    case 'h':
      return h(`h${b.level + 3}`, { class: 'note-md__heading' }, inline(b.inline));
    case 'quote':
      return h('blockquote', {}, h('p', {}, inline(b.inline)));
    case 'code':
      return h('pre', { class: 'note-md__code' }, h('code', b.lang ? { class: `lang-${b.lang}` } : {}, b.text));
    case 'ul':
      return h(
        'ul',
        {},
        b.items.map((item) => h('li', {}, inline(item))),
      );
    case 'ol':
      return h(
        'ol',
        b.start ? { start: String(b.start) } : {},
        b.items.map((item) => h('li', {}, inline(item))),
      );
    default:
      return h('p', {}, inline(b.inline));
  }
}

/** A note as a <div class="rich note-md …">. */
export function noteView(text, className = 'notes__text') {
  return h('div', { class: ['rich', 'note-md', className] }, parseNote(text).map(block));
}
