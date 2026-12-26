---
title: "AL6: Letters on both sides"
group: "Unit 1: Solving equations"
summary: Move every letter to one side with the rule you already know, and see the solution as the place where two lines meet.
---
## What you'll learn

- how to get the letters together on one side
- which side to choose so that the signs stay easy
- what a solution looks like on a graph

## You can subtract letters too

$`2x`$ is a number, even if you don't know which one. So you may subtract it from both sides, like any other number:

```math
\begin{aligned}
5x - 7 &= 2x + 8 && \text{subtract } 2x \text{ from both sides} \\
3x - 7 &= 8 && \text{add 7 to both sides} \\
3x &= 15 && \text{divide both sides by 3} \\
x &= 5
\end{aligned}
```

Test both sides separately:

- left: $`5 \cdot 5 - 7 = 18`$
- right: $`2 \cdot 5 + 8 = 18`$

After the first step it's an equation you already know how to solve. That's how most of algebra works: turn a new problem into an old one.

## Which side?

Either side works. If you move the **smaller** letter term, the coefficient stays positive and there are fewer signs to lose:

```math
\begin{aligned}
2x + 9 &= 6x - 3 && \text{subtract } 2x \text{ from both sides} \\
9 &= 4x - 3 && \text{add 3 to both sides} \\
12 &= 4x && \text{divide both sides by 4} \\
3 &= x
\end{aligned}
```

With negative coefficients, the smaller one is the one further to the left on the number line. In $`4 - 5x = 2x + 18`$ the terms are $`-5x`$ and $`2x`$, so **add** $`5x`$ to both sides:

```math
\begin{aligned}
4 - 5x &= 2x + 18 && \text{add } 5x \text{ to both sides} \\
4 &= 7x + 18 && \text{subtract 18 from both sides} \\
-14 &= 7x && \text{divide both sides by 7} \\
-2 &= x
\end{aligned}
```

> [!PITFALL]
> $`5x`$ on the left and $`2x`$ on the right don't make $`7x`$. You can collect like terms only when they're on the **same** side. Across the equals sign you subtract from both sides.

## What it looks like

Two plans for a virtual server. Plan A costs $20 to set up and $5 a month. Plan B costs nothing to set up and $9 a month. When have you paid the same?

After $`x`$ months, plan A has cost $`5x + 20`$ dollars and plan B $`9x`$ dollars. Each one is a line:

```graph
title: What two plans cost
alt: Two rising lines. Plan A, y = 5x + 20, starts higher and rises slowly. Plan B, y = 9x, starts at 0 and rises faster. They cross at 5 months and 45 dollars.
x: 0..10
y: 0..90
xstep: 1
ystep: 10
slider m = 2 (0..10 step 1)
y = 5x + 20 "Plan A"
y = 9x "Plan B"
point (m, 5*m + 20)
point (m, 9*m)
show "Months" = m
show "Plan A costs" = 5*m + 20
show "Plan B costs" = 9*m
```

"When do they cost the same?" is the equation $`5x + 20 = 9x`$:

```math
\begin{aligned}
5x + 20 &= 9x && \text{subtract } 5x \text{ from both sides} \\
20 &= 4x && \text{divide both sides by 4} \\
5 &= x
\end{aligned}
```

The solution of an equation is the place on the x-axis where the graphs of its two sides meet. Before 5 months plan B is cheaper, and after that plan A is.

## The whole plan

1. Multiply out the parentheses.
2. Collect like terms on each side.
3. **Get the letters on one side and the plain numbers on the other.**
4. Divide by the coefficient.
5. Test in the first equation.

```math
\begin{aligned}
4(x - 1) + 3 &= 2(3x + 5) - 3 && \text{multiply out} \\
4x - 4 + 3 &= 6x + 10 - 3 && \text{collect like terms} \\
4x - 1 &= 6x + 7 && \text{subtract } 4x \text{ from both sides} \\
-1 &= 2x + 7 && \text{subtract 7 from both sides} \\
-8 &= 2x && \text{divide both sides by 2} \\
-4 &= x
\end{aligned}
```

Test: the left side is $`4 \cdot (-5) + 3 = -17`$ and the right side is $`2 \cdot (-7) - 3 = -17`$.

## Practice

Solve, and test each answer.

1. $`7x = 4x + 12`$
2. $`6x + 1 = 2x + 21`$
3. $`3x - 5 = 8x + 10`$
4. $`9 - x = 2x`$
5. $`5(x - 2) = 3x + 4`$
6. $`2(4x + 1) = 5(x - 2)`$
7. $`7 - 3(x + 1) = x - 8`$
8. Gym A costs $30 to join and $15 a month. Gym B costs $25 a month and nothing to join. After how many months have you paid the same?

:::solution Answers
1. $`x = 4`$. Subtract $`4x`$.
2. $`x = 5`$. $`4x = 20`$
3. $`x = -3`$. Subtract $`3x`$ and 10: $`-15 = 5x`$
4. $`x = 3`$. Add $`x`$: $`9 = 3x`$
5. $`x = 7`$. $`5x - 10 = 3x + 4`$
6. $`x = -4`$. $`8x + 2 = 5x - 10`$
7. $`x = 3`$. $`4 - 3x = x - 8`$, so $`12 = 4x`$
8. $`30 + 15x = 25x`$, so $`30 = 10x`$ and $`x = 3`$. After 3 months, both cost $75.
:::

## Self-check

> [!CHECK]
> - Why may you subtract $`2x`$ from both sides when you don't know what $`x`$ is?
> - Which letter term do you move, and why?
> - What does the solution of $`5x + 20 = 9x`$ mean on the graph?

## Checkpoint

You can solve every linear equation with whole numbers. Next: [AL7](/tracks/algebra/al07-fractions-and-decimals), where one step gets rid of all the fractions.
