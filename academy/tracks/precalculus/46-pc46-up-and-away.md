---
title: "PC46: Up and away"
group: "Unit 4: Limits and rates of change"
summary: Something over nearly nothing is huge. The sign decides whether it goes up or down.
---
## What you'll learn

- what an infinite limit is
- how to find the sign on each side
- how to see from the power which way both sides go

## Divide by nearly nothing

Look at $`\frac{1}{x}`$ close to 0, on the right:

| $`x`$ | 0.1 | 0.01 | 0.001 | 0.0001 |
|---|---|---|---|---|
| $`\frac{1}{x}`$ | 10 | 100 | 1000 | 10000 |

There's no number that it gets close to. It grows beyond every bound: whatever number you name, close enough to 0 it's more. One writes

```math
\lim_{x \to 0^+} \frac{1}{x} = \infty \qquad \lim_{x \to 0^-} \frac{1}{x} = -\infty
```

From the left, $`x`$ is negative, and the values fall without end.

> [!PITFALL]
> $`\infty`$ isn't a number. "The limit is $`\infty`$" is short for "there's no limit, because the values grow without end".

## Only the sign is left to find

If putting the number in gives something over 0, and the something isn't 0, the values have no end. You only have to find out whether they go up or down.

*What does $`\frac{x - 5}{x - 2}`$ do at 2?* The top goes to $`-3`$. Now look at the bottom:

- From the **left**, for example at 1.99, the bottom is a tiny negative number. $`-3`$ divided by it is huge and **positive**: $`\infty`$.
- From the **right**, for example at 2.01, the bottom is a tiny positive number. The result is huge and **negative**: $`-\infty`$.

```graph
alt: A curve in two branches. Left of the dashed upright line x = 2 it goes up without end, and right of it, it comes from far below.
title: y = (x - 5)/(x - 2)
x: -4..8
y: -8..10
xstep: 1
ystep: 2
y = (x - 5)/(x - 2) for -4..1.99
y = (x - 5)/(x - 2) for 2.01..8
dashed line (2, 0) (2, 1)
```

The line $`x = 2`$ is a vertical asymptote ([AT32](/tracks/algebra-2/at32-where-a-graph-breaks)). Now you can say what that means: at least one of the two sides goes to $`\infty`$ or $`-\infty`$.

## Odd or even

With $`(x - 2)^2`$ below, the bottom is positive on both sides. So both sides do the same:

```math
\lim_{x \to 2} \frac{1}{(x - 2)^2} = \infty
```

> **An odd power below: the two sides go in opposite directions. An even power: they go in the same one.**

That's true for the power that's left **after** canceling. $`\frac{x - 2}{(x - 2)^2}`$ has only one factor left.

## Where it happens

The light of a lamp falls on a page from the distance $`r`$. Its brightness is proportional to $`\frac{1}{r^2}`$. Half the distance means 4 times as bright, and a tenth of it 100 times as bright. The formula has no upper end at $`r = 0`$, but a real lamp does, because it isn't a point. When a formula goes to infinity, it's often a sign that you've left the place where it's true.

And $`\ln x`$ goes to $`-\infty`$ as $`x \to 0^+`$, very slowly: at $`x = 0.001`$ it's only about $`-6.9`$.

## Practice

Answer with $`\infty`$, $`-\infty`$, or "none" if the two sides differ.

1. $`\lim_{x \to 3^+} \dfrac{1}{x - 3}`$
2. $`\lim_{x \to 3^-} \dfrac{1}{x - 3}`$
3. $`\lim_{x \to 3} \dfrac{1}{x - 3}`$
4. $`\lim_{x \to 1} \dfrac{5}{(x - 1)^2}`$
5. $`\lim_{x \to 4} \dfrac{-2}{(x - 4)^2}`$
6. $`\lim_{x \to 1^-} \dfrac{x + 2}{x - 1}`$
7. $`\lim_{x \to 2^+} \dfrac{x}{x^2 - 4}`$
8. $`\lim_{x \to 0} \dfrac{x + 1}{x^3}`$
9. $`\lim_{x \to 2} \dfrac{x^2 - 4}{(x - 2)^3}`$

:::solution Answers
1. $`\infty`$
2. $`-\infty`$
3. None: from the left it falls, and from the right it grows.
4. $`\infty`$
5. $`-\infty`$
6. $`-\infty`$
7. $`\infty`$
8. None: 3 is an odd power.
9. $`\infty`$, because $`(x - 2)^2`$ is left below, and the top goes to 4.
:::

## Self-check

> [!CHECK]
> - What does it mean that a limit is infinite?
> - How do you find the sign on each side?
> - What do you do before you look at the power?

## Checkpoint

There's a second way to meet infinity: go there with $`x`$. [PC47](/tracks/precalculus/pc47-far-far-out).
