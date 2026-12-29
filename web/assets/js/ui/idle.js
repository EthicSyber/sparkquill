/** Work that can wait until the page is ready, so that a slow phone can use it sooner. */

const IDLE_MS = 5;

/** Run each of `jobs` when the browser has nothing better to do, a few at a time. Returns a function that calls off the rest. */
export function whenIdle(jobs) {
  const queue = [...jobs];
  let timer;
  const isSupported = 'requestIdleCallback' in window; // not in Safari
  const plan = () => {
    if (queue.length) timer = isSupported ? requestIdleCallback(work) : setTimeout(work, 50);
  };
  const work = () => {
    const end = performance.now() + IDLE_MS;
    do queue.shift()();
    while (queue.length && performance.now() < end);
    plan();
  };
  plan();
  return () => (isSupported ? cancelIdleCallback(timer) : clearTimeout(timer));
}

/** Lets the browser draw and answer a tap before the work goes on. */
export const nextTask = () => new Promise((resolve) => setTimeout(resolve, 0));
