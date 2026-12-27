---
title: "PC40: From two sides"
group: "Unit 4: Limits and rates of change"
summary: Come from the left, come from the right, and see whether you meet.
---
## What you'll learn

- what a limit from one side is
- when a limit doesn't exist
- three ways to have none

## The parking garage

Parking costs $3 for every hour that you've started. After 59 minutes you pay $3, and after 61 minutes $6. What's the price "close to 1 hour"?

```graph
alt: Steps: the price is 3 up to 1 hour, 6 after that up to 2 hours, and 9 after that up to 3 hours. Each step has a filled point at its right end and a hollow point at its left end.
title: Price in dollars after x hours
x: 0..3.5
y: 0..12
xstep: 1
ystep: 3
y = 3 for 0..1
y = 6 for 1..2
y = 9 for 2..3
hollow point (0, 3)
point (1, 3)
hollow point (1, 6)
point (2, 6)
hollow point (2, 9)
point (3, 9)
```

It depends on the side you come from:

```math
\lim_{x \to 1^-} p(x) = 3 \qquad \lim_{x \to 1^+} p(x) = 6
```

The small **minus** means from the left, from numbers that are smaller than 1. The small **plus** means from the right.

> **A limit exists only if both sides go to the same number.**

At 1 hour they don't, so $`\lim_{x \to 1} p(x)`$ doesn't exist. At 1.5 hours both sides give 6, so the limit is 6.

## Look at the sign first

$`\frac{|x|}{x}`$ looks harmless. Left of 0, $`|x|`$ is $`-x`$, and the fraction is $`-1`$. Right of 0, it's 1. Again two sides, two numbers, no limit at 0.

Whenever you see an absolute value or a function in pieces, take the two sides one after the other.

*What's the limit at 2 of the function that is $`x^2`$ up to 2 and $`6 - x`$ after that?* From the left, $`x^2`$ goes to 4. From the right, $`6 - x`$ goes to 4 as well. They meet, so the limit is 4.

## Three ways to have none

1. **A jump.** The two sides go to different numbers, as in the garage.
2. **No end.** The values of $`\frac{1}{x^2}`$ grow and grow close to 0. That's for [PC46](/tracks/precalculus/pc46-up-and-away).
3. **No rest.** $`\sin \frac{1}{x}`$ goes up and down faster and faster close to 0, always from -1 to 1. It never settles.

```graph
alt: A wave that goes up and down faster and faster the closer it gets to the middle, always between the heights -1 and 1.
title: The sine of 1/x
x: -1..1
y: -1.5..1.5
xstep: 0.5
ystep: 1
y = sin(1/x) for -1..-0.03
y = sin(1/x) for 0.03..1
```

> [!PITFALL]
> $`x \to 2^-`$ has nothing to do with $`-2`$. The minus stands behind the number: it's close to 2, and a bit smaller.

> [!TIP]
> Write `left` or `right` at the end: [`limit(abs(x)/x, x, 0, left)`](/math#limit%28abs%28x%29%2Fx%2C%20x%2C%200%2C%20left%29).

## Practice

The garage of this lesson belongs to problems 1 to 3.

1. What's $`\lim_{x \to 2^-} p(x)`$?
2. What's $`\lim_{x \to 2^+} p(x)`$?
3. Does $`\lim_{x \to 2.5} p(x)`$ exist?
4. What's $`\lim_{x \to 0^-} \dfrac{|x|}{x}`$?
5. What's $`\lim_{x \to 3^+} \dfrac{|x - 3|}{x - 3}`$?
6. A function is $`2x + 1`$ up to 1, and $`5 - x`$ after that. What's its limit at 1 from the right?
7. Does the function of problem 6 have a limit at 1?
8. A function is $`x + 4`$ up to 2, and $`3x`$ after that. What's its limit at 2?

:::solution Answers
1. $`6`$
2. $`9`$
3. Yes, it's $`9`$ from both sides.
4. $`-1`$
5. $`1`$
6. $`4`$
7. No. From the left it goes to 3, and from the right to 4.
8. $`6`$
:::

## Self-check

> [!CHECK]
> - What do the small plus and the small minus mean?
> - When does a limit exist?
> - Which three ways are there to have none?

## Checkpoint

Tables are slow. Most limits take one line: [PC41](/tracks/precalculus/pc41-put-the-number-in).
