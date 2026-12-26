---
title: "AL60: Complete the square with a number in front"
group: "Unit 7: Quadratic equations"
summary: One division at the start, and it's the lesson before again.
---
## What you'll learn

- how to start when $`x^2`$ has a number in front
- how to work with the fractions that turn up
- how to write any quadratic with a square in it

## Divide first

The picture with the square needs a plain $`x^2`$. In an equation, that's quickly done, because you may divide both sides:

```math
\begin{aligned}
2x^2 + 8x - 6 &= 0 && \text{divide by 2} \\
x^2 + 4x - 3 &= 0 && \text{add 3} \\
x^2 + 4x &= 3 && \text{add 4} \\
(x + 2)^2 &= 7 && \text{take the root} \\
x &= -2 \pm \sqrt{7}
\end{aligned}
```

With a minus sign in front, divide by the negative number: $`-x^2 + 6x - 2 = 0`$ becomes $`x^2 - 6x + 2 = 0`$.

## Fractions are only numbers

If the division doesn't come out even, nothing changes. For $`3x^2 + 5x - 1 = 0`$, half of $`\frac{5}{3}`$ is $`\frac{5}{6}`$, and its square is $`\frac{25}{36}`$:

```math
\begin{aligned}
3x^2 + 5x - 1 &= 0 && \text{divide by 3, move the number} \\
x^2 + \frac{5}{3} x &= \frac{1}{3} && \text{add } \tfrac{25}{36} \\
\left(x + \frac{5}{6}\right)^2 &= \frac{37}{36} && \text{take the root} \\
x &= -\frac{5}{6} \pm \frac{\sqrt{37}}{6}
\end{aligned}
```

On the right side it was $`\frac{12}{36} + \frac{25}{36} = \frac{37}{36}`$.

> [!TIP]
> Half of a fraction: double the denominator. Half of $`\frac{5}{3}`$ is $`\frac{5}{6}`$.

## Without an equation

Sometimes there's no other side, only an expression. Then you can't divide, and you can't add something on both sides. Instead:

- **Take the number out** of the terms with $`x`$.
- Add the missing number and **take it away again** at once. That's adding 0.

```math
\begin{aligned}
2x^2 - 12x + 7 &= 2(x^2 - 6x) + 7 \\
&= 2(x^2 - 6x + 9 - 9) + 7 \\
&= 2(x - 3)^2 - 18 + 7 \\
&= 2(x - 3)^2 - 11
\end{aligned}
```

> [!PITFALL]
> The -9 stands inside the parentheses, so it's multiplied by 2 on its way out. That makes -18, not -9.

Why would you want that? Because now you can see something new. A square is never less than 0, so $`2(x - 3)^2 - 11`$ is never less than -11, and it's exactly -11 when $`x = 3`$. You'll use that from [AL64](/tracks/algebra/al64-the-parabola) on.

## Practice

Solve.

1. $`2x^2 + 12x = 14`$
2. $`3x^2 - 6x - 9 = 0`$
3. $`-x^2 + 6x - 2 = 0`$
4. $`2x^2 - 4x - 1 = 0`$
5. $`4x^2 + 8x + 1 = 0`$
6. $`5x^2 + 10x + 10 = 0`$
7. $`2x^2 + 3x - 1 = 0`$
8. $`\frac{1}{2} x^2 - x = 4`$

Write it with a square, like the last example.

9. $`x^2 + 8x + 10`$
10. $`3x^2 - 6x + 5`$

:::solution Answers
1. $`x = 1 \text{ or } x = -7`$
2. $`x = 3 \text{ or } x = -1`$
3. $`x = 3 \pm \sqrt{7}`$
4. $`x = 1 \pm \frac{\sqrt{6}}{2}`$, from $`(x - 1)^2 = \frac{3}{2}`$.
5. $`x = -1 \pm \frac{\sqrt{3}}{2}`$
6. No solution, because $`(x + 1)^2`$ would have to be -1.
7. $`x = -\frac{3}{4} \pm \frac{\sqrt{17}}{4}`$
8. $`x = 4 \text{ or } x = -2`$. Multiply by 2 first.
9. $`(x + 4)^2 - 6`$
10. $`3(x - 1)^2 + 2`$
:::

## Self-check

> [!CHECK]
> - What's your first step with $`5x^2 - 20x = 15`$?
> - What's half of $`\frac{7}{2}`$?
> - Why does the -9 turn into -18 in the example?

## Checkpoint

You can now solve **every** quadratic equation. But the steps are always the same, so do them once with letters, and never again: [AL61](/tracks/algebra/al61-the-quadratic-formula).
