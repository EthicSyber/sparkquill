---
title: "PC39: As close as you like"
group: "Unit 4: Limits and rates of change"
summary: A limit says where a function is heading, even if it never arrives.
---
## What you'll learn

- what a limit is
- how to find one from a table and from a graph
- why a limit doesn't care what happens at the place itself

## A function with a hole

*What's $`f(x) = \frac{x^2 - 4}{x - 2}`$ at $`x = 2`$?* There's no answer: it says $`\frac{0}{0}`$, and you can't divide by 0. But you can ask what happens **close to** 2:

| $`x`$ | 1.9 | 1.99 | 1.999 | 2 | 2.001 | 2.01 | 2.1 |
|---|---|---|---|---|---|---|---|
| $`f(x)`$ | 3.9 | 3.99 | 3.999 | none | 4.001 | 4.01 | 4.1 |

From both sides, the values run toward 4. So 4 is the **limit**:

```math
\lim_{x \to 2} \frac{x^2 - 4}{x - 2} = 4
```

Read it as "the limit of this fraction, as $`x`$ goes to 2, is 4".

```graph
alt: The rising line y = x + 2 with a hollow point at (2, 4). Two dashed level lines lie at the distance d above and below 4, and two dashed upright lines at the distance d left and right of 2. A slider changes d, and the graph between the upright lines always stays between the level ones.
title: A game about distance
x: -1..5
y: -1..8
xstep: 1
ystep: 1
slider d = 1.5 (0.1..2 step 0.1)
y = x + 2
hollow point (2, 4)
dashed line (0, 4 + d) (1, 4 + d)
dashed line (0, 4 - d) (1, 4 - d)
dashed line (2 + d, 0) (2 + d, 1)
dashed line (2 - d, 0) (2 - d, 1)
show "distance from 4" = d
```

## What "close" means

Think of a game. You name a distance from 4, as small as you like. I have to name a stretch around 2 where **all** values are closer to 4 than that. If I can always do it, whatever you say, the limit is 4.

Here I always win. You say 0.01, and I say: stay closer to 2 than 0.01. Move the slider to see it.

> **The limit is the number that the values get as close to as you like, if only $`x`$ is close enough to the place.**

You know this idea from sequences ([AT57](/tracks/algebra-2/at57-where-is-it-going)). There, only one direction was possible: further and further out.

## The place itself doesn't count

A limit never looks at the place itself, only at its neighbors. There are three cases:

- **There's no value.** The fraction above has none at 2, and its limit is 4 all the same.
- **The value is the limit.** $`x^2`$ goes to 9 as $`x`$ goes to 3, and $`3^2`$ is 9. Most of the time it's like that.
- **The value is something else.** Somebody decides that $`g(x) = x + 1`$ everywhere, except for $`g(1) = 5`$. The limit at 1 is still 2.

```graph
alt: A rising line with a hollow point at (1, 2) and a filled point above it at (1, 5).
title: The value is 5, the limit is 2
x: -3..5
y: -2..7
xstep: 1
ystep: 1
y = x + 1
hollow point (1, 2)
point (1, 5)
```

> [!PITFALL]
> A table is a good hint, but no proof. It only shows a few places, and between them anything could happen. The next lessons show how to be sure.

> [!TIP]
> [`near((x^2 - 4)/(x - 2), 2)`](/math#near%28%28x%5E2%20-%204%29%2F%28x%20-%202%29%2C%202%29) makes a table like the one above, and `limit` shows the steps.

## Practice

1. The values at 2.9, 2.99 and 2.999 are 6.8, 6.98 and 6.998. At 3.001, 3.01 and 3.1 they are 7.002, 7.02 and 7.2. What's the limit at 3?
2. What's $`\lim_{x \to 5} (x + 3)`$?
3. $`f(x) = \frac{x^2 - 9}{x - 3}`$. What's $`f(3.01)`$?
4. What's $`\lim_{x \to 3} \dfrac{x^2 - 9}{x - 3}`$?
5. $`h(x) = 2x`$ everywhere, except for $`h(4) = 1`$. What's $`h(4)`$?
6. What's the limit of the function in problem 5 at 4?
7. $`f(x) = 3x`$, and the limit at 2 is 6. How close to 2 do you have to stay so that the values are closer to 6 than 0.03?
8. Does a function need a value at a place to have a limit there?

:::solution Answers
1. $`7`$
2. $`8`$
3. $`6.01`$
4. $`6`$
5. $`1`$
6. $`8`$. The value at 4 itself doesn't count.
7. Closer than $`0.01`$, because the values change 3 times as fast as $`x`$.
8. No. The limit only looks at the neighbors.
:::

## Self-check

> [!CHECK]
> - What does the limit of a function at a place say?
> - Why can a function have a limit where it has no value?
> - What can go wrong with a table?

## Checkpoint

What if the two sides don't agree? [PC40](/tracks/precalculus/pc40-from-two-sides).
