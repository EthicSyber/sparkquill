---
title: "AL36: Roots are exponents too"
group: "Unit 4: Powers and roots"
summary: The exponent one half is a square root. With that, all the rules you know work for roots, and you can undo any power.
---
## What you'll learn

- cube roots and further ones
- what an exponent like $`\frac{2}{3}`$ means
- how to solve equations with powers and roots

## Further roots

$`\sqrt[3]{8} = 2`$, because $`2^3 = 8`$. That's the **cube root**: the edge of a cube with the volume 8. In the same way $`\sqrt[4]{81} = 3`$, because $`3^4 = 81`$.

There's a difference between even and odd. $`(-2)^3 = -8`$, so $`\sqrt[3]{-8} = -2`$: an **odd** root of a negative number is fine. An **even** one, such as $`\sqrt{-4}`$, isn't a real number.

## What could one half mean?

Nobody can multiply half a factor. But as with the negative exponents, the rules decide. If exponents still multiply, then

```math
(x^{\frac{1}{2}})^2 = x^{\frac{1}{2} \cdot 2} = x
```

So $`x^{\frac{1}{2}}`$ is a number that gives $`x`$ when it's squared. That's the square root. For a cube root it's a third, and so on:

```math
x^{\frac{1}{n}} = \sqrt[n]{x}
```

- $`25^{\frac{1}{2}} = \sqrt{25} = 5`$
- $`64^{\frac{1}{3}} = \sqrt[3]{64} = 4`$

> [!PITFALL]
> $`16^{\frac{1}{2}}`$ isn't half of 16. It's 4, the square root.

## Above the line a power, below the line a root

$`\frac{2}{3}`$ is $`\frac{1}{3} \cdot 2`$, so $`8^{\frac{2}{3}}`$ is the cube root, squared:

```math
\begin{aligned}
8^{\frac{2}{3}} &= (\sqrt[3]{8})^2 \\
&= 2^2 \\
&= 4
\end{aligned}
```

You may also square first, $`\sqrt[3]{64} = 4`$. Taking the root first keeps the numbers small.

With a minus sign, everything you know comes together:

```math
\begin{aligned}
16^{-\frac{3}{4}} &= \frac{1}{16^{\frac{3}{4}}} \\
&= \frac{1}{2^3} \\
&= \frac{1}{8}
\end{aligned}
```

> [!TIP]
> Read such an exponent in three steps: minus means "below the line", the bottom number is the root, the top number is the power.

## Undo a power

To undo "to the third", take the cube root of both sides. For an odd exponent there's one solution:

```math
\begin{aligned}
2x^3 &= -54 && \text{divide both sides by 2} \\
x^3 &= -27 && \text{take the cube root} \\
x &= -3
\end{aligned}
```

For an even exponent there are two, as with squares: $`x^4 = 16`$ gives $`x = 2 \text{ or } x = -2`$.

## Undo a root

A square root is undone by squaring both sides. Get the root alone first:

```math
\begin{aligned}
\sqrt{x + 5} - 1 &= 2 && \text{add 1 to both sides} \\
\sqrt{x + 5} &= 3 && \text{square both sides} \\
x + 5 &= 9 && \text{subtract 5 from both sides} \\
x &= 4
\end{aligned}
```

Test it: $`\sqrt{4 + 5} - 1 = 2`$.

> [!PITFALL]
> **Always test after squaring.** $`\sqrt{x} = -3`$ has no solution, because a square root is never negative. But if you square both sides, you get $`x = 9`$, and that looks like an answer. Squaring makes $`-3`$ and 3 the same, so it can let in numbers that were never solutions.

## Practice

Work out or solve.

1. $`\sqrt[3]{125}`$
2. $`\sqrt[3]{-64}`$
3. $`49^{\frac{1}{2}}`$
4. $`27^{\frac{2}{3}}`$
5. $`9^{-\frac{1}{2}}`$
6. $`4^{\frac{5}{2}}`$
7. $`x^3 = 64`$
8. $`5x^3 = -40`$
9. $`x^4 = 81`$
10. $`\sqrt{2x - 1} = 5`$
11. $`\sqrt{x} + 6 = 2`$

:::solution Answers
1. $`5`$
2. $`-4`$, because $`(-4)^3 = -64`$.
3. $`7`$
4. $`9`$. The cube root is 3, and $`3^2 = 9`$.
5. $`\frac{1}{3}`$
6. $`32`$. The root is 2, and $`2^5 = 32`$.
7. $`x = 4`$, the only one.
8. $`x = -2`$, from $`x^3 = -8`$.
9. $`x = 3 \text{ or } x = -3`$
10. $`x = 13`$, from $`2x - 1 = 25`$.
11. No solution. $`\sqrt{x} = -4`$ is left, and a square root is never negative.
:::

## Self-check

> [!CHECK]
> - What does the 4 say in $`16^{\frac{3}{4}}`$? And the 3?
> - Why does $`x^3 = 8`$ have one solution and $`x^4 = 16`$ two?
> - After which step do you have to test your answer?

## Checkpoint

Powers and roots are one thing now, with one set of rules. Next: [AL37](/tracks/algebra/al37-growth-and-decay), where the unknown moves up into the exponent.
