---
title: "TR20: The graph of the tangent"
group: "Unit 2: Waves"
summary: The tangent climbs from the bottom to the top without a break, and then it starts again.
---
## What you'll learn

- how the graph of the tangent looks, and why
- where its asymptotes are
- why its period is only half a turn

## Follow the slope

The tangent is the slope of the line through the center and the point ([TR8](/tracks/trigonometry/tr08-tangent-on-the-circle)). Start at 0, where the line is level. As the angle grows, the line gets steeper: 1 at 45°, about 5.7 at 80°, about 57 at 89°. At 90°, it's upright and has no slope.

Just after 90°, the line falls steeply, so the slope is a large negative number. From there, it rises again to 0 at 180°.

```graph
alt: The graph of the tangent. In each strip it rises from far below to far above. It crosses the x-axis at -pi, 0, pi and 2 pi. Dashed upright lines at -pi over 2, pi over 2 and 3 pi over 2 divide the strips.
title: y = tan(x)
x: -4.7..7.8
y: -5..5
xstep: pi/2
ystep: 1
y = tan(x)
dashed line (-pi/2, 0) (-pi/2, 1)
dashed line (pi/2, 0) (pi/2, 1)
dashed line (3pi/2, 0) (3pi/2, 1)
point (0, 0)
point (pi/4, 1)
point (-pi/4, -1)
```

## The upright lines

The tangent is a fraction, $`\frac{\sin x}{\cos x}`$. Where the denominator is 0, there's a vertical asymptote, as in [AT32](/tracks/algebra-2/at32-where-a-graph-breaks). The cosine is 0 at $`\frac{\pi}{2}`$ and every $`\pi`$ from there:

> **The asymptotes of the tangent are at $`x = \frac{\pi}{2} + n\pi`$, with any whole number $`n`$.**

Everything else follows:

- **Domain:** all real numbers except those places.
- **Range:** all real numbers. The tangent has no top and no bottom, so it has **no amplitude**.
- **Zeros:** where the sine is 0, at $`x = n\pi`$.
- **Symmetry:** it's odd, because the slope of the mirrored line is the opposite.

## Half a turn is enough

After half a turn, the point is on the opposite side, but the **line** is the same. So the slope is the same:

```math
\tan(x + \pi) = \tan x
```

> **The period of the tangent is $`\pi`$, and the period of $`\tan(bx)`$ is $`\frac{\pi}{b}`$, for a positive $`b`$.**

*Where are the asymptotes of $`y = \tan 2x`$?* The inside has to be $`\frac{\pi}{2} + n\pi`$. Divide by 2:

```math
x = \frac{\pi}{4} + \frac{n\pi}{2}
```

So they are $`\frac{\pi}{2}`$ apart, and that's the period.

## Draw it

Three points and two lines give you one strip. For $`y = 3\tan 2x`$:

1. The zero is at 0, in the middle of the strip.
2. The asymptotes are half a period to each side, at $`-\frac{\pi}{4}`$ and $`\frac{\pi}{4}`$.
3. Halfway between the zero and an asymptote, the tangent is 1 or -1. Here, that becomes 3 and -3, at $`\frac{\pi}{8}`$ and $`-\frac{\pi}{8}`$.

Then repeat the strip.

> [!PITFALL]
> Some calculators draw the asymptotes as if they belonged to the graph, because they join a point far up with the next one far down. The tangent never gets from one strip into the next.

## Practice

1. What's the period of $`y = \tan 3x`$?
2. What's the period of $`y = 5\tan \frac{x}{2}`$?
3. What's the period of $`y = \tan \pi x`$?
4. What is the value of $`y = \tan x`$ at $`x = \frac{5\pi}{4}`$?
5. What is the value of $`y = 2\tan x`$ at $`x = \frac{\pi}{3}`$?
6. Which is the first asymptote of $`y = \tan x`$ to the right of $`x = 2`$?
7. Which is the first asymptote of $`y = \tan 4x`$ to the right of $`x = 0`$?
8. Which is the first asymptote of $`y = \tan\left(x - \frac{\pi}{4}\right)`$ to the right of $`x = 0`$?
9. How many zeros does the tangent have from $`0`$ to $`3\pi`$, with both ends?
10. The tangent is about 1.56 at $`x = 1`$. How large is it at $`x = 1 + \pi`$, rounded to two decimals?

:::solution Answers
1. $`\frac{\pi}{3}`$
2. $`2\pi`$, from $`\pi \div \frac{1}{2}`$.
3. $`1`$
4. $`1`$, the same as at $`\frac{\pi}{4}`$.
5. $`2\sqrt{3}`$
6. $`x = \frac{3\pi}{2}`$, about 4.71.
7. $`x = \frac{\pi}{8}`$, because $`4x`$ has to be $`\frac{\pi}{2}`$.
8. $`x = \frac{3\pi}{4}`$. All asymptotes are moved to the right by $`\frac{\pi}{4}`$.
9. $`4`$: at 0, $`\pi`$, $`2\pi`$ and $`3\pi`$.
10. $`1.56`$, one period later.
:::

## Self-check

> [!CHECK]
> - Where does the tangent have asymptotes, and why there?
> - Why is its period half as long as that of the sine?
> - Why does it have no amplitude?

## Checkpoint

Three more functions are waiting. Their graphs hang on the ones you know: [TR21](/tracks/trigonometry/tr21-bowls-between-the-lines).
