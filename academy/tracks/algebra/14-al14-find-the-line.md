---
title: "AL14: Find the equation of a line"
group: "Unit 2: Lines and systems"
summary: Two points decide a line. Work out its equation from them, or from one point and the slope.
---
## What you'll learn

- how to find $`b`$ when you know the slope and one point
- how to find the line through two points
- a second form that skips a step
- how to make a prediction from two measurements

## One point and the slope

*A line has a slope of 3 and goes through $`(2, 1)`$. What's its equation?*

You know half of it: $`y = 3x + b`$. Only $`b`$ is missing. But the point is on the line, so its numbers make the equation true. Put them in:

```math
\begin{aligned}
1 &= 3 \cdot 2 + b && \text{multiply} \\
1 &= 6 + b && \text{subtract 6 from both sides} \\
-5 &= b
\end{aligned}
```

The line is $`y = 3x - 5`$. Test it with the point: $`3 \cdot 2 - 5 = 1`$.

Finding an unknown number by putting in a known point is an idea you'll use again and again, far beyond lines.

## Two points

*Which line goes through $`(-1, 7)`$ and $`(3, -1)`$?*

**First the slope:**

```math
m = \frac{-1 - 7}{3 - (-1)} = \frac{-8}{4} = -2
```

**Then b**, with one of the points. Take $`(3, -1)`$:

```math
\begin{aligned}
-1 &= -2 \cdot 3 + b && \text{multiply} \\
-1 &= -6 + b && \text{add 6 to both sides} \\
5 &= b
\end{aligned}
```

The line is $`y = -2x + 5`$.

**Test with the other point**, the one you didn't use for $`b`$: $`-2 \cdot (-1) + 5 = 7`$. It fits. If you test with the same point again, you won't notice a wrong slope.

Move the points and work out the equation before you look at the values:

```graph
alt: A line through two points A and B that can be moved. Its slope and its y-intercept are shown.
x: -6..6
y: -8..8
xstep: 1
ystep: 2
drag A = (-1, 7) step 1
drag B = (3, -1) step 1
line A B
show "m" = (B_y - A_y)/(B_x - A_x)
show "b" = A_y - (B_y - A_y)/(B_x - A_x)*A_x
```

## Point-slope form

Here's a shortcut. Take a line with slope $`m`$ through a known point $`(x_1, y_1)`$, and let $`(x, y)`$ be any other point on it. The slope between the two is $`m`$:

```math
\frac{y - y_1}{x - x_1} = m
```

Multiply both sides by $`x - x_1`$:

```math
y - y_1 = m(x - x_1)
```

This is the **point-slope form**. You can write it down without finding $`b`$. For a slope of 3 through $`(2, 1)`$ it's $`y - 1 = 3(x - 2)`$. Solve it for $`y`$ if you need the other form:

```math
\begin{aligned}
y - 1 &= 3(x - 2) && \text{multiply out} \\
y - 1 &= 3x - 6 && \text{add 1 to both sides} \\
y &= 3x - 5
\end{aligned}
```

The same line as before.

> [!PITFALL]
> The form **subtracts** the coordinates. For the point $`(-4, 5)`$ and a slope of 2, it's $`y - 5 = 2(x + 4)`$, because $`x - (-4)`$ is $`x + 4`$.

## Upright lines

The line through $`(3, 1)`$ and $`(3, 5)`$ has no slope, so neither form works. But look at its points: every one has an x of 3. The equation is just $`x = 3`$. In the same way, a level line through $`(2, 4)`$ is $`y = 4`$.

> [!PITFALL]
> $`x = 3`$ is the **upright** line, though x is the level axis. Ask yourself which number stays the same for all of its points.

## Make a prediction

*A disk held 120 GB on day 3 and 156 GB on day 7. If it goes on like this, when are its 300 GB full?*

The points are $`(3, 120)`$ and $`(7, 156)`$. The slope is $`\frac{156 - 120}{7 - 3} = 9`$, so 9 GB a day. With $`120 = 9 \cdot 3 + b`$ you get $`b = 93`$. The line is $`y = 9x + 93`$, and now solve for the day:

```math
\begin{aligned}
9x + 93 &= 300 && \text{subtract 93 from both sides} \\
9x &= 207 && \text{divide both sides by 9} \\
x &= 23
\end{aligned}
```

On day 23. "If it goes on like this" is an important part of the question. Two points always lie on a line, so they can't tell you whether the growth really is one.

## Practice

Find the equation of the line.

1. Slope $`2`$, through $`(3, 1)`$
2. Slope $`-4`$, through $`(-1, 6)`$
3. Slope $`\frac{1}{2}`$, through $`(4, -3)`$
4. Through $`(1, 5)`$ and $`(3, 11)`$
5. Through $`(-2, 4)`$ and $`(2, -4)`$
6. Through $`(-3, 1)`$ and $`(6, 7)`$
7. Through $`(-2, 3)`$ and $`(5, 3)`$
8. Through $`(-6, 0)`$ and $`(-6, 9)`$
9. A taxi ride of 4 miles costs $17, and one of 10 miles costs $35. The price is a line. What does a ride of 7 miles cost?

:::solution Answers
1. $`y = 2x - 5`$
2. $`y = -4x + 2`$
3. $`y = \frac{1}{2}x - 5`$
4. $`y = 3x + 2`$
5. $`y = -2x`$. Here $`b`$ is 0.
6. $`y = \frac{2}{3}x + 3`$
7. $`y = 3`$. The line is level.
8. $`x = -6`$. The line is upright.
9. $26. The slope is $`\frac{35 - 17}{10 - 4} = 3`$, and $`17 = 3 \cdot 4 + b`$ gives $`b = 5`$. Then $`3 \cdot 7 + 5 = 26`$.
:::

## Self-check

> [!CHECK]
> - How do you find $`b`$ if you know the slope and a point?
> - Why do you test with the point that you haven't used?
> - What's the equation of the upright line through $`(3, 1)`$?

## Checkpoint

Two points are all you need. Next: [AL15](/tracks/algebra/al15-where-it-meets-the-axes), where a line comes in another form.
