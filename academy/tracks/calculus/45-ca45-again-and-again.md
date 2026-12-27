---
title: "CA45: Again and again"
group: "Unit 4: More ways to integrate"
summary: Trade twice, use a table, or run in a circle on purpose.
---
## What you'll learn

- how to repeat integration by parts without getting lost
- a table that does the work for you
- how to solve an integral that comes back to itself

## Twice

*What's $`\int x^2 e^x \, dx`$?* One trade turns the $`x^2`$ into $`2x`$. The second one turns the $`2x`$ into 2:

```math
\begin{aligned}
\int x^2 e^x \, dx &= x^2 e^x - \int 2x e^x \, dx \\
&= x^2 e^x - \left(2x e^x - 2e^x\right) + C \\
&= \left(x^2 - 2x + 2\right) e^x + C
\end{aligned}
```

Each trade lowers the exponent by 1. In general:

```math
\int x^n e^x \, dx = x^n e^x - n \int x^{n-1} e^x \, dx
```

A line like this is called a **reduction formula**. It doesn't give the answer, but it takes you one step down, and you can use it until nothing is left.

## A table for the lazy

Put derivatives on the left, down to 0, and antiderivatives on the right. Here's $`\int x^3 \sin x \, dx`$:

| Sign | Derivatives | Antiderivatives |
|---|---|---|
| $`+`$ | $`x^3`$ | $`\sin x`$ |
| $`-`$ | $`3x^2`$ | $`-\cos x`$ |
| $`+`$ | $`6x`$ | $`-\sin x`$ |
| $`-`$ | $`6`$ | $`\cos x`$ |
| | $`0`$ | $`\sin x`$ |

Multiply each entry on the left by the one on the right that's **one row lower**, with the sign of its own row:

```math
\int x^3 \sin x \, dx = -x^3 \cos x + 3x^2 \sin x + 6x \cos x - 6 \sin x + C
```

That's three trades in one line. It works whenever the left side goes down to 0, so for powers of $`x`$ times a wave or an exponential.

## Around in a circle

*What's $`\int e^x \cos x \, dx`$?* Neither factor ever gets simpler. Trade anyway, with $`f = \cos x`$ first and $`f = \sin x`$ after that:

```math
\begin{aligned}
\int e^x \cos x \, dx &= e^x \cos x + \int e^x \sin x \, dx \\
&= e^x \cos x + e^x \sin x - \int e^x \cos x \, dx
\end{aligned}
```

You're back at the start. That looks like a failure, but look at the sign: the same integral stands on the right with a **minus**. Call it $`I`$. Then $`I = e^x \cos x + e^x \sin x - I`$, and that's an equation you can solve:

```math
\int e^x \cos x \, dx = \frac{e^x (\cos x + \sin x)}{2} + C
```

Swings that slowly die out, such as a guitar string or a car on its springs, are products of an exponential and a wave. This integral belongs to them.

> [!PITFALL]
> In the second trade, keep the roles. If you took $`f = \cos x`$ first, the wave is $`f`$ again. Switch, and the second trade undoes the first one: you get $`I = I`$.

> [!TIP]
> [`integrate(x^3*sin(x))`](/math#integrate%28x%5E3%2Asin%28x%29%29) goes through every trade. Checking is quicker: take the derivative of your answer, and nearly everything cancels.

## Practice

1. $`\int x^2 \cos x \, dx`$
2. $`\int x^2 e^{2x} \, dx`$
3. $`\int x^3 e^x \, dx`$
4. $`\int e^x \sin x \, dx`$
5. $`\int (\ln x)^2 \, dx`$
6. $`\int_0^1 x^2 e^x \, dx`$
7. $`\int e^{2x} \cos x \, dx`$
8. $`\int_0^{\pi} x^2 \sin x \, dx`$
9. How many trades does $`\int x^5 e^x \, dx`$ take?

:::solution Answers
1. $`x^2 \sin x + 2x \cos x - 2 \sin x + C`$
2. $`\dfrac{(2x^2 - 2x + 1) e^{2x}}{4} + C`$
3. $`(x^3 - 3x^2 + 6x - 6) e^x + C`$
4. $`\dfrac{e^x (\sin x - \cos x)}{2} + C`$
5. $`x (\ln x)^2 - 2x \ln x + 2x + C`$
6. $`e - 2`$
7. $`\dfrac{e^{2x} (2\cos x + \sin x)}{5} + C`$
8. $`\pi^2 - 4`$
9. $`5`$
:::

## Self-check

> [!CHECK]
> - What does a reduction formula do?
> - When does the table work?
> - Why is it good news when an integral comes back with a minus sign?

## Checkpoint

Waves can also be multiplied by themselves: [CA46](/tracks/calculus/ca46-powers-of-waves).
