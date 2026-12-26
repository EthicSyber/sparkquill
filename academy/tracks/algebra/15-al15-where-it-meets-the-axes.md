---
title: "AL15: Where a line meets the axes"
group: "Unit 2: Lines and systems"
summary: Find the two intercepts of a line, draw it from them, and see why Ax + By = C fits questions about a total.
---
## What you'll learn

- how to find both intercepts
- how to draw a line in the form $`Ax + By = C`$
- which form is best for what

## Set the other one to zero

Every point on the y-axis has $`x = 0`$, and every point on the x-axis has $`y = 0`$. So to find out where a line meets an axis, put 0 in for the **other** letter.

For $`3x + 4y = 24`$:

**The y-intercept.** Put in $`x = 0`$:

```math
\begin{aligned}
3 \cdot 0 + 4y &= 24 \\
4y &= 24 && \text{divide both sides by 4} \\
y &= 6
\end{aligned}
```

**The x-intercept.** Put in $`y = 0`$:

```math
\begin{aligned}
3x + 4 \cdot 0 &= 24 \\
3x &= 24 && \text{divide both sides by 3} \\
x &= 8
\end{aligned}
```

The line goes through $`(0, 6)`$ and $`(8, 0)`$. Two points are enough to draw it, and you didn't have to solve for $`y`$.

```graph
alt: The line 3x + 4y = 24 falls from the point (0, 6) on the y-axis to the point (8, 0) on the x-axis.
x: -2..10
y: -2..8
xstep: 1
ystep: 1
y = 6 - 3x/4
point (0, 6) "x = 0"
point (8, 0) "y = 0"
```

> [!PITFALL]
> For the **x**-intercept, **y** is 0. If you mix them up, you put the points on the wrong axes. Say it in words: "on the x-axis, the height is 0".

## A form for totals

$`Ax + By = C`$ is called the **standard form**. It's what you get when two things add up to a total:

*Coffee costs $3 and lunch $8. You have $48.* With $`x`$ coffees and $`y`$ lunches you spend it all when $`3x + 8y = 48`$.

- $`x = 0`$ gives $`y = 6`$: with no coffee, there's money for 6 lunches.
- $`y = 0`$ gives $`x = 16`$: with no lunch, for 16 coffees.

Everything between the two is a mix, such as $`(8, 3)`$: $`3 \cdot 8 + 8 \cdot 3 = 48`$. The slope is $`-\frac{3}{8}`$, which is a price as well. One more coffee costs you $`\frac{3}{8}`$ of a lunch.

## Special lines

- $`2x + 5y = 0`$ goes through the origin. Both intercepts are the same point, $`(0, 0)`$, so you need another one: $`x = 5`$ gives $`y = -2`$.
- $`y = 4`$ is level and never meets the x-axis.
- $`x = -2`$ is upright and never meets the y-axis.

## Which form when?

| Form | Good for |
|---|---|
| $`y = mx + b`$ | seeing the slope and the start, comparing two lines, working out $`y`$ |
| $`y - y_1 = m(x - x_1)`$ | writing down a line from a point and a slope |
| $`Ax + By = C`$ | totals, finding intercepts, and systems, which start in [AL17](/tracks/algebra/al17-two-equations-at-once) |

They're the same line written in different ways. You can always get from one to another with the steps you know:

```math
\begin{aligned}
y &= -\frac{3}{4}x + 6 && \text{multiply both sides by 4} \\
4y &= -3x + 24 && \text{add } 3x \text{ to both sides} \\
3x + 4y &= 24
\end{aligned}
```

## Practice

Find the x-intercept and the y-intercept.

1. $`2x + 5y = 20`$
2. $`4x - 3y = 12`$
3. $`y = 2x - 10`$
4. $`x + y = -3`$

And four more:

5. Which axis does $`y = -7`$ never meet?
6. Solve $`2x + 5y = 20`$ for $`y`$. What's the slope?
7. Write $`y = \frac{2}{3}x - 1`$ in standard form with whole numbers.
8. A bus has $180 for tickets of $9 and $12. Write an equation for $`x`$ cheap and $`y`$ expensive tickets, and find both intercepts.

:::solution Answers
1. $`(10, 0)`$ and $`(0, 4)`$
2. $`(3, 0)`$ and $`(0, -4)`$. For $`x = 0`$ it's $`-3y = 12`$.
3. $`(5, 0)`$ and $`(0, -10)`$
4. $`(-3, 0)`$ and $`(0, -3)`$
5. The x-axis, because its height is always -7.
6. $`y = -\frac{2}{5}x + 4`$, so the slope is $`-\frac{2}{5}`$.
7. $`2x - 3y = 3`$. Multiply by 3 to get $`3y = 2x - 3`$, then sort the terms.
8. $`9x + 12y = 180`$, which meets the axes at $`(20, 0)`$ and $`(0, 15)`$: 20 cheap tickets or 15 expensive ones.
:::

## Self-check

> [!CHECK]
> - What do you put in to find the x-intercept, and why?
> - When is the standard form handier than $`y = mx + b`$?
> - Why do two intercepts not help you draw $`2x + 5y = 0`$?

## Checkpoint

You know all three forms of a line. Next: [AL16](/tracks/algebra/al16-parallel-and-perpendicular), where two lines share a page.
