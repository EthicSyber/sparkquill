---
title: "AT5: Slide a graph"
group: "Unit 1: Functions"
summary: Add outside, and the graph moves up. Subtract inside, and it moves to the right.
---
## What you'll learn

- how to move a graph up, down, left and right
- why the move to the side goes the "wrong" way
- how to read both moves off a rule

## Up and down

Take any function $`f`$ and add 3 to each result. Then every point of the graph moves 3 up:

> **The graph of $`f(x) + k`$ is the graph of $`f(x)`$, moved up by $`k`$.** If $`k`$ is negative, it moves down.

The change happens **after** the machine, on what comes out. So it changes the heights.

## Left and right

Now change what goes **in**. Move both sliders and watch:

```graph
alt: The V of the absolute value, dashed at its old place, and the same V moved to the right by h and up by k with two sliders.
title: y = |x - h| + k
x: -6..8
y: -3..8
xstep: 1
ystep: 1
slider h = 3 (-4..6 step 1)
slider k = 1 (-2..4 step 1)
y = |x|
y = |x - h| + k
point (h, k)
```

> **The graph of $`f(x - h)`$ is the graph of $`f(x)`$, moved to the right by $`h`$.** If $`h`$ is negative, it moves to the left.

**Why to the right, when there's a minus sign?** Say that $`f`$ does something special at 0, such as the corner of $`|x|`$. In $`f(x - 3)`$, the machine gets 3 less than $`x`$. So it gets its 0 only when $`x`$ is 3. The corner now lies at 3.

In other words: everything happens 3 later. Later on the x-axis means further to the right.

> [!PITFALL]
> $`f(x + 2)`$ moves the graph to the **left**. Ask yourself for which $`x`$ the parentheses are 0: for -2. That's where the old 0 is now.

You've seen this before. The vertex of $`(x - 5)^2 + 2`$ is $`(5, 2)`$. That's the parabola $`x^2`$, moved 5 to the right and 2 up. Now you know that it works for **every** graph.

## Read the moves

| Rule | What it is |
|---|---|
| $`\sqrt{x} - 4`$ | the root, 4 down |
| $`\sqrt{x - 4}`$ | the root, 4 to the right |
| $`(x + 1)^2 + 6`$ | the parabola, 1 to the left and 6 up |
| $`\dfrac{1}{x - 2} + 3`$ | the graph of $`\frac{1}{x}`$, 2 to the right and 3 up |

## Write the new rule

*The graph of $`f(x) = x^2 - 4x`$ is moved 1 to the left and 5 up. What's the new rule?* Put $`x + 1`$ in place of **every** $`x`$, and add 5 at the end:

```math
(x + 1)^2 - 4(x + 1) + 5 = x^2 + 2x + 1 - 4x - 4 + 5 = x^2 - 2x + 2
```

> [!TIP]
> Check one point. The old graph goes through $`(0, 0)`$, so the new one has to go through $`(-1, 5)`$. And $`(-1)^2 - 2 \cdot (-1) + 2 = 5`$. It fits.

Domain and range move along. For $`\sqrt{x}`$, they're $`x \ge 0`$ and $`y \ge 0`$. For $`\sqrt{x - 4} + 1`$, they're $`x \ge 4`$ and $`y \ge 1`$.

## Practice

1. The graph of $`y = x^2`$ is moved 7 up. What's the new equation?
2. The graph of $`y = x^2`$ is moved 7 to the right. What's the new equation?
3. The graph of $`y = |x|`$ is moved 3 to the left and 2 down. What's the new equation?
4. The graph of $`y = \sqrt{x}`$ is moved 5 to the right and 1 up. What's the new equation?
5. The graph of $`y = \frac{1}{x}`$ is moved 6 to the left. What's the new equation?
6. The graph of $`y = x^2 + 3x`$ is moved 2 to the right. What's the new equation, multiplied out?
7. Where does the corner of $`y = |x + 4| - 9`$ lie?
8. The point $`(2, 5)`$ lies on the graph of $`f`$. Which point lies on the graph of $`f(x - 3) + 1`$?
9. The point $`(2, 5)`$ lies on the graph of $`f`$. Which point lies on the graph of $`f(x + 6)`$?
10. What's the range of $`f(x) = |x - 8| - 3`$?

:::solution Answers
1. $`y = x^2 + 7`$
2. $`y = (x - 7)^2`$
3. $`y = |x + 3| - 2`$
4. $`y = \sqrt{x - 5} + 1`$
5. $`y = \frac{1}{x + 6}`$
6. $`y = x^2 - x - 2`$, from $`(x - 2)^2 + 3(x - 2)`$.
7. $`(-4, -9)`$
8. $`(5, 6)`$: 3 to the right and 1 up.
9. $`(-4, 5)`$: 6 to the left.
10. $`y \ge -3`$. Moving to the side doesn't change the heights.
:::

## Self-check

> [!CHECK]
> - Which change happens before the machine, and which one after it?
> - Why does $`f(x - 3)`$ move the graph to the right?
> - What happens to the domain when the graph moves to the side?

## Checkpoint

Adding moves a graph. What does multiplying do? [AT6](/tracks/algebra-2/at06-flip-and-stretch).
