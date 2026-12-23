/** Undo and redo for a builder: whole states as JSON, with one step for a burst of typing. No DOM. */

/**
 * @param {object} state  The state to start from (anything JSON can hold).
 * @param {{limit?: number, mergeMs?: number}} [options]  How many steps to keep, and how long a pause in typing starts a new one.
 */
export function createHistory(state, { limit = 100, mergeMs = 1000 } = {}) {
  let present = JSON.stringify(state);
  let past = [];
  let future = [];
  let lastKey = null;
  let lastAt = 0;

  const step = (from, to) => {
    if (!from.length) return null;
    to.push(present);
    present = from.pop();
    lastKey = null;
    return JSON.parse(present);
  };

  return {
    get canUndo() {
      return past.length > 0;
    },
    get canRedo() {
      return future.length > 0;
    },
    /** Remember a change. Changes with the same `key` (one text field) close together become one step. */
    record(next, { key = null, now = Date.now() } = {}) {
      const text = JSON.stringify(next);
      if (text === present) return;
      const merge = key !== null && key === lastKey && now - lastAt < mergeMs;
      if (!merge) past = [...past, present].slice(-limit);
      present = text;
      future = [];
      lastKey = key;
      lastAt = now;
    },
    /** Take over a change that is not a step of its own, such as the id a save gave the deck. */
    amend(next) {
      present = JSON.stringify(next);
    },
    /** The state before the last step, or null. */
    undo: () => step(past, future),
    /** The state the last undo left, or null. */
    redo: () => step(future, past),
  };
}
