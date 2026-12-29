---
title: "NM62: Throw darts"
group: "Unit 4: Slopes and areas from numbers"
summary: Random places don't care how many letters there are.
---
## What you'll learn

- how to find an area with random points
- how large the error usually is
- why darts win if there are many letters

## An area from chance

Draw a square with the side 1 and a quarter of a circle in it. Now throw darts, with your eyes closed, so that every spot is equally likely.

```graph
alt: A square from 0 to 1 with a quarter of a circle. Twenty points are spread at random. Sixteen of them are inside the quarter circle.
title: Which darts are inside?
x: -0.12..1.15
y: -0.12..1.15
xstep: 0.5
ystep: 0.5
size: equal
polygon (0, 0) (1, 0) (1, 1) (0, 1)
curve (cos(t), sin(t)) for t in 0..pi/2
point (0.12, 0.34)
point (0.45, 0.62)
point (0.71, 0.18)
point (0.33, 0.88)
point (0.58, 0.41)
point (0.08, 0.77)
point (0.26, 0.11)
point (0.83, 0.37)
point (0.52, 0.07)
point (0.17, 0.55)
point (0.64, 0.7)
point (0.39, 0.29)
point (0.91, 0.12)
point (0.05, 0.19)
point (0.3, 0.47)
point (0.74, 0.55)
hollow point (0.88, 0.79)
hollow point (0.95, 0.6)
hollow point (0.67, 0.93)
hollow point (0.81, 0.67)
```

16 of the 20 darts are inside. So the quarter of the circle has about $`\frac{16}{20} = 0.8`$ of the area of the square. Times 4, that's a guess for π: **3.2**. Not bad for closed eyes.

This is the **Monte Carlo method**, named after the city with the casino. Stanislaw Ulam had the idea in 1946, when he was ill and wanted to know his chances at a card game. Counting all cases was hopeless. So he thought: why not play a hundred games and count?

## Any function

It works for every integral. Throw darts at the range, take the **mean height**, and multiply it by the size of the range. For $`f`$ over a box with the size $`V`$, the integral is about

```math
V \cdot \frac{f(p_1) + f(p_2) + \dots + f(p_n)}{n}
```

That's the average from [MV37](/tracks/multivariable-calculus/mv37-the-average-height), turned around.

## How far off?

The mean of a sample has a standard error, as in [ST52](/tracks/statistics/st52-the-standard-error). If the heights spread with the standard deviation $`s`$, the result is usually off by about

```math
V \cdot \frac{s}{\sqrt{n}}
```

For π with the quarter circle:

| Darts | Result | Usual error |
|---|---|---|
| 100 | $`3.12`$ | $`0.17`$ |
| 1000 | $`3.124`$ | $`0.052`$ |
| 10,000 | $`3.1392`$ | $`0.016`$ |

**For one more digit, you need 100 times as many darts.** With one letter, that's miserable. For $`e^{-x^2}`$ from 0 to 1, Simpson with five heights is better than a million darts.

## So why bother?

Look at the formula for the error again. Where's the number of letters? **It isn't there.** With 1 letter or 360, a million darts leave a thousandth of the spread.

Compare the error for $`N`$ places in total:

| Letters | Grid with the order 2 | Darts |
|---|---|---|
| 1 | $`\frac{1}{N^2}`$ | $`\frac{1}{\sqrt{N}}`$ |
| 2 | $`\frac{1}{N}`$ | $`\frac{1}{\sqrt{N}}`$ |
| 4 | $`\frac{1}{\sqrt{N}}`$ | $`\frac{1}{\sqrt{N}}`$ |
| 8 | $`\frac{1}{\sqrt[4]{N}}`$ | $`\frac{1}{\sqrt{N}}`$ |

At 4 letters, they're equal. After that, the darts win. The light in animated films is worked out like this, and so are the doses in radiation therapy.

## Better aim

You can't beat the root, but you can make $`s`$ smaller. Throw more darts where the function is large, and let each of them count less. Or spread the darts more evenly than pure chance does. Both can save a lot of work.

> [!NOTE]
> A computer's random numbers aren't really random. They come from a rule, and the same start gives the same darts. That's useful: you can repeat an experiment exactly.

> [!TIP]
> `darts(x*y, (x, 0, 1), (y, 0, 2), 1000)` ([try it](/math#darts%28x%2Ay%2C%20%28x%2C%200%2C%201%29%2C%20%28y%2C%200%2C%202%29%2C%201000%29)) throws 1000 darts at a rectangle. You can use up to six letters.

## Practice

1. 78 of 100 darts are inside the quarter circle. What's the guess for π?
2. A map has 200 km². 35 of 100 darts hit the lake. How large is it, about, in km²?
3. Four darts at the range from 0 to 6 give the heights 2, 5, 3 and 4. What's the guess for the area?
4. 400 darts leave an error of 0.06. How large is the error with 1600 darts?
5. And how many darts do you need for 0.006?
6. The heights spread by $`s = 2`$, the range has the size 3, and you throw 900 darts. How large is the usual error?
7. With 50 darts, you get 7.1, and somebody else gets 7.5 with 150 darts. What do you get if you throw them all together?
8. You have 10 letters, and the error is 0.02. You need half of it. By which factor does the work grow with darts?
9. And with a grid of the order 1?

:::solution Answers
1. $`3.12`$. $`4 \cdot 0.78`$
2. $`70`$. 35% of 200
3. $`21`$. $`6 \cdot 3.5`$
4. $`0.03`$. Four times as many darts halve it.
5. $`40000`$. 100 times as many
6. $`0.2`$. $`3 \cdot \frac{2}{30}`$
7. $`7.4`$. $`\frac{50 \cdot 7.1 + 150 \cdot 7.5}{200}`$
8. $`4`$. It doesn't matter how many letters there are.
9. $`1024`$. Twice as many places in each of 10 directions
:::

## Self-check

> [!CHECK]
> - How do random points give you an area?
> - Why does one more digit cost 100 times as much?
> - From how many letters on are darts better than a grid with the order 2?

## Checkpoint

You have a whole box of tools now: stencils, mixes, trapezoids, Simpson, Romberg, Gauss, cutting and darts. Time to tidy up. [NM63](/tracks/numerical-methods/nm63-which-rule).
