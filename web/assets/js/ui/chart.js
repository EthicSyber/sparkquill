/**
 * Charts for the data dashboard, drawn as SVG with no library.
 *
 * `chart(result, options)` takes what core/data/table.js `groupRows` returns and
 * picks the form: bars across for categories, columns for a histogram or a short
 * run of time, lines for a longer one. Pointing at a mark, or moving along with the
 * arrow keys, shows its numbers; a click or Enter calls `onPick` with the group.
 * Every label is set as text, so nothing from a file becomes markup.
 */
import { h, mount } from './dom.js';
import { formatNumber, measureLabel, niceStep, OTHER } from '../core/data/table.js';

const NS = 'http://www.w3.org/2000/svg';
/** Categories shown as bars; the table under the chart has the rest. */
export const MAX_BARS = 15;
const ROW = 30;
const PLOT_HEIGHT = 260;

function s(tag, attrs = {}, text) {
  const el = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) if (v !== null && v !== undefined) el.setAttribute(k, String(v));
  if (text !== undefined) el.textContent = text;
  return el;
}

export function compact(n) {
  if (Math.abs(n) >= 10000) return n.toLocaleString('en-US', { notation: 'compact', maximumFractionDigits: 1 });
  return formatNumber(n);
}

const clip = (text, max) => (text.length > max ? `${text.slice(0, max - 1)}…` : text);

/** Round tick values from `lo` to `hi`, always including zero for bars. */
function ticks(lo, hi, count = 4) {
  const step = niceStep((hi - lo) / count || 1);
  const out = [];
  for (let v = Math.floor(lo / step) * step; v < hi + step * 0.999 && out.length < 20; v += step) out.push(Number(v.toPrecision(12)));
  if (out.length < 2) out.push(out[0] + step);
  return out;
}

/** A bar with its outer end rounded and its base square. `side` is where the outer end is. */
function barPath(x, y, w, height, side) {
  const r = Math.min(4, w / 2, height / 2);
  if (side === 'right') return `M${x},${y}h${w - r}a${r},${r} 0 0 1 ${r},${r}v${height - 2 * r}a${r},${r} 0 0 1 ${-r},${r}h${-(w - r)}z`;
  if (side === 'left') return `M${x + w},${y}h${-(w - r)}a${r},${r} 0 0 0 ${-r},${r}v${height - 2 * r}a${r},${r} 0 0 0 ${r},${r}h${w - r}z`;
  if (side === 'top') return `M${x},${y + height}v${-(height - r)}a${r},${r} 0 0 1 ${r},${-r}h${w - 2 * r}a${r},${r} 0 0 1 ${r},${r}v${height - r}z`;
  if (side === 'bottom') return `M${x},${y}v${height - r}a${r},${r} 0 0 0 ${r},${r}h${w - 2 * r}a${r},${r} 0 0 0 ${r},${-r}v${-(height - r)}z`;
  return `M${x},${y}h${w}v${height}h${-w}z`;
}

/**
 * @param {object} result  From groupRows.
 * @param {object} options
 * @param {(name: string) => number} options.slotOf  The colour slot of a series (0 to 4, or 5 for "Other").
 * @param {(group: object) => void} [options.onPick]
 * @param {string} options.title
 * @param {[number, number]} [options.range]  Fixed ends of the value axis of a line, e.g. [0, 100] for percentages.
 * @param {(group: object) => Node[]} [options.describe]  What the tooltip says under the label, instead of the value.
 */
