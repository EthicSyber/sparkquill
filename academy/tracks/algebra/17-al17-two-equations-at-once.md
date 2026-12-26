---
title: "AL17: Two equations at once"
group: "Unit 2: Lines and systems"
summary: What a system of equations asks, how to see its solution on a graph, and how to know in advance whether there is one.
---
## What you'll learn

- what it means to solve a system
- how to read the solution from a graph, and how to test it
- when a system has no solution, or endlessly many

## Two conditions

*Two numbers add up to 7. The first is 1 more than the second. Which are they?*

With $`x`$ and $`y`$ for the numbers, there are two equations, and **both** have to be true for the same pair:

```math
\begin{cases} x + y = 7 \\ x - y = 1 \end{cases}
```

This is a **system of equations**. The first equation alone has endlessly many solutions: $`(1, 6)`$, $`(2, 5)`$, $`(5, 2)`$ and so on. The second one has too: $`(1, 0)`$, $`(2, 1)`$, $`(5, 4)`$. A solution of the system is a pair that's in both lists. Here it's $`(4, 3)`$.

> [!PITFALL]
> The solution of a system is **one pair**, not two solutions. Always give both numbers, and test them in both equations. $`(5, 2)`$ passes the first test and fails the second.

## See it

The graph of an equation is all of its solutions. So a pair that solves both equations lies on both lines: it's the point where they **cross**.

```math
\begin{cases} y = 2x - 1 \\ y = -x + 5 \end{cases}
```

Draw both lines as in [AL13](/tracks/algebra/al13-slope-and-start). Then move the point to where they cross:

```graph
alt: Two lines, y = 2x - 1 and y = -x + 5, cross at one point. A third point P can be moved, and for each equation the difference between its two sides is shown.
x: -3..7
y: -4..8
xstep: 1
ystep: 1
y = 2x - 1 "first"
y = -x + 5 "second"
drag P = (0, 2) step 1
show "First: y - (2x - 1)" = P_y - 2*P_x + 1
show "Second: y - (-x + 5)" = P_y + P_x - 5
```

When both differences are 0, both equations are true. The lines cross at $`(2, 3)`$. Test it:

- first: $`2 \cdot 2 - 1 = 3`$
- second: $`-2 + 5 = 3`$

You've met this picture before. In [AL6](/tracks/algebra/al06-letters-on-both-sides) you drew both sides of one equation. $`2x - 1 = -x + 5`$ asks the same question, and its solution is the x of the point.

## How many solutions?

Two lines can do three things, and you can tell which from the form $`y = mx + b`$:

| Slopes | y-intercepts | The lines | Solutions |
|---|---|---|---|
| different | any | cross once | one |
| the same | different | are parallel | none |
| the same | the same | are the same line | every point of the line |

For example:

```math
\begin{cases} y = 3x + 1 \\ y = 3x - 2 \end{cases}
```

has no solution: a number can't be 1 more and 2 less than the same thing. And here:

```math
\begin{cases} x + y = 4 \\ 2x + 2y = 8 \end{cases}
```

the second equation is the first one times 2. It says nothing new, so every point of the line is a solution.

## The limits of a drawing

What if the lines cross at $`\left(\frac{7}{3}, \frac{11}{5}\right)`$? On paper you'd read something like 2.3 and 2.2, and the test would fail by a little. A graph shows **how many** solutions there are and **about where**. For the exact pair, you need to calculate. The next two lessons show two ways.

## Practice

Is the pair a solution of the system?

1. $`(3, 2)`$ for $`x + y = 5`$ and $`2x - y = 4`$
2. $`(1, 4)`$ for $`y = 3x + 1`$ and $`x + y = 6`$
3. $`(-2, 0)`$ for $`x - 3y = -2`$ and $`4x + y = -8`$

Draw both lines on squared paper and find the solution.

4. $`y = x + 1`$ and $`y = -x + 5`$
5. $`y = \frac{1}{2}x`$ and $`y = 2x - 6`$
6. $`x + y = 3`$ and $`y = x - 7`$

How many solutions are there? You don't need to draw.

7. $`y = 4x - 1`$ and $`y = 4x + 6`$
8. $`y = 2x + 3`$ and $`y = 3x + 2`$
9. $`y = -x + 2`$ and $`3x + 3y = 6`$

:::solution Answers
1. Yes: $`3 + 2 = 5`$ and $`2 \cdot 3 - 2 = 4`$.
2. No. The first one is true, but $`1 + 4 = 5`$, not 6.
3. Yes: $`-2 - 3 \cdot 0 = -2`$ and $`4 \cdot (-2) + 0 = -8`$.
4. $`(2, 3)`$
5. $`(4, 2)`$
6. $`(5, -2)`$
7. None. The slopes are the same and the intercepts are not, so the lines are parallel.
8. One, because the slopes are different.
9. Endlessly many. The second one, solved for $`y`$, is the first one.
:::

## Self-check

> [!CHECK]
> - What does a pair have to do to be a solution of a system?
> - What do you see on the graph when a system has no solution?
> - Why isn't a drawing enough to solve every system?

## Checkpoint

You know what you're looking for. Next: [AL18](/tracks/algebra/al18-substitution), where you find it without drawing.
