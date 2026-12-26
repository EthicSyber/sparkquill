---
title: "AL13: Read a line from y = mx + b"
group: "Unit 2: Lines and systems"
summary: See the slope and the starting height of a line in its equation, and draw the line in ten seconds.
---
## What you'll learn

- what $`m`$ and $`b`$ do to a line
- how to draw a line without a table
- how to bring any linear equation into this form
- how to read an equation from a graph

## Two numbers that say it all

Take $`y = 2x + 3`$ and look at what happens at $`x = 0`$: $`y = 2 \cdot 0 + 3 = 3`$. So the line meets the y-axis at 3. And each time $`x`$ grows by 1, $`2x`$ grows by 2, so $`y`$ does too. The slope is 2.

It's the same for all numbers:

```math
y = mx + b
```

- $`m`$ is the **slope**
- $`b`$ is the **y-intercept**, the height at which the line meets the y-axis, at the point $`(0, b)`$

This is called the **slope-intercept form**. Change both, and watch what each one does:

```graph
alt: The line y = mx + b. The slider m tilts it, and the slider b moves it up and down. A step of 1 to the right and m up is drawn from the y-axis.
x: -6..6
y: -8..8
xstep: 1
slider m = 2 (-4..4 step 0.5)
slider b = 1 (-5..5 step 1)
y = m*x + b
point (0, b) "b"
segment (0, b) (1, b)
segment (1, b) (1, b + m) "m"
show "Slope m" = m
show "y-intercept b" = b
```

Try to get a level line, then one that falls slowly, then one through the origin. What has to be 0 for the last one?

## Draw it in ten seconds

Draw $`y = -\frac{2}{3}x + 4`$:

1. Start at the y-intercept, $`(0, 4)`$.
2. Walk along the slope: 3 to the right, 2 down. You're at $`(3, 2)`$.
3. Draw the line through both points.

Check it with the equation: $`-\frac{2}{3} \cdot 3 + 4 = -2 + 4 = 2`$. It fits.

> [!PITFALL]
> The sign belongs to the number. In $`y = 5 - 3x`$ the slope is $`-3`$ and the y-intercept is 5. The slope is the number **at the x**, not the one that comes first.

## Bring it into this form

$`3x + 2y = 8`$ is a line too, but you can't see its slope yet. Solve it for $`y`$, as in [AL9](/tracks/algebra/al09-solve-a-formula):

```math
\begin{aligned}
3x + 2y &= 8 && \text{subtract } 3x \text{ from both sides} \\
2y &= -3x + 8 && \text{divide both sides by 2} \\
y &= -\frac{3}{2}x + 4
\end{aligned}
```

The slope is $`-\frac{3}{2}`$ and the y-intercept is 4.

> [!PITFALL]
> Divide **every** term by 2. The slope isn't 3, or -3, as long as there's a number at the $`y`$.

## From the graph to the equation

Go the other way round. Read off where the line meets the y-axis, then find a second point that's exactly on a corner of the grid, and count the rise and the run.

```graph
alt: A line that meets the y-axis at -1 and also goes through the point (2, 3).
x: -4..4
y: -5..5
xstep: 1
ystep: 1
y = 2x - 1
point (0, -1)
point (2, 3)
```

It meets the y-axis at -1. From there to $`(2, 3)`$ it's 2 to the right and 4 up, so the slope is $`\frac{4}{2} = 2`$. The equation is $`y = 2x - 1`$.

## What it means

*A printer costs $60, and each page costs $0.05.* After $`x`$ pages you've paid $`y = 0.05x + 60`$ dollars.

- $`b = 60`$ is what you pay before the first page: the **start**.
- $`m = 0.05`$ is what each page adds: the **rate**.

Whenever something starts at one value and changes by the same amount each time, it's a line, and you can write its equation down right away.

## Practice

What are the slope and the y-intercept?

1. $`y = 4x - 7`$
2. $`y = 6 - x`$
3. $`y = \frac{x}{3}`$

Solve for $`y`$.

4. $`5x + y = 2`$
5. $`x - 2y = 6`$
6. $`4x + 3y = -12`$

And three more:

7. A line meets the y-axis at 5 and goes through $`(2, 1)`$. What's its equation?
8. Is $`(10, -14)`$ on the line $`y = -2x + 6`$?
9. A candle is 20 cm high and gets 1.5 cm shorter each hour. Write its height $`h`$ after $`t`$ hours.

:::solution Answers
1. The slope is $`4`$, and the y-intercept is -7.
2. The slope is $`-1`$, and the y-intercept is 6.
3. The slope is $`\frac{1}{3}`$, and the y-intercept is 0. The line goes through the origin.
4. $`y = -5x + 2`$
5. $`y = \frac{1}{2}x - 3`$. Subtract $`x`$ to get $`-2y = -x + 6`$, then divide by -2.
6. $`y = -\frac{4}{3}x - 4`$
7. $`y = -2x + 5`$. The slope is $`\frac{1 - 5}{2 - 0} = -2`$.
8. Yes: $`-2 \cdot 10 + 6 = -14`$.
9. $`h = -1.5t + 20`$. It starts at 20, and the rate is negative.
:::

## Self-check

> [!CHECK]
> - What does $`b`$ do to the line, and what does $`m`$ do?
> - What's the slope of $`y = 5 - 3x`$?
> - What do $`m`$ and $`b`$ mean in a question about money?

## Checkpoint

You can go from an equation to a line and back. Next: [AL14](/tracks/algebra/al14-find-the-line), where you find the equation of a line from any two points.
