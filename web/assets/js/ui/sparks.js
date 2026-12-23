/**
 * Soft spark effects: embers behind the home page heading, and one short burst
 * when a run earns a badge or a rank. Decoration only: hidden from screen
 * readers, never clickable, and off when the device asks for reduced motion.
 * The movement itself is CSS (see "sparks" in sparkquill.css).
 */
import { h } from './dom.js';

const EMBERS = 16;
const BURST = 12;

const between = (min, max) => min + Math.random() * (max - min);

/** True when the device asks for less motion. */
export function prefersStill() {
  return window.matchMedia('(prefers-reduced-motion: reduce)').matches;
}

/** Call `onChange(visible)` as `el` enters and leaves the screen. */
function watch(el, onChange) {
  if (!('IntersectionObserver' in window)) {
    onChange(true);
    return;
  }
  new IntersectionObserver((entries) => onChange(entries[entries.length - 1].isIntersecting)).observe(el);
}

/** Put slow, faint embers behind the content of `host`. They rest while off screen. */
export function addEmbers(host) {
  if (prefersStill()) return;
  const field = h(
    'div',
    { class: 'embers', 'aria-hidden': 'true' },
    Array.from({ length: EMBERS }, (_, i) => {
      const seconds = between(11, 20);
      return h('span', {
        class: ['ember', i % 3 === 2 && 'ember--magenta'],
        style: {
          // One ember per column, so they never bunch up.
          left: `${((i + between(0.1, 0.9)) / EMBERS) * 100}%`,
          '--size': `${between(2.5, 4.5).toFixed(1)}px`,
          '--drift': `${between(-2.5, 2.5).toFixed(2)}rem`,
          '--peak': between(0.45, 0.85).toFixed(2),
          'animation-duration': `${seconds.toFixed(1)}s`,
          // A negative delay starts each ember part of the way up.
          'animation-delay': `${(-between(0, seconds)).toFixed(1)}s`,
        },
      });
    }),
  );
  host.prepend(field);
  watch(field, (visible) => field.classList.toggle('is-resting', !visible));
}

/** A burst that plays once, when it is first seen. Returns null when motion is off. */
export function sparkBurst() {
  if (prefersStill()) return null;
  const burst = h(
    'span',
    { class: 'burst', 'aria-hidden': 'true' },
    Array.from({ length: BURST }, (_, i) => {
      const angle = ((i + between(-0.3, 0.3)) / BURST) * Math.PI * 2;
      const reach = between(1.4, 3);
      return h('span', {
        class: ['burst__spark', i % 3 === 1 && 'burst__spark--magenta', i % 3 === 2 && 'burst__spark--amber'],
        style: { '--x': `${(Math.cos(angle) * reach).toFixed(2)}rem`, '--y': `${(Math.sin(angle) * reach).toFixed(2)}rem` },
      });
    }),
  );
  watch(burst, (visible) => {
    if (visible) burst.classList.add('is-lit');
  });
  return burst;
}
