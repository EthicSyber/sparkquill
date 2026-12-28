/**
 * The heights and the areas of distributions, as plain numbers, for drawing them.
 * The math tools work the same things out exactly, with steps, in distributions.js.
 */
import { createRng } from '../random.js';
import { chi2Cdf, lgamma, normalCdf, tCdf } from './numbers.js';

const logOfChoices = (n, k) => lgamma(n + 1) - lgamma(k + 1) - lgamma(n - k + 1);

/** The distributions that are a curve. The others are bars. */
export const CURVES = ['bell', 'student', 'chisquare'];

/** How high the bar at a whole number is, or the bell curve at any number. */
export function heights(name, [a, b]) {
  if (name === 'bell') return b > 0 ? (x) => Math.exp(-(((x - a) / b) ** 2) / 2) / (b * Math.sqrt(2 * Math.PI)) : () => NaN;
  if (name === 'student') {
    const top = Math.exp(lgamma((a + 1) / 2) - lgamma(a / 2)) / Math.sqrt(a * Math.PI);
    return a > 0 ? (x) => top * (1 + (x * x) / a) ** (-(a + 1) / 2) : () => NaN;
  }
  if (name === 'chisquare') {
    // With 1 degree of freedom, the curve starts endlessly high, so it begins a little to the right of 0.
    const top = -lgamma(a / 2) - (a / 2) * Math.LN2;
    return a > 0 ? (x) => (x > 0 ? Math.exp(top + (a / 2 - 1) * Math.log(x) - x / 2) : a === 2 && x === 0 ? 0.5 : 0) : () => NaN;
  }
  if (name === 'poisson') return (k) => (k >= 0 && a > 0 ? Math.exp(k * Math.log(a) - a - lgamma(k + 1)) : 0);
  if (name === 'geometric') return (k) => (k >= 1 ? (1 - a) ** (k - 1) * a : 0);
  const n = Math.round(a);
  if (b <= 0 || b >= 1) return (k) => (k === (b <= 0 ? 0 : n) ? 1 : 0);
  return (k) => (k >= 0 && k <= n ? Math.exp(logOfChoices(n, k) + k * Math.log(b) + (n - k) * Math.log(1 - b)) : 0);
}

/** The chance of a value from `low` to `high`. */
export function shareOf(name, numbers, [low, high]) {
  if (!(low <= high)) return 0;
  if (name === 'bell') {
    const [mean, sd] = numbers;
    return sd > 0 ? normalCdf((high - mean) / sd) - normalCdf((low - mean) / sd) : NaN;
  }
  if (name === 'chisquare') return numbers[0] > 0 ? chi2Cdf(high, numbers[0]) - chi2Cdf(low, numbers[0]) : NaN;
  if (name === 'student') return numbers[0] > 0 ? tCdf(high, numbers[0]) - tCdf(low, numbers[0]) : NaN;
  const height = heights(name, numbers);
  let sum = 0;
  for (let k = Math.max(0, Math.ceil(low - 1e-9)); k <= Math.min(high + 1e-9, 5000); k += 1) sum += height(k);
  return sum;
}

/** The line that fits these points best, and their correlation. */
export function lineThrough(points) {
  const [a, b] = [0, 1].map((i) => points.reduce((sum, p) => sum + p[i], 0) / points.length);
  const sum = (f) => points.reduce((all, p) => all + f(p[0] - a, p[1] - b), 0);
  const [xx, xy, yy] = [sum((u) => u * u), sum((u, v) => u * v), sum((_, v) => v * v)];
  const slope = xx > 1e-12 ? xy / xx : NaN;
  return { slope, start: b - slope * a, strength: xx > 1e-12 && yy > 1e-12 ? xy / Math.sqrt(xx * yy) : NaN };
}

/** The means of `count` samples, if they spread around `mean` with this standard error. The same luck always gives the same ones. */
export function sampleMeans(mean, error, count, luck) {
  const rng = createRng(Math.round(luck));
  // two even random numbers make one of a bell curve
  return Array.from({ length: count }, () => mean + error * Math.sqrt(-2 * Math.log(1 - rng())) * Math.cos(2 * Math.PI * rng()));
}

/** How many of the intervals around these means hold the true one. */
export const caught = ([mean, error, width], count, luck) => sampleMeans(mean, error, count, luck).filter((m) => Math.abs(m - mean) <= width * error).length;
