/**
 * The door to the math core. Only pages that show questions need it, and it is
 * large, so nothing here loads it: those pages import math/kit.js, which puts it
 * in place. Elsewhere (the lists of quizzes, the menu) mathKit() is null, and a
 * formula reads as code.
 */
import { InvalidArgumentError } from './errors.js';

let kit = null;

export function provideMathKit(made) {
  kit = made;
}

/** The math core, or null on a page without it. */
export const mathKit = () => kit;

/** The math core, for work that can't be done without it. */
export function needMathKit() {
  if (!kit) throw new InvalidArgumentError('This page does not load the math tools (core/math/kit.js).');
  return kit;
}
