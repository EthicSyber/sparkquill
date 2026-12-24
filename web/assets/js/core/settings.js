/**
 * How the site looks and listens: the color theme, and whether single keys work as shortcuts.
 * Saved per browser as { theme, keys }, both optional. No DOM; ui/theme.js puts a theme on the page.
 */
import { isPlainObject } from './schema.js';
import { Keys } from './storage.js';

/** Theme ids are permanent (they are saved). Each one is a [data-theme] block in sparkquill.css. */
export const THEMES = Object.freeze([
  { id: 'neon', name: 'Neon Grid', text: 'Cyan and magenta on midnight blue. The original.' },
  { id: 'synthwave', name: 'Synthwave', text: 'Hot pink and cyan on deep purple.' },
  { id: 'phosphor', name: 'Green Phosphor', text: 'Green on black, like an old monitor.' },
  { id: 'amber', name: 'Amber Terminal', text: 'Warm amber on brown and black.' },
  { id: 'ice', name: 'Black Ice', text: 'Cold blue and white.' },
  { id: 'ultraviolet', name: 'Ultraviolet', text: 'Violet and lime on near black.' },
  { id: 'hazard', name: 'Hazard', text: 'Warning-sign yellow, cyan and orange.' },
  { id: 'contrast', name: 'High Contrast', text: 'White on black, bright edges, no glow.' },
]);

const DEFAULTS = Object.freeze({ theme: 'neon', keys: true });

const isRight = {
  theme: (v) => THEMES.some((t) => t.id === v),
  keys: (v) => typeof v === 'boolean',
};

/** Only the settings that are known and make sense. */
export function cleanSettings(raw) {
  if (!isPlainObject(raw)) return {};
  return Object.fromEntries(Object.keys(isRight).flatMap((k) => (isRight[k](raw[k]) ? [[k, raw[k]]] : [])));
}

/** The saved settings, with the defaults for what was never chosen. */
export function loadSettings(store) {
  return { ...DEFAULTS, ...cleanSettings(store.get(Keys.settings, null)) };
}

/** Save the settings in `change` and keep the others. */
export function saveSettings(store, change) {
  store.set(Keys.settings, { ...cleanSettings(store.get(Keys.settings, null)), ...cleanSettings(change) });
}
