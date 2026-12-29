---
title: "MV31: The map of a landscape"
group: "Unit 2: Peaks and valleys"
summary: A whole landscape, and which tool answers which question.
---
## What you'll learn

- how to draw the map of a landscape from its formula
- which way to choose for which question
- what this unit was all about

## The whole landscape

$`f = x^3 + y^3 - 3x - 12y + 20`$. Where are the peaks, the valleys and the passes?

**Level places.** $`f_x = 3x^2 - 3 = 0`$ gives $`x = \pm 1`$. $`f_y = 3y^2 - 12 = 0`$ gives $`y = \pm 2`$. Each $`x`$ goes with each $`y`$, so there are four points.

**Kinds.** $`f_{xx} = 6x`$, $`f_{yy} = 6y`$, $`f_{xy} = 0`$, so $`D = 36xy`$:

| Point | Height | $`D`$ | It's a |
|---|---|---|---|
| $`(1, 2)`$ | $`2`$ | $`72`$ | valley |
| $`(-1, -2)`$ | $`38`$ | $`72`$ | peak |
| $`(1, -2)`$ | $`34`$ | $`-72`$ | pass |
| $`(-1, 2)`$ | $`6`$ | $`-72`$ | pass |

```graph
alt: A map of x³ + y³ - 3x - 12y + 20. There's a peak with rings around (-1, -2), a valley with rings around (1, 2), and two passes at (1, -2) and (-1, 2), where level curves cross.
x: -3..3
y: -4.2..4.2
levels x^3 + y^3 - 3x - 12y + 20 at 3, 4, 6, 10, 15, 20, 25, 30, 34, 36, 37
point (-1, -2) "peak"
point (1, 2) "valley"
point (1, -2) "pass"
point (-1, 2) "pass"
```

That's enough to draw the map: rings around the peak and the valley, crossings at the passes, and calm curves in between.

But is the peak the highest place of all? No! Walk far to the right, and $`x^3`$ beats everything. There's no highest place on the whole plane. **Local** is all that $`D`$ can tell you.

## Which way for which question?

| Your question | What to do | Lesson |
|---|---|---|
| Where are peaks, valleys, passes? | both slopes 0, then $`D`$ | [MV16](/tracks/multivariable-calculus/mv16-where-its-level), [MV18](/tracks/multivariable-calculus/mv18-the-number-that-decides) |
| $`D = 0`$, now what? | compare values, look at signs | [MV21](/tracks/multivariable-calculus/mv21-when-the-test-is-silent) |
| What's the best in a region with an edge? | inside, edge, corners, compare | [MV25](/tracks/multivariable-calculus/mv25-inside-the-fence) |
| What's the best on a curve? | walk along it, or Lagrange | [MV26](/tracks/multivariable-calculus/mv26-walk-along-the-edge), [MV27](/tracks/multivariable-calculus/mv27-where-the-curves-touch) |
| What does a looser rule bring? | $`\lambda`$ | [MV28](/tracks/multivariable-calculus/mv28-the-price-of-the-fence) |
| Which line fits my data? | error as a function of the line | [MV22](/tracks/multivariable-calculus/mv22-the-line-that-fits-best) |
| Too many letters, no exact way? | small steps down | [MV30](/tracks/multivariable-calculus/mv30-small-steps-down) |

> **Best, cheapest, closest, fastest: all of these are peaks and valleys. The hard part is usually to find the function.**

## Read the question first

Three questions about the same function, three different answers:

- "Does $`f`$ have a valley?" Yes, at $`(1, 2)`$.
- "What's the smallest value for $`0 \le x \le 3`$, $`0 \le y \le 3`$?" Compare inside, edges and corners.
- "What's the smallest value on the whole plane?" There is none.

> [!PITFALL]
> A question with "in the region" or "with the rule" always needs the edge. A question with "local" never does. Read twice, calculate once.

> [!TIP]
> `critical(x^3 + y^3 - 3x - 12y + 20)` ([try it](/math#critical%28x%5E3%20%2B%20y%5E3%20-%203x%20-%2012y%20%2B%2020%29)) makes the first table, and `within(x^3 + y^3 - 3x - 12y + 20, (0, 0), (3, 3))` ([try it](/math#within%28x%5E3%20%2B%20y%5E3%20-%203x%20-%2012y%20%2B%2020%2C%20%280%2C%200%29%2C%20%283%2C%203%29%29)) searches the square.

## Practice

Take $`f = x^3 + y^3 - 3x - 12y + 20`$.

1. How many critical points does it have?
2. Where's the valley?
3. How high is the peak?
4. How large is $`D`$ at $`(1, -2)`$?
5. What's the smallest value in the square from $`(0, 0)`$ to $`(3, 3)`$?
6. What's the largest value in this square?

One more function, $`f = x + y`$ on the circle $`x^2 + y^2 = 8`$:

7. What's the largest value?
8. How large is $`\lambda`$ at this place?
9. What does $`\lambda`$ predict for the circle $`x^2 + y^2 = 9`$?

:::solution Answers
1. $`4`$
2. $`(1, 2)`$. There $`D > 0`$ and $`f_{xx} = 6 > 0`$.
3. $`38`$. $`-1 - 8 + 3 + 24 + 20`$
4. $`-72`$. $`6 \cdot (-12)`$
5. $`2`$. The valley is inside the square.
6. $`38`$. At the corner $`(3, 0)`$: $`27 - 9 + 20`$. That it's as high as the peak is an accident.
7. $`4`$. At $`(2, 2)`$
8. $`\frac{1}{4}`$. $`1 = \lambda \cdot 2x`$
9. $`4.25`$. The exact value is $`\sqrt{18} \approx 4.243`$.
:::

## Self-check

> [!CHECK]
> - Which questions need the edge, and which don't?
> - How do you recognize a pass on this map?
> - Which of the ways in the table would you use for your own question?

## Checkpoint

You can find the highest and the lowest place of a landscape. In the next unit, you ask how much there is **under** it: volumes, masses and averages, with integrals over whole areas.
