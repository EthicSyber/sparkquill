---
title: "AL12: Slope"
group: "Unit 2: Lines and systems"
summary: Measure how steep a line is with one number, and read that number as a speed or a price.
---
## What you'll learn

- how to work out the slope of a line from two points
- what positive, negative, zero and missing slopes look like
- what the slope means in a real question

## How steep is it?

A road sign says 8%. It means that the road rises 8 feet for every 100 feet you go forward. The **slope** of a line is the same idea:

```math
\text{slope} = \frac{\text{rise}}{\text{run}}
```

The **run** is how far you go to the right, and the **rise** is how far you go up on the way. The usual letter for the slope is $`m`$.

From $`(1, 2)`$ to $`(4, 8)`$ you go 3 to the right and 6 up. So the slope is $`\frac{6}{3} = 2`$: for every step to the right, the line rises by 2.

With letters, for the points $`(x_1, y_1)`$ and $`(x_2, y_2)`$:

```math
m = \frac{y_2 - y_1}{x_2 - x_1}
```

The small numbers are only names: $`x_1`$ is the x of the first point.

Move the points and watch the slope:

```graph
alt: A line through two points A and B that can be moved. The run and the rise between them are drawn as a level and an upright segment.
x: -6..6
y: -6..6
xstep: 1
ystep: 1
drag A = (-2, -1) step 1
drag B = (2, 3) step 1
line A B
segment A (B_x, A_y) "run"
segment (B_x, A_y) B "rise"
show "Run" = B_x - A_x
show "Rise" = B_y - A_y
show "Slope" = (B_y - A_y)/(B_x - A_x)
```

## It's the same everywhere

A straight line is equally steep all along. So you may use **any** two of its points, and in any order. The points $`(1, 2)`$ and $`(4, 8)`$ gave 2. Swapped around:

```math
\frac{2 - 8}{1 - 4} = \frac{-6}{-3} = 2
```

> [!PITFALL]
> Start with the same point on the top and on the bottom. $`\frac{8 - 2}{1 - 4}`$ mixes them up and gives -2, which is the slope of a line that falls.

> [!PITFALL]
> The rise is on top. If you mix up rise and run, a steep line looks flat. Check with your eyes: a line with a slope of more than 1 rises more than it goes to the right.

## Four kinds of slope

| Slope | The line | Example |
|---|---|---|
| positive | rises to the right | from $`(0, 0)`$ to $`(2, 3)`$ |
| negative | falls to the right | from $`(0, 5)`$ to $`(2, 1)`$ |
| zero | is level | from $`(1, 4)`$ to $`(6, 4)`$ |
| none | is upright | from $`(3, 1)`$ to $`(3, 5)`$ |

For the upright line, the run is 0, and you can't divide by 0. Its slope is **undefined**. That's not the same as a slope of 0, which belongs to a level line. In the graph above, put B right above A and look at the value.

## What it means

A slope is always "how much of $`y`$ for each one of $`x`$". On a graph with hours to the right and miles up, it's miles per hour.

*A tank holds 90 liters after 2 minutes and 60 liters after 8 minutes. How fast does it change?*

The points are $`(2, 90)`$ and $`(8, 60)`$:

```math
\frac{60 - 90}{8 - 2} = \frac{-30}{6} = -5
```

It loses 5 liters a minute. The minus sign says that it's getting less.

> [!TIP]
> Write the units into the fraction: liters over minutes. If they don't fit the question, rise and run are the wrong way round.

## Go from the slope to the next point

A slope tells you how to walk along the line. With a slope of $`\frac{2}{3}`$, go 3 to the right and 2 up, and you're on the line again. From $`(1, 1)`$ you reach $`(4, 3)`$, then $`(7, 5)`$. With $`-4`$, which is $`\frac{-4}{1}`$, go 1 to the right and 4 **down**.

## Practice

Find the slope of the line through the two points.

1. $`(1, 3)`$ and $`(4, 9)`$
2. $`(0, 5)`$ and $`(2, 1)`$
3. $`(-3, 2)`$ and $`(5, 2)`$
4. $`(-1, -4)`$ and $`(3, 2)`$
5. $`(6, -2)`$ and $`(-2, 4)`$
6. $`(4, 1)`$ and $`(4, 7)`$

And three more:

7. A line has a slope of $`-3`$ and goes through $`(2, 5)`$. Where is it one step further to the right?
8. A plant is 11 cm high in week 2 and 23 cm in week 6. How much does it grow in a week?
9. A line goes through $`(1, 2)`$ and $`(5, k)`$, and its slope is $`\frac{1}{2}`$. What is $`k`$?

:::solution Answers
1. $`2`$. The rise is 6, the run is 3.
2. $`-2`$. It falls by 4 on a run of 2.
3. $`0`$. The line is level.
4. $`\frac{3}{2}`$, from $`\frac{2 - (-4)}{3 - (-1)} = \frac{6}{4}`$.
5. $`-\frac{3}{4}`$, from $`\frac{4 - (-2)}{-2 - 6} = \frac{6}{-8}`$.
6. Undefined. The run is 0, so the line is upright.
7. $`(3, 2)`$. One to the right, 3 down.
8. 3 cm. $`\frac{23 - 11}{6 - 2} = \frac{12}{4} = 3`$
9. $`k = 4`$. The run is 4, so the rise is $`\frac{1}{2} \cdot 4 = 2`$.
:::

## Self-check

> [!CHECK]
> - Why doesn't it matter which two points of a line you take?
> - What's the difference between a slope of 0 and an undefined slope?
> - What does the slope mean if $`x`$ is in hours and $`y`$ in dollars?

## Checkpoint

You can say how steep a line is. Next: [AL13](/tracks/algebra/al13-slope-and-start), where you see the slope in the equation without any work.
