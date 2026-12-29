---
title: "RA32: A limit at a place"
group: "Unit 3: Continuity"
summary: What it means that a function goes to a number as x goes to a place, with a band and a strip.
---
## What you'll learn

- the exact meaning of $`\lim_{x \to a} f(x) = L`$
- why the value at the place itself doesn't matter
- how limits from one side fit in

## From sequences to functions

For a sequence, there's only one place to go: far out. A function can be looked at near **any** place $`a`$, and you can come from the left and from the right. In [PC39](/tracks/precalculus/pc39-as-close-as-you-like), you put in numbers closer and closer to $`a`$. Now make that exact.

In [RA6](/tracks/real-analysis/ra06-close-and-staying-close), you had a band around $`L`$ and a place $`N`$. The band stays. But "from a place on" now becomes "close enough to $`a`$": a strip around $`a`$.

> [!NOTE]
> $`\lim_{x \to a} f(x) = L`$ means: for each $`\varepsilon > 0`$, there's a $`\delta > 0`$ so that $`|f(x) - L| < \varepsilon`$ for all $`x`$ with $`0 < |x - a| < \delta`$ where $`f`$ has a value.

The letter $`\delta`$ is a small Greek "delta". The $`\varepsilon`$ is how far the **value** may be off. The $`\delta`$ is how close $`x`$ has to be to $`a`$.

```graph
alt: The curve y = x^2/4 for x from 0 to 4, with a point at (2, 1). Two dashed level lines at 0.6 and 1.4 are the band. Two upright dashed segments at x = 1.6 and x = 2.3 are the strip. Inside the strip, the curve stays in the band.
title: A strip that keeps the curve in the band
x: 0..4
y: 0..2.6
xstep: 1
ystep: 0.5
y = x^2/4
dashed line (0, 0.6) (1, 0.6)
dashed line (0, 1.4) (1, 1.4)
dashed segment (1.6, 0) (1.6, 2.4)
dashed segment (2.3, 0) (2.3, 2.4)
point (2, 1)
text (3.4, 1.0) "band"
text (1.95, 2.3) "strip"
```

Whatever band somebody chooses around the height $`L`$, you find a strip around $`a`$ in which the graph stays in the band.

## The place itself is left out

Look at the condition again: $`0 < |x - a|`$. So $`x = a`$ isn't asked. The function may have another value there, or none at all.

*An example:* $`f(x) = \frac{x^2 - 4}{x - 2}`$ has no value at 2. For all other $`x`$, it's $`x + 2`$. So for $`0 < |x - 2| < \delta`$:

```math
|f(x) - 4| = |x + 2 - 4| = |x - 2| < \delta
```

Take $`\delta = \varepsilon`$, and you're done: the limit is 4.

For the definition to say something, there have to be values of $`f`$ as close to $`a`$ as you like. That's always the case here, unless a lesson says something else.

## One side only

If you only look at $`x > a`$, you get the **limit from the right**, $`\lim_{x \to a^+} f(x)`$. In the definition, $`0 < |x - a| < \delta`$ becomes $`a < x < a + \delta`$. In the same way, $`a - \delta < x < a`$ gives the limit from the left.

> [!NOTE]
> $`\lim_{x \to a} f(x) = L`$ exactly if both one-sided limits are $`L`$.

> **Why?** If one $`\delta`$ works for both sides, it works for each of them. The other way round, let $`\delta_1`$ work on the left, and $`\delta_2`$ on the right. Then the smaller one of the two works for both. ∎

Taking the smaller one is the $`\delta`$-version of "from the later one of two places on". You'll need it in almost every proof.

## Only one limit

> [!NOTE]
> A function has at most one limit at a place.

> **Why?** Let $`L`$ and $`M`$ both be limits at $`a`$, with $`L \ne M`$. Take $`\varepsilon = \frac{|L - M|}{2}`$. Close enough to $`a`$, there's an $`x`$ for which both distances are below $`\varepsilon`$. By the detour ([RA5](/tracks/real-analysis/ra05-the-detour)), $`|L - M| \le |L - f(x)| + |f(x) - M| < 2\varepsilon = |L - M|`$. That can't be. ∎

> [!PITFALL]
> Don't find the limit by putting in $`a`$. That only works if the function has no gap there, and that's what you want to find out.

> [!TIP]
> `delta(x^2, 3, 1/10)` ([try it](/math#delta%28x%5E2%2C%203%2C%201%2F10%29)) tells you how wide the strip can be. `limit((x^2 - 4)/(x - 2), x, 2)` ([try it](/math#limit%28%28x%5E2%20-%204%29%2F%28x%20-%202%29%2C%20x%2C%202%29)) finds the limit itself.

## Practice

What's the limit?

1. $`\frac{x^2 - 9}{x - 3}`$ at 3
2. $`\frac{x^2 + 5x}{x}`$ at 0
3. $`\frac{|x|}{x}`$ at 0, from the right
4. $`\frac{|x|}{x}`$ at 0, from the left

What's the largest $`\delta`$ that works?

5. $`f(x) = 5x`$ at $`a = 2`$ with $`L = 10`$ and $`\varepsilon = \frac{1}{10}`$
6. $`f(x) = \frac{x^2 - 4}{x - 2}`$ at $`a = 2`$ with $`L = 4`$ and $`\varepsilon = \frac{1}{100}`$

And now:

7. On the left, $`\delta = 0.3`$ works for some $`\varepsilon`$, and on the right $`\delta = 0.2`$. Which one works for both?
8. $`f(x) = x`$ for all $`x`$ but 0, and $`f(0) = 100`$. What's $`\lim_{x \to 0} f(x)`$?
9. Does $`\frac{|x|}{x}`$ have a limit at 0?

:::solution Answers
1. $`6`$. Apart from 3, the function is $`x + 3`$.
2. $`5`$. Apart from 0, it's $`x + 5`$.
3. $`1`$.
4. $`-1`$.
5. $`\frac{1}{50}`$, because $`|5x - 10| = 5|x - 2|`$.
6. $`\frac{1}{100}`$. Here $`\delta = \varepsilon`$.
7. $`0.2`$. The smaller one is safe on both sides.
8. $`0`$. The value at the place itself doesn't count.
9. No. The two sides go to different numbers.
:::
