/**
 * Curves with a clock, and points, lines, planes and spheres in space, with
 * the steps. Mirrors src/sparkquill/mathkit/space.py. Every function that is
 * exported gives back [value, steps, note, table].
 */
import { MathDomainError, MathShapeError, MathUnsolvedError } from '../errors.js';
import { coefficients, onlyThese, primitive, simplify, solve } from './algebra.js';
import { conic } from './conics.js';
// prettier-ignore
import { HALF, MINUS, ONE, TWO, ZERO, add, decimal, div, evalf, expand, fn, has, isNum, isZero, letters, mul, neg, num, power, sub, subs, sym, treeOf,
  walk } from './expr.js';
import * as mx from './matrix.js';
import { toText } from './syntax.js';

const NAMES = ['x', 'y', 'z'];
export const HOW_CLOCK = 'Write both parts, such as eliminate(x = 2t + 1, y = t^2).';
export const HOW_PLANE = 'Write an equation such as 2x + 3y + z = 6, three points, or a point and the arrow that is perpendicular to the plane.';
export const HOW_SPHERE = 'Write an equation such as x^2 + y^2 + z^2 - 4z = 5, or the center and the radius.';
const HOW_FAR = 'Write a point and an equation, such as dist((1, 2, 3), 2x + 2y + z = 1).';
const NO_WAY = "SparkQuill can't get rid of the letter here.";
const NO_SPHERE = 'This is no sphere. It needs x^2, y^2 and z^2, all with the same number in front, and no products of letters.';

const say = (e) => toText(treeOf(e));
const place = (p) => `(${p.map(say).join(', ')})`;
const arrow = (p) => `[${p.map(say).join(', ')}]`;
const list = (p) => ['group', '[', ']', ...p.map(treeOf)];
const exact = (e) => (isNum(e) ? say(e) : `${say(e)} ≈ ${decimal(evalf(e), 5)}`);
const equal = (left, right) => ['rel', '=', left, right];
const squared = (t) => ['pow', t, ['num', '2']];
const root = (e) => simplify(power(simplify(e), HALF));
const between = (a, b) => a.map((v, i) => simplify(sub(b[i], v)));
/** The letters of several parts at once. */
const lettersOf = (...es) => es.flatMap(letters);

function inSpace(...points) {
  const ps = points.map(mx.vector);
  if (ps.some((p) => p.length !== 3)) throw new MathShapeError('These points need three coordinates each.');
  return ps;
}

// --- a curve without its clock ----------------------------------------------

/** What the values of `e` can't get past: `never below 3`, or nothing. */
function least(e, t) {
  const powers = [...walk(e)].filter((x) => x.kind === '^' && has(x, t));
  for (const [what, inside] of [[power(sym(t), TWO), null], ...powers.map((x) => [x, x])]) {
    const held = subs(e, { [what.key]: sym('#a') });
    const cs = !has(held, t) && has(held, '#a') ? coefficients(held, '#a') : null;
    if (cs?.length !== 2 || lettersOf(...cs).length) continue;
    const up = evalf(cs[1]) > 0;
    if (inside && !letters(inside.args[0]).length) return `always ${up ? 'above' : 'below'} ${say(simplify(cs[0]))}`;
    if (!inside || inside.args[1].key === '2' || inside.args[1].key === '1/2') return `never ${up ? 'below' : 'above'} ${say(simplify(cs[0]))}`;
  }
  const cs = coefficients(e, t);
  if (cs?.length !== 3 || lettersOf(...cs).length) return '';
  const [c, b, a] = cs;
  return `never ${evalf(a) > 0 ? 'below' : 'above'} ${say(simplify(sub(c, div(mul(b, b), mul(num(4), a)))))}`;
}

