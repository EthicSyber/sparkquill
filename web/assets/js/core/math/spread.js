/**
 * The heights and the areas of distributions, as plain numbers, for drawing them.
 * The math tools work the same things out exactly, with steps, in distributions.js.
 */
import { lgamma, normalCdf } from './numbers.js';

const logOfChoices = (n, k) => lgamma(n + 1) - lgamma(k + 1) - lgamma(n - k + 1);

/** How high the bar at a whole number is, or the bell curve at any number. */
export function heights(name, [a, b]) {
  if (name === 'bell') return b > 0 ? (x) => Math.exp(-(((x - a) / b) ** 2) / 2) / (b * Math.sqrt(2 * Math.PI)) : () => NaN;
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
  const height = heights(name, numbers);
  let sum = 0;
  for (let k = Math.max(0, Math.ceil(low - 1e-9)); k <= Math.min(high + 1e-9, 5000); k += 1) sum += height(k);
  return sum;
}
