---
title: "NM47: Which curve?"
group: "Unit 3: Curves through points"
summary: A few questions lead you to the curve that fits your problem.
---
## What you'll learn

- which questions to ask before you draw a curve
- which curve fits which problem
- how to check your choice

## Four questions

1. **Are the values exact or noisy?** Noisy values want a best fit, not a curve through every point.
2. **Can you choose the places?** If you can, choose Chebyshev's.
3. **How smooth does it have to be?** Is a corner allowed, or will someone see it or feel it?
4. **Do you want a value inside or outside?** Outside, no curve helps without knowledge about the thing itself.

## The whole unit in one table

| You have | Take | Lesson |
|---|---|---|
| A table, and you want one value quickly | A line between two neighbors | [NM32](/tracks/numerical-methods/nm32-between-two-measurements) |
| A few exact points, and you want a formula | One polynomial, with a small degree | [NM33](/tracks/numerical-methods/nm33-everyone-gets-a-turn), [NM34](/tracks/numerical-methods/nm34-one-more-point) |
| A few exact points, and you want one value and a feeling for the error | Neville's table | [NM35](/tracks/numerical-methods/nm35-no-formula-needed) |
| A smooth function, and you choose the places | A polynomial at Chebyshev's places | [NM38](/tracks/numerical-methods/nm38-crowd-the-edges) |
| Many points, and corners don't matter | A broken line | [NM40](/tracks/numerical-methods/nm40-dot-to-dot) |
| Points and slopes | Hermite pieces | [NM41](/tracks/numerical-methods/nm41-slopes-count-too) |
| Many exact points, and it has to be smooth | A spline | [NM42](/tracks/numerical-methods/nm42-a-ruler-that-bends), [NM43](/tracks/numerical-methods/nm43-one-sweep-for-every-slope) |
| A shape that has to look right | Bézier curves | [NM44](/tracks/numerical-methods/nm44-pull-dont-touch), [NM45](/tracks/numerical-methods/nm45-line-after-line) |
| Measurements with noise | A best fit with few numbers | [NM46](/tracks/numerical-methods/nm46-too-clever-for-the-data) |

## One function, four curves

How much does the choice matter? Here's the largest error for three functions and six points each:

| Curve | $`\sin x`$ from 0 to π | $`e^x`$ from 0 to 2 | $`\sqrt{x^2}`$ from −1 to 1 |
|---|---|---|---|
| Even points | $`0.0013`$ | $`0.00031`$ | $`0.141`$ |
| Points at the edges | $`0.00061`$ | $`0.00014`$ | $`0.173`$ |
| Broken line | $`0.049`$ | $`0.12`$ | $`0.2`$ |
| Spline | $`0.00045`$ | $`0.057`$ | $`0.137`$ |

There's no curve that always wins. For smooth functions, a polynomial needs only a few points for many digits. The spline loses at $`e^x`$, because "natural" ends don't fit there: the second derivative isn't 0. And $`\sqrt{x^2}`$, the size of $`x`$, has a corner at 0. That's hard for all of them.

## Check it

Whichever curve you take:

- **Draw it**, and look between the points.
- **Hide a point**, and see whether the curve finds it.
- **Take twice as many points.** If the curve hardly moves, it's good.
- **Watch the units.** A height of $`-86`$ degrees or a negative number of people shows you at once that something's wrong.

> [!PITFALL]
> Don't choose a curve because it looks nice. First ask what will be done with it.

> [!TIP]
> `howclose(e^x, 0, 2, 6)` ([try it](/math#howclose%28e%5Ex%2C%200%2C%202%2C%206%29)) makes one column of the table. Use it with your own function.

## Practice

Which one do you take? Choose from: broken line, Chebyshev, Hermite, spline, Bézier, best fit.

1. A weather station has measured the temperature every hour. You want a smooth curve through the values, which are quite exact.
2. A program needs a slow function a million times. You may work it out at 12 places first.
3. A designer draws the letter S.
4. 200 people were asked about their height and their shoe size.
5. A ship sends its position and its speed every minute.
6. A tax table has fixed amounts, and between them, the tax grows evenly.
7. How many numbers does a cubic spline through 10 points have in total, for all its pieces?
8. A broken line through points with the step 0.1 has an error of 0.008. Which step do you need for about 0.002?
9. The curve goes through all points and is off by almost 2 between them, near the edges. How is this called? Write the name of the person.

:::solution Answers
1. A spline. The places are fixed, there are many, and it has to be smooth.
2. Chebyshev. You choose the places, and the function is smooth.
3. Bézier curves.
4. A best fit. People aren't exact, and there's no curve through all of them.
5. Hermite pieces. You know points and slopes.
6. A broken line. Here, it isn't a guess. It's the rule.
7. $`36`$. 9 pieces with 4 numbers each
8. $`0.05`$. Half the step makes a quarter of the error.
9. Runge. It's Runge's phenomenon.
:::

## Self-check

> [!CHECK]
> - Which question comes first?
> - Why does the natural spline lose at $`e^x`$?
> - Name two ways to check a curve.

## Checkpoint

That's the third unit. From a handful of points, you can make a curve, and you know how far to trust it. And once you have a curve, you can ask it for more: how steep is it, and how large is the area below it? That works even if you only know a few numbers. That's unit 4.