/** Both parts with #c and #s for the cosine and the sine of one angle, and the angle. */
function circling(x, y) {
  const waves = [x, y].flatMap((e) => [...walk(e)]).filter((w) => w.kind === 'f' && (w.name === 'cos' || w.name === 'sin') && letters(w).length);
  const angles = waves.map((w) => w.args[0]);
  const angle = angles.find((a) => angles.every((b) => b.key === a.key || b.key === mul(TWO, a).key));
  if (!angle) return null;
  const [c, s, twice] = [sym('#c'), sym('#s'), mul(TWO, angle)];
  const changes = {
    [fn('cos', angle).key]: c,
    [fn('sin', angle).key]: s,
    [fn('cos', twice).key]: sub(mul(TWO, power(c, TWO)), ONE),
    [fn('sin', twice).key]: mul(TWO, s, c),
  };
  const [a, b] = [x, y].map((e) => expand(subs(e, changes)));
  const [t] = letters(angle);
  return has(a, t) || has(b, t) ? null : [a, b, angle];
}

/** a and b, if `e = a + b*name` with numbers only. */
function straightIn(e, name) {
  const cs = coefficients(e, name);
  return cs?.length === 2 && !lettersOf(...cs).length ? cs : null;
}

/** a, b and c, if `e = a + b*cos + c*sin` with numbers only. */
function mixed(e) {
  const cs = coefficients(e, '#c');
  if (!cs || cs.length > 2 || (cs.length === 2 && letters(cs[1]).length)) return null;
  const rest = coefficients(cs[0], '#s');
  if (!rest || rest.length > 2 || lettersOf(...rest).length) return null;
  return [rest[0], cs[1] ?? ZERO, rest[1] ?? ZERO];
}

/** A curve that only depends on the cosine or the sine, so it's drawn back and forth. */
function backAndForth(one, other, name, rest, [held, twin, wave, word]) {
  const line = straightIn(one, held);
  const powers = coefficients(other, twin);
  if (!line || !powers || powers.some((p, i) => i % 2 && !isZero(p))) return null;
  const even = powers.filter((_, i) => i % 2 === 0);
  const left = add(...even.map((p, i) => mul(p, power(sub(ONE, power(sym(held), TWO)), num(i)))));
  const alone = simplify(div(sub(sym(name), line[0]), line[1]));
  const out = equal(['sym', rest], treeOf(simplify(expand(subs(left, { [held]: alone })))));
  const isLonger = has(other, twin) || [...walk(left)].some((w) => w.kind === '^');
  const steps = [
    [`Get the ${word} on its own.`, equal(treeOf(wave), treeOf(alone))],
    [isLonger ? 'Write the other part with it, too, and put it in.' : 'Put it into the other equation.', out],
  ];
  const size = simplify(fn('abs', line[1]));
  const [low, high] = [sub(line[0], size), add(line[0], size)].map((v) => say(simplify(v)));
  return [out, steps, `Only the part with ${name} from ${low} to ${high} is drawn, back and forth.`, null];
}

/** A curve from the cosine and the sine of one angle. */
function around(x, y, angle) {
  const [c, s] = [fn('cos', angle), fn('sin', angle)];
  const ways = [
    ['#c', '#s', c, 'cosine'],
    ['#s', '#c', s, 'sine'],
  ];
  for (const parts of [
    [x, y, 'x', 'y'],
    [y, x, 'y', 'x'],
  ]) {
    for (const way of ways) {
      const found = backAndForth(...parts, way);
      if (found) return found;
    }
  }
  const [one, other] = [mixed(x), mixed(y)];
  if (!one || !other) return null;
  const size = simplify(sub(mul(one[1], other[2]), mul(one[2], other[1])));
  if (isZero(size)) return null;
  const [toX, toY] = [sub(sym('x'), one[0]), sub(sym('y'), other[0])];
  const across = div(sub(mul(other[2], toX), mul(one[2], toY)), size);
  const up = div(sub(mul(one[1], toY), mul(other[1], toX)), size);
  const left = add(power(across, TWO), power(up, TWO));
  const [cosine, sine] = [across, up].map((e) => treeOf(simplify(e)));
  const steps = [
    ['Get the cosine on its own.', equal(treeOf(c), cosine)],
    ['Get the sine on its own.', equal(treeOf(s), sine)],
    ['The squares of cosine and sine always add up to 1.', equal(['add', squared(cosine), squared(sine)], ['num', '1'])],
  ];
  const whole = simplify(expand(left));
  if (coefficients(coefficients(whole, 'x')[1], 'y')?.length > 1) return [equal(treeOf(whole), ['num', '1']), steps, 'A turned ellipse.', null];
  const [value, , note, table] = conic(left, ONE);
  return [value, steps, note, table];
}

