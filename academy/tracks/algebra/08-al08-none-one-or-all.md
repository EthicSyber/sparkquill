---
title: "AL8: None, one or all"
group: "Unit 1: Solving equations"
summary: What it means when the letter disappears while you solve, and how to tell no solution from every number.
---
## What you'll learn

- the three things that can happen when you solve a linear equation
- what to conclude from a last line such as "6 = 5" or "6 = 6"
- how to see it coming

## The letter disappears

Solve this one with the plan you know:

```math
\begin{aligned}
2(x + 3) &= 2x + 5 && \text{multiply out} \\
2x + 6 &= 2x + 5 && \text{subtract } 2x \text{ from both sides} \\
6 &= 5
\end{aligned}
```

You made no mistake. Every step kept the solutions the same, so the first equation has exactly the solutions of the last one. And $`6 = 5`$ is never true, whatever $`x`$ is. So there is **no solution**.

It makes sense if you look at the second line: twice a number plus 6 can't be the same as twice that number plus 5.

Now change one number:

```math
\begin{aligned}
2(x + 3) &= 2x + 6 && \text{multiply out} \\
2x + 6 &= 2x + 6 && \text{subtract } 2x \text{ from both sides} \\
6 &= 6
\end{aligned}
```

$`6 = 6`$ is always true, whatever $`x`$ is. So **every number** is a solution. An equation like this is called an **identity**: both sides are the same expression, written in two ways.

## All three on a graph

Each side is a line. Change the slope and the height of the left one:

```graph
alt: The line y = 2x + 1 stays where it is. A second line y = ax + b can be tilted and moved. They can cross once, run side by side, or lie on top of each other.
x: -8..8
y: -10..10
slider a = 1 (-1..3 step 1)
slider b = -2 (-5..5 step 1)
y = a*x + b "left side"
y = 2x + 1 "right side"
show "Difference of the slopes" = a - 2
show "Difference of the heights" = b - 1
```

| The lines | The equation has |
|---|---|
| cross once | **one** solution |
| run side by side: the same slope, a different height | **no** solution |
| lie on top of each other: the same slope and height | **every number** as a solution |

Two straight lines can't meet in exactly two places, so a linear equation never has exactly two solutions.

> [!PITFALL]
> $`x = 0`$ and "no solution" are not the same. If the last line is $`5x = 0`$, divide by 5: the solution is the number 0. You have no solution only when the letter is gone and what's left is false.

## See it coming

After steps 1 and 2 of the plan, both sides look like $`ax + b`$. Compare them:

- different coefficients of $`x`$: one solution, so carry on
- the same coefficient, different numbers: no solution
- everything the same: every number

> [!NOTE]
> "No solution" is a useful answer. If two phone plans cost the same per month, and one has a joining fee, then the question of when they'll have cost the same has a clear answer: never.

## Practice

Solve. Say "no solution" or "every number" where it's true.

1. $`3x + 4 = 3x - 1`$
2. $`4(x - 2) = 4x - 8`$
3. $`5x + 3 = 2x + 3`$
4. $`2(3x + 1) = 6x + 1`$
5. $`x + 2(x - 4) = 3x - 8`$
6. $`7 - (x - 2) = 9 - x`$
7. $`\frac{x + 1}{2} = \frac{x}{2}`$
8. For which number $`k`$ does $`kx + 3 = 4x + 10`$ have no solution?

:::solution Answers
1. No solution. Subtract $`3x`$, and a false claim is left: 4 and -1 aren't the same.
2. Every number. Multiplied out, the left side is the right side.
3. $`x = 0`$. $`3x = 0`$, and 0 is a perfectly good solution.
4. No solution. The left side is $`6x + 2`$.
5. Every number. The left side is $`3x - 8`$.
6. Every number. The left side is $`7 - x + 2`$.
7. No solution. Multiply by 2: the left side is $`x + 1`$ and the right side is $`x`$.
8. $`k = 4`$. Then the slopes are the same, and the heights 3 and 10 aren't. For any other $`k`$ there's one solution.
:::

## Self-check

> [!CHECK]
> - What do you conclude from a last line of 6 = 5? And from 6 = 6?
> - What do the graphs look like when there's no solution?
> - Why is $`x = 0`$ not "no solution"?

## Checkpoint

You can read every ending an equation can have. Next: [AL9](/tracks/algebra/al09-solve-a-formula), where there's more than one letter.
