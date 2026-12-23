/**
 * Drag to reorder, with a mouse, a finger or a pen. Give people buttons for the same thing:
 * a drag can't be done from a keyboard.
 */
import { h } from './dom.js';

const EDGE = 90; // px from the top or bottom of the window where the page starts to scroll
const SPEED = 14; // px per frame at the very edge

/**
 * @param {HTMLElement} list  Holds the items. Gets the class `is-sorting` during a drag.
 * @param {{item: string, handle: string, onMove: (from: number, to: number) => void}} options
 */
export function makeSortable(list, { item, handle, onMove }) {
  list.addEventListener('pointerdown', (start) => {
    const grip = start.target.closest(handle);
    if (!grip || start.button !== 0) return;
    start.preventDefault();
    const items = [...list.querySelectorAll(item)];
    const dragged = grip.closest(item);
    const from = items.indexOf(dragged);
    const line = h('div', { class: 'drop-line', 'aria-hidden': 'true' });
    let y = start.clientY;
    let to = from;
    let frame = 0;

    // The items may shrink while sorting: keep the dragged one under the pointer.
    list.classList.add('is-sorting');
    dragged.classList.add('is-dragging');
    list.append(line);
    window.scrollBy({ top: grip.getBoundingClientRect().top + grip.offsetHeight / 2 - y, behavior: 'instant' });

    const place = () => {
      const boxes = items.map((el) => el.getBoundingClientRect());
      const slot = boxes.filter((box) => box.top + box.height / 2 < y).length;
      to = slot > from ? slot - 1 : slot;
      const top = slot < boxes.length ? boxes[slot].top : boxes.at(-1).bottom;
      line.style.setProperty('top', `${top - list.getBoundingClientRect().top}px`);
    };
    const tick = () => {
      const above = EDGE - y;
      const below = y - (window.innerHeight - EDGE);
      const push = Math.min(1, Math.max(above, below, 0) / EDGE);
      if (push) window.scrollBy({ top: (above > below ? -1 : 1) * push * SPEED, behavior: 'instant' });
      place();
      frame = requestAnimationFrame(tick);
    };
    const move = (event) => {
      if (event.pointerId === start.pointerId) y = event.clientY;
    };
    const stop = (event) => {
      if (event.type === 'keydown' ? event.key !== 'Escape' : event.pointerId !== start.pointerId) return;
      if (event.type === 'pointerup') place();
      cancelAnimationFrame(frame);
      for (const [type, fn] of listeners) window.removeEventListener(type, fn);
      line.remove();
      list.classList.remove('is-sorting');
      dragged.classList.remove('is-dragging');
      if (event.type === 'pointerup' && to !== from) onMove(from, to);
      else dragged.scrollIntoView({ block: 'nearest' });
    };
    const listeners = [
      ['pointermove', move],
      ['pointerup', stop],
      ['pointercancel', stop],
      ['keydown', stop],
    ];
    for (const [type, fn] of listeners) window.addEventListener(type, fn);
    tick();
  });
}