/** The only value of `other` when `e` is solved for t: [how many ways, the solutions, the value], or nothing. */
function withoutClock(name, e, other, t) {
  let alone;
  try {
    alone = solve(sym(name), e, t);
  } catch (err) {
    onlyThese(err, MathUnsolvedError);
    return null;
  }
  if (!alone.exact.length || alone.rounded.length || alone.periodic || alone.ranges) return null;
  const ends = alone.exact.map((way) => simplify(expand(subs(other, { [t]: way }))));
  return ends.every((v) => v.key === ends[0].key) ? [alone.exact.length, alone, ends[0]] : null;
}

/** One equation in x and y for the curve `x = x(t), y = y(t)`. */
export function eliminate(first, second) {
  const [x, y] = [first, second].map(simplify);
  const names = [...new Set(lettersOf(x, y))];
  if (names.length !== 1 || NAMES.includes(names[0])) {
    throw new MathUnsolvedError('Both parts need the same letter, such as t, and no other one.', { hint: HOW_CLOCK });
  }
  const [t] = names;
  if (!has(x, t) || !has(y, t)) {
    const [name, e] = has(x, t) ? ['y', y] : ['x', x];
    return [equal(['sym', name], treeOf(e)), [], `${name} stays the same all the time, so the curve lies on this line.`, null];
  }
  const turning = circling(x, y);
  if (turning) {
    const found = around(...turning);
    if (found) return found;
    throw new MathUnsolvedError(NO_WAY, { hint: 'Draw the curve in a graph instead: curve (cos(3t), sin(2t)) for t in 0..2pi' });
  }
  const ways = [
    [x, y, 'x', 'y'],
    [y, x, 'y', 'x'],
  ].map(([e, other, name, rest]) => [withoutClock(name, e, other, t), e, name, rest]);
  const good = ways.filter(([way]) => way);
  if (!good.length) throw new MathUnsolvedError(NO_WAY, { hint: 'Draw the curve in a graph instead: curve (t^2 - 1, t^3 - t) for t in -2..2' });
  const [[, alone, value], e, name, rest] = good.length > 1 && good[1][0][0] < good[0][0][0] ? good[1] : good[0];
  const out = equal(['sym', rest], treeOf(value));
  const end = least(e, t);
  const steps = [
    [`Solve the equation for ${name} for ${t}.`, alone.tree()],
    ['Put it into the other equation.', out],
  ];
  return [out, steps, end && `${name} is ${end}, so only this part of the curve is drawn.`, null];
}

// --- space ------------------------------------------------------------------

/** The three parts of the cross product, before they are worked out. */
function products(a, b) {
  const part = (i, j) => ['add', ['mul', treeOf(a[i]), treeOf(b[j])], ['neg', ['mul', treeOf(a[j]), treeOf(b[i])]]];
  return ['group', '[', ']', part(1, 2), part(2, 0), part(0, 1)];
}

export function cross(a, b) {
  const out = mx.cross(mx.vector(a), mx.vector(b));
  let note = `It is perpendicular to both. Its length, `;
  if (lettersOf(...out).length) note = '';
  else if (out.every(isZero)) note = 'It is the zero vector, so the two are parallel.';
  else note += `${exact(root(mx.dot(out, out)))}, is the area of the parallelogram between them.`;
  return [out, [['Each part leaves out its own row, and multiplies the other two crosswise.', products(a, b)]], note, null];
}

/** The line through two points in space, one equation for each coordinate. */
export function line(...ends) {
  const [a, b] = inSpace(...ends);
  const way = between(a, b);
  if (way.every(isZero)) throw new MathDomainError('Two different points are needed for a line.');
  const rows = NAMES.map((n, i) => equal(['sym', n], treeOf(add(a[i], mul(way[i], sym('t'))))));
  const steps = [
    ['Subtract the points. This arrow leads from the first one to the second one.', list(way)],
    ['Start at the first point, and go t times along the arrow.', null],
  ];
  return [['seq', ...rows], steps, 'At t = 0 you are at the first point, and at t = 1 at the second one.', null];
}

