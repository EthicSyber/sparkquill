---
title: "AL19: Solve a system by elimination"
group: "Unit 2: Lines and systems"
summary: Add two equations so that one letter cancels, and choose what to multiply by so that it does.
---
## What you'll learn

- why you may add two equations
- how to make a letter cancel
- when to use elimination and when substitution

## Add the equations

```math
\begin{cases} 3x + 2y = 16 \\ 5x - 2y = 8 \end{cases}
```

You may add the same thing to both sides of an equation. The second equation says that $`5x - 2y`$ and 8 **are** the same thing. So add $`5x - 2y`$ to the left side of the first equation, and 8 to its right side:

```math
\begin{aligned}
3x + 2y + 5x - 2y &= 16 + 8 \\
8x &= 24 \\
x &= 3
\end{aligned}
```

The $`2y`$ and the $`-2y`$ cancel, and only one letter is left. That's **elimination**.

Put $`x = 3`$ into one of the equations, whichever is easier:

```math
\begin{aligned}
3 \cdot 3 + 2y &= 16 && \text{subtract 9 from both sides} \\
2y &= 7 && \text{divide both sides by 2} \\
y &= \frac{7}{2}
\end{aligned}
```

The solution is $`\left(3, \frac{7}{2}\right)`$. Test it in the other equation: $`5 \cdot 3 - 2 \cdot \frac{7}{2} = 15 - 7 = 8`$.

## Make it cancel

Usually nothing cancels by itself. Then multiply an equation first, on **both** sides, so that one letter gets opposite numbers in front:

```math
\begin{cases} 2x + 3y = 7 \\ 5x - y = 9 \end{cases}
```

There's a $`3y`$ in the first equation, so make the second one contain $`-3y`$. Multiply it by 3: $`15x - 3y = 27`$. Now add:

```math
\begin{aligned}
2x + 3y + 15x - 3y &= 7 + 27 \\
17x &= 34 \\
x &= 2
\end{aligned}
```

From $`5 \cdot 2 - y = 9`$ you get $`y = 1`$. The solution is $`(2, 1)`$. Test the first equation: $`2 \cdot 2 + 3 \cdot 1 = 7`$.

**Sometimes both have to change:**

```math
\begin{cases} 4x + 3y = 1 \\ 6x + 5y = 3 \end{cases}
```

For the $`x`$, the smallest number that 4 and 6 both go into is 12. Multiply the first equation by 3 and the second one by **-2**:

- $`12x + 9y = 3`$
- $`-12x - 10y = -6`$

Added up, they leave $`-y = -3`$, so $`y = 3`$. Then $`4x + 9 = 1`$ gives $`x = -2`$. The solution is $`(-2, 3)`$. Test the second equation: $`6 \cdot (-2) + 5 \cdot 3 = 3`$.

> [!PITFALL]
> Multiply the right side as well. $`5x - y = 9`$ times 3 is $`15x - 3y = 27`$, not $`15x - 3y = 9`$.

> [!TIP]
> You can also subtract the equations when the numbers in front are the same. But then every sign of the second one turns around, and one of them is easily forgotten. Multiplying by a negative number and **adding** is safer.

## What it looks like

Adding a multiple of one equation to the other gives a new line, and it goes through the same crossing point. Move the slider: the third line turns around the solution. When it's upright, the $`y`$ is gone, and you can read off $`x`$.

```graph
alt: The lines 2x + 3y = 7 and 5x - y = 9 cross at (2, 1). A third line, the first equation plus k times the second, turns around that point as k changes. At k = 3 it is upright, at x = 2.
x: -3..7
y: -5..7
xstep: 1
ystep: 1
slider k = 1 (0..3 step 0.25)
line (2, 1) (5, -1) "2x + 3y = 7"
line (2, 1) (3, 6) "5x - y = 9"
line (2, 1) (2 + 3 - k, 1 - 2 - 5*k) "sum"
point (2, 1)
show "k" = k
show "Number at x" = 2 + 5*k
show "Number at y" = 3 - k
```

## Which way?

| The system | Use |
|---|---|
| one equation says $`y = …`$ or $`x = …`$ | substitution |
| a letter stands without a number | substitution, or elimination |
| both have the form $`Ax + By = C`$ | elimination |
| both say $`y = …`$ | set the two right sides equal |

Both ways give the same answer, so you can't choose wrong. You can only choose the longer one.

If both letters cancel, look at what's left, as in [AL18](/tracks/algebra/al18-substitution). Something false means no solution. Something true means every point of the line.

## Practice

Solve, and test the pair.

1. $`x + y = 10`$ and $`x - y = 4`$
2. $`2x + 5y = 1`$ and $`-2x + 3y = 7`$
3. $`3x + y = 5`$ and $`4x - 2y = 10`$
4. $`x + 4y = 6`$ and $`3x + 2y = 8`$
5. $`2x + 3y = 4`$ and $`5x + 4y = 3`$
6. $`6x - 4y = 5`$ and $`-3x + 2y = 1`$
7. $`7x - 2y = -8`$ and $`3x + 5y = 20`$
8. $`2x - 6y = 8`$ and $`-3x + 9y = -12`$

:::solution Answers
1. $`(7, 3)`$. Adding gives $`2x = 14`$.
2. $`(-2, 1)`$. Adding gives $`8y = 8`$.
3. $`(2, -1)`$. The first one times 2, added, gives $`10x = 20`$.
4. $`(2, 1)`$. The second one times -2, added, gives $`-5x = -10`$.
5. $`(-1, 2)`$. Multiply by 5 and by -2, and $`7y = 14`$ is left.
6. No solution. The second one times 2, added, leaves 0 on the left and 7 on the right.
7. $`(0, 4)`$. Multiply by 5 and by 2, and $`41x = 0`$ is left.
8. Every point of the line. Multiply by 3 and by 2, and both sides are 0.
:::

[Endless equations](/decks/generate:equations) has systems too: choose **Two equations** under Category.

## Self-check

> [!CHECK]
> - Why may you add one equation to another?
> - What do you multiply by to cancel the $`y`$ in $`2x + 3y = 7`$ and $`5x - 2y = 9`$?
> - Both letters cancel, and 0 = 5 is left. What does it mean?

## Checkpoint

You have two ways to solve a system. Next: [AL20](/tracks/algebra/al20-two-unknowns-in-words), where you use them on real questions.
