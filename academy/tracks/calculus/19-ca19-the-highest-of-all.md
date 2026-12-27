---
title: "CA19: The highest of all"
group: "Unit 2: What derivatives are good for"
summary: The largest and the smallest value on a stretch: compare the level places, the corners and the ends.
---
## What you'll learn

- when there has to be a largest and a smallest value
- how to find them with a short list
- why the ends matter

## A short list

You hike from one hut to another. Where were you highest? Maybe on top of a hill. Maybe at a sharp peak. Or maybe at one of the two huts, if the path went up all the way. There's no other possibility.

So for a curve without breaks from $`a`$ to $`b`$, the largest and the smallest value are always on this list:

1. places where $`f'(x) = 0`$
2. places without a derivative, such as corners
3. **the two ends**

Work out $`f`$ at each of them, and compare. No signs, no second derivative.

## An example

*What are the largest and the smallest value of $`f(x) = x^3 - 12x + 2`$ from $`-3`$ to $`5`$?*

```math
f'(x) = 3x^2 - 12 = 3(x + 2)(x - 2)
```

| $`x`$ | $`f(x)`$ | |
|---|---|---|
| $`-3`$ | $`11`$ | an end |
| $`-2`$ | $`18`$ | level |
| $`2`$ | $`-14`$ | level, the smallest |
| $`5`$ | $`67`$ | an end, the largest |

```graph
alt: The curve y = x cubed minus 12x plus 2 from -3 to 5. It starts at 11, climbs to a hill of 18 at -2, falls to -14 at 2 and climbs to 67 at the right end, far above the hill.
title: The end is higher than the hill
x: -4..6
y: -20..70
xstep: 1
ystep: 10
curve (t, t^3 - 12t + 2) for t in -3..5
point (-3, 11)
point (-2, 18)
point (2, -14)
point (5, 67)
```

The hill at $`-2`$ is only a local maximum. The end is much higher.

## When it's sure to work

> **A function without breaks on a stretch that includes both ends has a largest and a smallest value there.**

That's the **extreme value theorem**. Both conditions count:

- $`\frac{1}{x}`$ has a break at 0. From $`-1`$ to $`1`$, it has no largest value.
- $`x^2`$ for $`0 < x < 1`$ comes as close to 1 as you like, but never gets there. The ends are missing.

What if an end is missing and you need an answer anyway? If there's **only one** critical place and it's a valley, then nothing can be lower. The curve falls all the way to it and climbs ever after.

> [!PITFALL]
> Throw away level places outside the stretch. For $`f(x) = x^3 - 12x + 2`$ from $`0`$ to $`5`$, the place $`-2`$ isn't on the list.

> [!TIP]
> [`extremes(x^3 - 12x + 2, -3, 5)`](/math#extremes%28x%5E3%20-%2012x%20%2B%202%2C%20-3%2C%205%29) gives the smallest and the largest value, with the list.

## Practice

1. $`f(x) = x^2 - 4x`$ from 0 to 5. What's the smallest value?
2. What's the largest value in problem 1?
3. $`f(x) = x^3 - 3x`$ from 0 to 3. What's the largest value?
4. What's the smallest value in problem 3?
5. $`f(x) = x - 2\sqrt{x}`$ from 0 to 9. What's the smallest value?
6. $`f(x) = |x - 2|`$ from 0 to 5. What's the largest value?
7. $`f(x) = x + \dfrac{4}{x}`$ from 1 to 8. What's the smallest value?
8. $`f(x) = \sin x + \cos x`$ from 0 to $`\pi`$. What's the largest value?
9. An oven is on for 2 hours. After $`t`$ hours, it has $`20 + 120t - 20t^2`$ degrees. What's the highest temperature?

:::solution Answers
1. $`-4`$, at $`x = 2`$.
2. $`5`$, at the end $`x = 5`$.
3. $`18`$
4. $`-2`$
5. $`-1`$, at $`x = 1`$.
6. $`3`$
7. $`4`$
8. $`\sqrt{2}`$, at $`x = \dfrac{\pi}{4}`$.
9. $`180`$, at the end. It would be level after 3 hours, but by then the oven is off.
:::

## Self-check

> [!CHECK]
> - Which three kinds of places are on the list?
> - Why don't you need the signs here?
> - When can it happen that there's no largest value?

## Checkpoint

Now put everything into one picture: [CA20](/tracks/calculus/ca20-the-whole-picture).