export function triangleArea(...corners) {
  const [a, b, c] = inSpace(...corners);
  const sides = [between(a, b), between(a, c)];
  const across = mx.cross(...sides);
  const size = root(mx.dot(across, across));
  const steps = [
    [`Two sides are the arrows ${arrow(sides[0])} and ${arrow(sides[1])}. This is their cross product.`, list(across)],
    ['Its length is the area of the parallelogram. The triangle is half of it.', ['div', treeOf(size), ['num', '2']]],
  ];
  return [simplify(div(size, TWO)), steps, '', null];
}

/** a, b, (c) and d of `ax + by + cz = d`. */
function flatParts(left, right, names, hint) {
  let f = simplify(expand(sub(left, right)));
  const out = names.map((n) => {
    const cs = coefficients(f, n);
    if (!cs || cs.length > 2 || (cs.length === 2 && letters(cs[1]).length)) {
      throw new MathUnsolvedError('Every letter may only be multiplied by a number here.', { hint });
    }
    [f] = cs;
    return cs.length === 2 ? simplify(cs[1]) : ZERO;
  });
  if (letters(f).length || has(f, '#i')) {
    const all = `${names.slice(0, -1).join(', ')} and ${names.at(-1)}`;
    throw new MathUnsolvedError(`This needs an equation in ${all}, and with numbers for everything else.`, { hint });
  }
  if (out.every(isZero)) throw new MathUnsolvedError('Every letter cancels out, so this equation draws nothing.', { hint });
  return [out, simplify(neg(f))];
}

const total = (parts) => add(...parts.map((p, i) => mul(p, sym(NAMES[i]))));

/** The same direction with the smallest whole numbers, the first one positive. */
function shorter(parts) {
  if (!parts.every(isNum)) return parts;
  const [size] = primitive(parts.map((v) => v.q));
  const out = parts.map((v) => simplify(div(v, num(size))));
  return evalf(out.find((v) => !isZero(v))) < 0 ? out.map(neg) : out;
}

/** The plane through three points, or through a point and perpendicular to an arrow. */
export function plane(...parts) {
  const [a, ...others] = inSpace(...parts);
  let [normal] = others;
  const steps = [];
  if (others.length === 2) {
    const sides = others.map((end) => between(a, end));
    const across = mx.cross(...sides);
    if (across.every(isZero)) throw new MathDomainError('Those three points are on one line, so many planes go through them.');
    normal = shorter(across);
    steps.push([`Two arrows in the plane are ${arrow(sides[0])} and ${arrow(sides[1])}. Their cross product is perpendicular to the plane.`, list(across)]);
    if (normal.some((v, i) => v.key !== across[i].key)) steps.push(['Only its direction counts, so it can be shorter.', list(normal)]);
  } else if (normal.every(isZero)) {
    throw new MathDomainError("The zero vector has no direction, so it can't be perpendicular to a plane.");
  }
  const far = simplify(mx.dot(normal, a));
  const value = equal(treeOf(total(normal)), treeOf(far));
  steps.push([`The parts of this arrow are the numbers in front of x, y and z. Put in ${place(a)} for the right side.`, value]);
  const [, , note, table] = describe(total(normal), far);
  return [value, steps, note, table];
}

/** What an equation of a plane says: the arrow perpendicular to it, and where it cuts the axes. */
export function describe(left, right) {
  const [normal, far] = flatParts(left, right, NAMES, HOW_PLANE);
  const size = root(mx.dot(normal, normal));
  const cut = (i) => {
    if (isZero(normal[i])) return isZero(far) ? 'everywhere' : 'never';
    return place(NAMES.map((_, j) => (j === i ? simplify(div(far, normal[i])) : ZERO)));
  };
  const rows = [
    ['perpendicular', arrow(normal)],
    ...NAMES.map((n, i) => [`cuts the ${n}-axis`, cut(i)]),
    ['from the origin', exact(simplify(div(fn('abs', far), size)))],
  ];
  const steps = [['The numbers in front of x, y and z are an arrow perpendicular to the plane.', list(normal)]];
  return [equal(treeOf(total(normal)), treeOf(far)), steps, 'A plane.', { head: ['part', 'value'], rows }];
}

