---
title: "AL18: Solve a system by substitution"
group: "Unit 2: Lines and systems"
summary: Use one equation to get rid of a letter in the other one, and a system turns into an equation you can already solve.
---
## What you'll learn

- how to turn two equations with two letters into one with one letter
- how to get the second number
- what it looks like when there's no solution

## Replace a letter by what it is

```math
\begin{cases} y = x + 3 \\ 2x + y = 12 \end{cases}
```

The first equation says that $`y`$ **is** $`x + 3`$. Then you may write $`x + 3`$ wherever there's a $`y`$, also in the second equation:

```math
\begin{aligned}
2x + (x + 3) &= 12 && \text{collect like terms} \\
3x + 3 &= 12 && \text{subtract 3 from both sides} \\
3x &= 9 && \text{divide both sides by 3} \\
x &= 3
\end{aligned}
```

One letter is gone, and the rest is unit 1. You're not done yet: $`y`$ is missing. Put $`x = 3`$ into the equation that already says what $`y`$ is: $`y = 3 + 3 = 6`$.

The solution is $`(3, 6)`$. Test it in **both**: $`6 = 3 + 3`$ and $`2 \cdot 3 + 6 = 12`$.

This is **substitution**, which means replacing.

## The plan

1. Solve one of the equations for one letter. Choose the letter that has no number in front of it.
2. Put what you got into the **other** equation, in parentheses.
3. Solve it. That's the first number.
4. Put that number into the equation from step 1. That's the second one.
5. Test the pair in both of the equations you started with.

```math
\begin{cases} 3x - 2y = 16 \\ x + 4y = -4 \end{cases}
```

In the second equation, $`x`$ stands without a number, so solve that one for $`x`$: $`x = -4y - 4`$. Then into the first one:

```math
\begin{aligned}
3(-4y - 4) - 2y &= 16 && \text{multiply out} \\
-12y - 12 - 2y &= 16 && \text{collect like terms} \\
-14y - 12 &= 16 && \text{add 12 to both sides} \\
-14y &= 28 && \text{divide both sides by } -14 \\
y &= -2
\end{aligned}
```

Now $`x`$: $`-4 \cdot (-2) - 4 = 4`$. The solution is $`(4, -2)`$.

Test: $`3 \cdot 4 - 2 \cdot (-2) = 16`$ and $`4 + 4 \cdot (-2) = -4`$.

> [!PITFALL]
> Without the parentheses, the 3 reaches only the first term. This is [AL2](/tracks/algebra/al02-like-terms-and-parentheses) again, and it's the most common mistake with substitution.

> [!PITFALL]
> Put it into the **other** equation. If you put $`x = -4y - 4`$ back into $`x + 4y = -4`$, you get $`-4 = -4`$. That's true and tells you nothing.

> [!TIP]
> The pair is always written x first, also when you found $`y`$ first.

## When the letters vanish

```math
\begin{cases} y = 2x + 1 \\ 4x - 2y = 6 \end{cases}
```

```math
\begin{aligned}
4x - 2(2x + 1) &= 6 && \text{multiply out} \\
4x - 4x - 2 &= 6 && \text{collect like terms} \\
-2 &= 6
\end{aligned}
```

You know this ending from [AL8](/tracks/algebra/al08-none-one-or-all). It's never true, so the system has no solution, and the lines are parallel. If something like $`-2 = -2`$ is left, both equations describe the same line, and every point on it is a solution.

## Practice

Solve, and test the pair in both equations.

1. $`y = 2x`$ and $`x + y = 9`$
2. $`x = y - 4`$ and $`3x + y = 8`$
3. $`y = 3x - 5`$ and $`y = -x + 7`$
4. $`x + 2y = 1`$ and $`2x - 3y = 16`$
5. $`4x + y = -1`$ and $`5x - 2y = 15`$
6. $`y = 2 - x`$ and $`3x + 3y = 7`$
7. $`x - y = 2`$ and $`4x + 6y = 13`$
8. $`x = 3y + 2`$ and $`2x - 6y = 4`$

:::solution Answers
1. $`(3, 6)`$, from $`x + 2x = 9`$.
2. $`(1, 5)`$, from $`3(y - 4) + y = 8`$.
3. $`(3, 4)`$. Both are $`y`$, so $`3x - 5 = -x + 7`$.
4. $`(5, -2)`$, from $`2(1 - 2y) - 3y = 16`$.
5. $`(1, -5)`$, from $`5x - 2(-4x - 1) = 15`$.
6. No solution. $`3x + 3(2 - x) = 7`$ leaves 6 and 7, which aren't the same.
7. $`\left(\frac{5}{2}, \frac{1}{2}\right)`$, from $`4(y + 2) + 6y = 13`$.
8. Every point of the line. $`2(3y + 2) - 6y = 4`$ leaves $`4 = 4`$.
:::

## Self-check

> [!CHECK]
> - Which letter do you solve for first, and in which equation?
> - Why do you need parentheses when you substitute?
> - You found $`x = 3`$. What's left to do?

## Checkpoint

You can solve every system of two linear equations. Next: [AL19](/tracks/algebra/al19-elimination), a second way that's often much shorter.