export function chart(result, { slotOf, onPick, title, range = null, describe = null }) {
  const { kind, series, measure } = result;
  const split = series.length > 0;
  const groups = kind === 'bar' ? result.groups.slice(0, MAX_BARS) : result.groups;
  const isLine = kind === 'time' && (groups.length > 45 || (split && groups.length > 1) || measure.op === 'avg' || measure.op === 'median');
  const names = split ? series : [''];
  const classOf = (name) => `viz-c${name ? slotOf(name) : 0}`;
  const valueOf = (g, name) => (name ? g.parts.get(name) : g.value);
  const show = (v) => (v === null || v === undefined ? 'no value' : formatNumber(v));
  const counting = measure.op === 'count';
  const rowCount = (g) => `${formatNumber(g.rows)} row${g.rows === 1 ? '' : 's'}`;

  const tip = h('div', { class: 'viz__tip', 'aria-live': 'polite', hidden: true });
  const plot = h('div', {
    class: 'viz__plot',
    tabindex: '0',
    role: 'group',
    'aria-label': `Chart: ${title}. Use the arrow keys to read the values${onPick ? ', and Enter to filter' : ''}.`,
  });
  const legend = split
    ? h(
        'ul',
        { class: 'viz__legend' },
        series.map((name) => h('li', {}, h('span', { class: `viz__key ${isLine ? 'viz__key--line' : ''} ${classOf(name)}`, 'aria-hidden': 'true' }), name)),
      )
    : null;
  const wrap = h('div', { class: 'viz' }, legend, plot, tip);
  let active = -1;
  let place = () => ({ x: 0, y: 0 });
  let highlight = () => {};
  let nearest = () => -1;

  function select(index) {
    if (index < 0 || index >= groups.length) {
      active = -1;
      tip.hidden = true;
      highlight(-1);
      return;
    }
    if (index !== active) {
      const g = groups[index];
      mount(
        tip,
        h('p', { class: 'viz__tip-title' }, g.label),
        describe ? describe(g) : null,
        describe
          ? null
          : split
            ? h(
                'ul',
                {},
                series
                  .filter((n) => g.parts.get(n))
                  .map((n) =>
                    h(
                      'li',
                      {},
                      h('span', { class: `viz__key viz__key--line ${classOf(n)}`, 'aria-hidden': 'true' }),
                      h('strong', {}, show(g.parts.get(n))),
                      ` ${n}`,
                    ),
                  ),
              )
            : h('p', {}, h('strong', {}, show(g.value)), counting ? ` row${g.rows === 1 ? '' : 's'}` : ` ${measureLabel(measure).toLowerCase()}`),
        !describe && split && counting ? h('p', { class: 'viz__tip-more' }, `${rowCount(g)} in all`) : null,
        counting || describe ? null : h('p', { class: 'viz__tip-more' }, `${split ? `${show(g.value)} overall, ` : ''}from ${rowCount(g)}`),
      );
    }
    active = index;
    tip.hidden = false;
    highlight(index);
    const at = place(index);
    const width = plot.clientWidth;
    const half = tip.offsetWidth / 2;
    tip.style.setProperty('left', `${Math.max(half, Math.min(width - half, at.x))}px`);
    tip.style.setProperty('top', `${plot.offsetTop + at.y}px`);
    tip.classList.toggle('viz__tip--below', at.y < tip.offsetHeight + 12);
  }

  function drawBars(width) {
    const labelRoom = Math.min(width * 0.38, Math.max(60, ...groups.map((g) => Math.min(g.label.length, 30) * 7.4 + 14)));
    const valueRoom = 64;
    const height = groups.length * ROW + 6;
    const total = (g) => (split ? series.reduce((n, name) => n + Math.max(0, g.parts.get(name) || 0), 0) : (g.value ?? 0));
    const lo = Math.min(0, ...groups.map(total));
    const hi = Math.max(0, ...groups.map(total)) || (lo < 0 ? 0 : 1);
    const left = labelRoom + (lo < 0 ? valueRoom : 0);
    const scale = (width - left - valueRoom) / (hi - lo);
    const zero = left - lo * scale;
    const svg = s('svg', { viewBox: `0 0 ${width} ${height}`, width, height, 'aria-hidden': 'true' });
    const rows = groups.map((g, i) => {
      const y = i * ROW + 3;
      const row = s('g', { class: 'viz__row' });
      row.append(s('rect', { class: 'viz__hit', x: 0, y, width, height: ROW }));
      row.append(
        s(
          'text',
          { class: 'viz__label', x: labelRoom - 10, y: y + ROW / 2, 'text-anchor': 'end', 'dominant-baseline': 'central' },
          clip(g.label.replace(/\s+/g, ' '), Math.max(6, Math.floor((labelRoom - 12) / 7.4))),
        ),
      );
      const barY = y + (ROW - 18) / 2;
      if (split) {
        let x = zero;
        const parts = series.filter((n) => g.parts.get(n) > 0);
        parts.forEach((name, n) => {
          const w = g.parts.get(name) * scale;
          const last = n === parts.length - 1;
          if (w > 0.4)
            row.append(s('path', { class: `viz__mark ${classOf(name)}`, d: barPath(x, barY, Math.max(0.5, w - (last ? 0 : 2)), 18, last ? 'right' : '') }));
          x += w;
        });
      } else if (g.value) {
        const w = Math.max(1, Math.abs(g.value) * scale);
        row.append(s('path', { class: 'viz__mark viz-c0', d: barPath(g.value > 0 ? zero : zero - w, barY, w, 18, g.value > 0 ? 'right' : 'left') }));
      }
      const negative = !split && g.value < 0;
      const end = zero + (split ? total(g) : (g.value ?? 0)) * scale + (negative ? -8 : 8);
      row.append(
        s(
          'text',
          { class: 'viz__value', x: end, y: y + ROW / 2, 'dominant-baseline': 'central', 'text-anchor': negative ? 'end' : 'start' },
          g.value === null ? 'no value' : compact(g.value),
        ),
      );
      return row;
    });
    svg.append(...rows, s('line', { class: 'viz__axis', x1: zero, x2: zero, y1: 0, y2: height }));
    place = (i) => ({ x: Math.min(width - 60, zero + Math.max(0, total(groups[i]) * scale) / 2), y: i * ROW + 6 });
    highlight = (i) => rows.forEach((row, n) => row.classList.toggle('is-active', n === i));
    nearest = (x, y) => Math.max(0, Math.min(groups.length - 1, Math.floor((y - 3) / ROW)));
    return svg;
  }

  function drawPlot(width) {
    const values = groups
      .flatMap((g) => {
        if (split && !isLine) return [series.reduce((n, name) => n + Math.max(0, g.parts.get(name) || 0), 0)];
        return names.map((n) => valueOf(g, n));
      })
      .filter((v) => v !== null && v !== undefined);
    const edge = [Math.min(...values, isLine ? Infinity : 0), Math.max(...values, isLine ? -Infinity : 0)];
    if (!values.length) edge.splice(0, 2, 0, 1);
    // Lines may start above zero when the values sit far from it; bars never do.
    if (isLine && edge[0] > 0 && edge[0] < edge[1] * 0.6) edge[0] = 0;
    if (range) edge.splice(0, 2, ...range);
    const marks = ticks(edge[0], edge[1]);
    const [lo, hi] = [marks[0], marks[marks.length - 1]];
    const tickText = marks.map(compact);
    const left = Math.max(...tickText.map((t) => t.length)) * 7 + 14;
    const right = 14;
    const top = 10;
    const bottom = 26;
    const inner = width - left - right;
    const y = (v) => top + ((hi - v) / (hi - lo)) * PLOT_HEIGHT;
    const band = inner / groups.length;
    const x = (i) => left + band * (i + 0.5);
    const height = top + PLOT_HEIGHT + bottom;
    const svg = s('svg', { viewBox: `0 0 ${width} ${height}`, width, height, 'aria-hidden': 'true' });
    marks.forEach((v, i) => {
      svg.append(s('line', { class: v === 0 ? 'viz__axis' : 'viz__grid', x1: left, x2: width - right, y1: y(v), y2: y(v) }));
      svg.append(s('text', { class: 'viz__tick', x: left - 8, y: y(v), 'text-anchor': 'end', 'dominant-baseline': 'central' }, tickText[i]));
    });
    // Histogram labels sit on the edges between bars; the rest sit under their bar.
    const edges = kind === 'histogram';
    const labelText = groups.map((g) => (edges ? formatNumber(g.start, 6) : kind === 'cycle' && result.bin === 'day of week' ? g.label.slice(0, 3) : g.label));
    const room = Math.max(...labelText.map((t) => t.length)) * 7 + 16;
    const every = Math.max(1, Math.ceil(room / band));
    labelText.forEach((text, i) => {
      if (i % every) return;
      const at = edges ? left + band * i : x(i);
      const half = (text.length * 7) / 2;
      const anchor = at - half < 0 ? 'start' : at + half > width ? 'end' : 'middle';
      svg.append(s('text', { class: 'viz__tick', x: anchor === 'start' ? 0 : anchor === 'end' ? width : at, y: height - 8, 'text-anchor': anchor }, text));
    });
    const hair = s('line', { class: 'viz__hair', y1: top, y2: top + PLOT_HEIGHT, visibility: 'hidden' });
    const zero = y(Math.max(lo, Math.min(hi, 0)));
    let bars = [];
    const dots = [];
    if (isLine) {
      svg.append(hair);
      for (const name of names) {
        let d = '';
        let pen = false;
        const alone = [];
        groups.forEach((g, i) => {
          const v = valueOf(g, name);
          if (v === null || v === undefined) {
            pen = false;
            return;
          }
          const before = i > 0 && valueOf(groups[i - 1], name) !== null;
          const after = i < groups.length - 1 && valueOf(groups[i + 1], name) !== null;
          if (!before && !after) alone.push([x(i), y(v)]);
          d += `${pen ? 'L' : 'M'}${x(i).toFixed(1)},${y(v).toFixed(1)}`;
          pen = true;
        });
        if (!split && lo === 0 && !result.groups.some((g) => g.value === null) && groups.length > 1) {
          svg.append(s('path', { class: 'viz__area viz-c0', d: `${d}L${x(groups.length - 1)},${zero}L${x(0)},${zero}z` }));
        }
        svg.append(s('path', { class: `viz__line ${classOf(name)}`, d }));
        for (const [cx, cy] of alone) svg.append(s('circle', { class: `viz__dot ${classOf(name)}`, cx, cy, r: 4 }));
        const dot = s('circle', { class: `viz__dot ${classOf(name)}`, r: 5, visibility: 'hidden' });
        dots.push(dot);
        svg.append(dot);
      }
    } else {
      const w = Math.min(edges ? Infinity : 24, Math.max(1, band - 2));
      bars = groups.map((g, i) => {
        const column = s('g', { class: 'viz__row' });
        const at = x(i) - w / 2;
        if (split) {
          let base = zero;
          const parts = series.filter((n) => g.parts.get(n) > 0);
          parts.forEach((name, n) => {
            const tall = (g.parts.get(name) / (hi - lo)) * PLOT_HEIGHT;
            const last = n === parts.length - 1;
            const gap = last || tall < 3 ? 0 : 2;
            column.append(
              s('path', { class: `viz__mark ${classOf(name)}`, d: barPath(at, base - tall + gap, w, Math.max(0.5, tall - gap), last ? 'top' : '') }),
            );
            base -= tall;
          });
        } else if (g.value) {
          const end = y(g.value);
          column.append(
            s('path', { class: 'viz__mark viz-c0', d: barPath(at, Math.min(end, zero), w, Math.max(1, Math.abs(zero - end)), g.value > 0 ? 'top' : 'bottom') }),
          );
        }
        return column;
      });
      svg.append(...bars);
    }
    const topValue = (g) => Math.max(...names.map((n) => valueOf(g, n) ?? lo));
    place = (i) => ({
      x: x(i),
      y:
        isLine || !split
          ? y(Math.max(lo, topValue(groups[i]))) - 6
          : y(
              Math.min(
                hi,
                series.reduce((n, name) => n + Math.max(0, groups[i].parts.get(name) || 0), 0),
              ),
            ) - 6,
    });
    highlight = (i) => {
      bars.forEach((bar, n) => bar.classList.toggle('is-active', n === i));
      if (!isLine) return;
      hair.setAttribute('visibility', i < 0 ? 'hidden' : 'visible');
      if (i >= 0) {
        hair.setAttribute('x1', x(i));
        hair.setAttribute('x2', x(i));
      }
      dots.forEach((dot, n) => {
        const v = i < 0 ? null : valueOf(groups[i], names[n]);
        dot.setAttribute('visibility', v === null || v === undefined ? 'hidden' : 'visible');
        if (v !== null && v !== undefined) {
          dot.setAttribute('cx', x(i));
          dot.setAttribute('cy', y(v));
        }
      });
    };
    nearest = (px) => (px < left - 4 ? -1 : Math.max(0, Math.min(groups.length - 1, Math.floor((px - left) / band))));
    return svg;
  }

  let drawn = 0;
  function draw() {
    const width = Math.floor(plot.clientWidth);
    if (width < 40 || width === drawn) return;
    drawn = width;
    select(-1);
    mount(plot, kind === 'bar' ? drawBars(width) : drawPlot(width));
  }
  const at = (e) => {
    const box = plot.getBoundingClientRect();
    return nearest(e.clientX - box.left, e.clientY - box.top);
  };
  plot.addEventListener('pointermove', (e) => select(at(e)));
  plot.addEventListener('pointerleave', () => select(-1));
  plot.addEventListener('blur', () => select(-1));
  plot.addEventListener('click', (e) => {
    const i = at(e);
    if (i >= 0 && onPick) onPick(groups[i]);
  });
  plot.addEventListener('keydown', (e) => {
    const step = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key];
    if (step) select(Math.max(0, Math.min(groups.length - 1, active < 0 ? (step > 0 ? 0 : groups.length - 1) : active + step)));
    else if (e.key === 'Home') select(0);
    else if (e.key === 'End') select(groups.length - 1);
    else if (e.key === 'Escape') select(-1);
    else if (e.key === 'Enter' && active >= 0 && onPick) onPick(groups[active]);
    else return;
    e.preventDefault();
  });
  // Drawn in the next frame: changing the size inside the observer would call it again.
  new ResizeObserver(() => requestAnimationFrame(draw)).observe(plot);
  return wrap;
}

/** Colour slots that stay with a value while filters change which values are on show. */
export function slotKeeper(count = 5) {
  const slots = new Map();
  return (series) => {
    const shown = new Set(series.filter((n) => n !== OTHER));
    const free = [];
    for (let i = 0; i < count; i += 1) if (![...slots].some(([n, slot]) => slot === i && shown.has(n))) free.push(i);
    for (const name of shown) {
      if (slots.has(name)) continue;
      const slot = free.shift();
      for (const [old, taken] of slots) if (taken === slot) slots.delete(old);
      slots.set(name, slot);
    }
    return (name) => (name === OTHER && !shown.has(name) ? count : (slots.get(name) ?? count));
  };
}
