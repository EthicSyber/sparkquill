---
title: "AL4: Two steps, in the right order"
group: "Unit 1: Solving equations"
summary: Solve equations such as 2x + 3 = 11 by undoing the last thing first.
---
## What you'll learn

- how to see what happened to the letter, and in which order
- why you undo the last thing first
- how to handle equations where the letter is subtracted

## Shoes and socks

In the morning you put on socks, then shoes. In the evening the shoes come off first. Undoing goes **backwards**.

In $`2x + 3 = 11`$, start with $`x`$ and ask what happened to it:

1. it was multiplied by 2
2. then 3 was added

So undo the 3 first, then the 2:

```math
\begin{aligned}
2x + 3 &= 11 && \text{subtract 3 from both sides} \\
2x &= 8 && \text{divide both sides by 2} \\
x &= 4
\end{aligned}
```

Test: $`2 \cdot 4 + 3 = 11`$.

> [!NOTE]
> Could you divide by 2 first? Yes, if you divide **everything**: $`x + \frac{3}{2} = \frac{11}{2}`$. It's correct, but now there are fractions. Undoing the last thing first keeps the numbers simple.

> [!PITFALL]
> Dividing $`2x + 3 = 11`$ by 2 doesn't give $`x + 3 = 5.5`$. The 3 has to be divided too, because it's part of the left side.

## More shapes of the same thing

**With a division.** First multiplied by $`\frac{1}{4}`$, then 5 subtracted:

```math
\begin{aligned}
\frac{x}{4} - 5 &= -2 && \text{add 5 to both sides} \\
\frac{x}{4} &= 3 && \text{multiply both sides by 4} \\
x &= 12
\end{aligned}
```

**With a sum on top.** Here the adding came first, and then the division, so the division is undone first:

```math
\begin{aligned}
\frac{x + 7}{3} &= 5 && \text{multiply both sides by 3} \\
x + 7 &= 15 && \text{subtract 7 from both sides} \\
x &= 8
\end{aligned}
```

**When the letter is subtracted.** $`10 - 3x`$ is $`10 + (-3x)`$. The $`x`$ was multiplied by **-3**, and then 10 was added:

```math
\begin{aligned}
10 - 3x &= 25 && \text{subtract 10 from both sides} \\
-3x &= 15 && \text{divide both sides by } -3 \\
x &= -5
\end{aligned}
```

Test: $`10 - 3 \cdot (-5) = 10 + 15 = 25`$.

> [!PITFALL]
> After subtracting 10 from $`10 - 3x`$, the minus sign stays: it's $`-3x`$, not $`3x`$.

## When the answer isn't whole

It often isn't, and that's no sign of a mistake:

```math
\begin{aligned}
6x + 1 &= 5 && \text{subtract 1 from both sides} \\
6x &= 4 && \text{divide both sides by 6} \\
x &= \frac{2}{3}
\end{aligned}
```

Keep the fraction. $`\frac{2}{3}`$ is exact, and 0.67 is not. Test: $`6 \cdot \frac{2}{3} + 1 = 4 + 1 = 5`$.

## Watch it work

The left side is $`ax + b`$ and the right side is $`c`$. Set your own equation, solve it on paper, then check it against the graph. The solution is where the slanted line reaches the level one:

```graph
alt: The line y = ax + b and the level line y = c. They cross where ax + b = c.
x: -10..10
y: -15..15
slider a = 2 (1..5 step 1)
slider b = 3 (-9..9 step 1)
slider c = 11 (-14..14 step 1)
y = a*x + b "left side"
y = c "right side"
point ((c - b)/a, c)
show "Solution" = (c - b)/a
```

## Practice

Solve, and test each answer.

1. $`3x + 4 = 19`$
2. $`5x - 8 = -23`$
3. $`\frac{x}{2} + 6 = 1`$
4. $`7 - x = 12`$
5. $`-4x + 9 = 1`$
6. $`\frac{x - 5}{4} = -3`$
7. $`15 = 2x - 1`$
8. $`8x + 3 = 9`$
9. $`4 - 5x = -11`$

:::solution Answers
1. $`x = 5`$. Subtract 4, divide by 3.
2. $`x = -3`$. Add 8, divide by 5.
3. $`x = -10`$. Subtract 6 to get $`\frac{x}{2} = -5`$, multiply by 2.
4. $`x = -5`$. Subtract 7 to get $`-x = 5`$, divide by -1.
5. $`x = 2`$. Subtract 9 to get $`-4x = -8`$, divide by -4.
6. $`x = -7`$. Multiply by 4 to get $`x - 5 = -12`$, add 5.
7. $`x = 8`$. Add 1, divide by 2.
8. $`x = \frac{3}{4}`$. Subtract 3 to get $`8x = 6`$, divide by 8.
9. $`x = 3`$. Subtract 4 to get $`-5x = -15`$, divide by -5.
:::

## Self-check

> [!CHECK]
> - In $`\frac{x + 7}{3} = 5`$, why does the 3 go first?
> - What's the coefficient of $`x`$ in $`10 - 3x`$?
> - How do you know that $`\frac{2}{3}`$ is right without looking it up?

## Checkpoint

You undo steps backwards, and it doesn't matter where the letter stands. Next: [AL5](/tracks/algebra/al05-tidy-up-first), where each side needs tidying first.
