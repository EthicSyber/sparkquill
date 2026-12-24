/** Modal dialogs. The browser's own <dialog> keeps the focus inside, closes on Esc and gives the focus back. */
import { h } from './dom.js';

/** True while a dialog is open: shortcuts of the page behind it must wait. */
export const isDialogOpen = () => document.querySelector('dialog[open]') !== null;

/** Open a dialog with a title, a Close button and `children`. It is removed when it closes. */
export function openDialog(title, ...children) {
  const close = () => dialog.close();
  const dialog = h(
    'dialog',
    { class: 'dialog', 'aria-labelledby': 'dialog-title', tabindex: '-1' },
    h(
      'div',
      { class: 'dialog__head' },
      h('h2', { id: 'dialog-title' }, title),
      h('button', { class: 'btn btn--ghost btn--small', type: 'button', onclick: close }, 'Close'),
    ),
    children,
  );
  dialog.addEventListener('close', () => dialog.remove());
  dialog.addEventListener('keydown', (event) => event.stopPropagation()); // the page behind has keys too
  dialog.addEventListener('click', (event) => {
    if (event.target !== dialog) return;
    const box = dialog.getBoundingClientRect(); // a click beside the box is on its backdrop
    if (event.clientX < box.left || event.clientX > box.right || event.clientY < box.top || event.clientY > box.bottom) close();
  });
  document.body.append(dialog);
  dialog.showModal();
  return dialog;
}