/** From a point to a line in the plane, or to a plane in space. */
export function distance(point, left, right) {
  const p = mx.vector(point);
  if (p.length !== 2 && p.length !== 3) throw new MathShapeError('The point needs two coordinates for a line, and three for a plane.');
  const [normal, far] = flatParts(left, right, NAMES.slice(0, p.length), HOW_FAR);
  const gap = simplify(sub(mx.dot(normal, p), far));
  const size = root(mx.dot(normal, normal));
  const steps = [
    [`Put the point into the equation, left side minus right side.${isZero(gap) ? ' It is 0, so the point lies on it.' : ''}`, treeOf(gap)],
    [
      `Divide by the length of the arrow ${arrow(normal)}, which is perpendicular to the ${p.length === 2 ? 'line' : 'plane'}.`,
      ['div', ['call', 'abs', treeOf(gap)], treeOf(size)],
    ],
  ];
  return [simplify(div(fn('abs', gap), size)), steps, '', null];
}

/** The equation of a sphere, with the middle of each coordinate and the square of the radius. */
const roundForm = (center, square) => equal(['add', ...NAMES.map((n, i) => squared(treeOf(sub(sym(n), center[i]))))], treeOf(square));

/** Center and radius from an equation in x, y and z. */
export function sphere(left, right) {
  const f = simplify(expand(sub(left, right)));
  let [rest, size] = [f, null];
  let plain = NAMES.map((n) => {
    const cs = coefficients(rest, n);
    if (cs?.length !== 3 || lettersOf(cs[1], cs[2]).length || (size && !isZero(simplify(sub(cs[2], size))))) {
      throw new MathDomainError(NO_SPHERE, { hint: HOW_SPHERE });
    }
    [rest, size] = [cs[0], simplify(cs[2])];
    return cs[1];
  });
  if (letters(rest).length || has(f, '#i')) {
    throw new MathUnsolvedError('This needs an equation in x, y and z, and with numbers for everything else.', { hint: HOW_SPHERE });
  }
  const steps = [];
  const pieces = (i) => add(power(sym(NAMES[i]), TWO), mul(plain[i], sym(NAMES[i])));
  if (size.key !== '1') {
    [plain, rest] = [plain.map((v) => simplify(div(v, size))), simplify(div(rest, size))];
    steps.push([`Divide by ${say(size)}.`, equal(treeOf(add(pieces(0), pieces(1), pieces(2))), treeOf(neg(rest)))]);
  }
  const center = plain.map((v) => simplify(mul(MINUS, HALF, v)));
  NAMES.forEach((n, i) => {
    if (isZero(plain[i])) return;
    const done = ['add', squared(treeOf(sub(sym(n), center[i]))), ['neg', treeOf(simplify(power(center[i], TWO)))]];
    steps.push([`Complete the square for ${n}.`, equal(treeOf(pieces(i)), done)]);
  });
  const square = simplify(sub(add(...center.map((c) => power(c, TWO))), rest));
  const value = roundForm(center, square);
  steps.push(['Bring the plain numbers to the other side.', value]);
  if (evalf(square) < 0) return [['word', 'no points'], steps, 'Three squares never add up to a negative number, so no point fits.', null];
  if (isZero(square)) {
    const note = 'Only this one point fits, because the squares add up to 0 only if all of them are 0.';
    return [['group', '(', ')', ...center.map(treeOf)], steps, note, null];
  }
  const radius = root(square);
  const rows = [
    ['center', place(center)],
    ['radius', exact(radius)],
  ];
  return [value, steps, `A sphere with the center ${place(center)} and the radius ${say(radius)}.`, { head: ['part', 'value'], rows }];
}

export function sphereOf(center, radius) {
  const [c] = inSpace(center);
  if (letters(radius).length || evalf(radius) <= 0) throw new MathDomainError('The radius must be a number above 0.');
  const steps = [['Every point is as far from the center as the radius. Square the distance.', null]];
  return [roundForm(c, simplify(power(radius, TWO))), steps, '', null];
}
