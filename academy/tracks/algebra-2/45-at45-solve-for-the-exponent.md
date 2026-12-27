---
title: "AT45: Solve for the exponent"
group: "Unit 4: Exponentials and logarithms"
summary: Get the power alone, take the logarithm of both sides, and x comes down.
---
## What you'll learn

- how to solve any equation like $`5 \cdot 3^x = 60`$
- what to do when both sides have a power
- what changes in an inequality

## Three steps

In [AL37](/tracks/algebra/al37-growth-and-decay), you needed the same base on both sides. Now you don't:

1. Get the power **alone**.
2. Take the logarithm of both sides.
3. Bring the exponent to the front, and solve.

```math
\begin{aligned}
5 \cdot 3^x &= 60 && \text{divide by 5} \\
3^x &= 12 && \text{take the logarithm} \\
x \cdot \ln 3 &= \ln 12 && \text{divide by } \ln 3 \\
x &= \frac{\ln 12}{\ln 3} \approx 2.262
\end{aligned}
```

Any logarithm works. If there's an $`e`$ or a 10 in the equation, take the one that fits, because then it simply vanishes:

```math
\begin{aligned}
4 e^{2x} &= 20 && \text{divide by 4} \\
e^{2x} &= 5 && \text{take the natural logarithm} \\
2x &= \ln 5 && \text{divide by 2} \\
x &= \frac{\ln 5}{2} \approx 0.805
\end{aligned}
```

> [!PITFALL]
> Divide **before** you take the logarithm. $`\ln (5 \cdot 3^x)`$ isn't $`x \cdot \ln (5 \cdot 3)`$, because only the 3 has the exponent.

An equation can also have no solution. $`2^x = -8`$ has none, because a power of 2 is never negative.

## A power on both sides

The bases are different, and $`x`$ is in both exponents. Take the logarithm anyway. It turns into a linear equation, only with odd-looking numbers:

```math
\begin{aligned}
3^x &= 2^{x + 1} && \text{take the logarithm} \\
x \cdot \ln 3 &= (x + 1) \cdot \ln 2 && \text{multiply out} \\
x \cdot \ln 3 &= x \cdot \ln 2 + \ln 2 && \text{subtract } x \cdot \ln 2 \\
x \cdot (\ln 3 - \ln 2) &= \ln 2 && \text{divide} \\
x &= \frac{\ln 2}{\ln 3 - \ln 2} \approx 1.710
\end{aligned}
```

$`\ln 2`$ and $`\ln 3`$ are just numbers. Treat them like the 5 in $`5x`$.

## A hidden quadratic

You saw this trick in [AT36](/tracks/algebra-2/at36-two-roots). Here, $`e^{2x}`$ is the square of $`e^x`$. Write $`u`$ for $`e^x`$:

```math
\begin{aligned}
e^{2x} - 5e^x + 6 &= 0 \\
u^2 - 5u + 6 &= 0 \\
u &= 2 \text{ or } u = 3
\end{aligned}
```

Then go back: $`e^x = 2`$ gives $`x = \ln 2`$, and $`e^x = 3`$ gives $`x = \ln 3`$. If a $`u`$ is 0 or negative, it gives no solution.

## Inequalities

*When does $`0.9^x`$ fall below 0.5?* Take the logarithm, and then look at what you divide by:

```math
\begin{aligned}
0.9^x &< 0.5 && \text{take the logarithm} \\
x \cdot \ln 0.9 &< \ln 0.5 && \text{divide by } \ln 0.9 \text{, which is negative} \\
x &> \frac{\ln 0.5}{\ln 0.9} \approx 6.58
\end{aligned}
```

The logarithm of a number below 1 is **negative**, so the sign turns around. It makes sense: 0.9 to a power gets small when $`x`$ gets **large**.

## Practice

1. Solve $`2^x = 10`$, with three decimals.
2. Solve $`5 \cdot 3^x = 40`$, with three decimals.
3. Solve $`e^{2x} = 9`$, exactly.
4. Solve $`10^{x + 1} = 500`$, with three decimals.
5. Solve $`4 \cdot 1.05^x = 8`$, with three decimals.
6. Solve $`7^x + 2 = 0`$.
7. Solve $`5^x = 2^{x + 3}`$, with three decimals.
8. Solve $`e^{2x} - 4e^x + 3 = 0`$, exactly.
9. Solve $`4^x - 2^x - 12 = 0`$, exactly.
10. Solve $`0.5^x < 0.01`$, with three decimals.

:::solution Answers
1. $`x \approx 3.322`$
2. $`x \approx 1.893`$
3. $`x = \ln 3`$
4. $`x \approx 1.699`$
5. $`x \approx 14.207`$
6. No solution. $`7^x`$ would have to be -2.
7. $`x \approx 2.269`$
8. $`x = 0 \text{ or } x = \ln 3`$
9. $`x = 2`$. With $`u = 2^x`$, you get $`u = 4`$ or $`u = -3`$, and the second one gives nothing.
10. $`x > 6.644`$
:::

## Self-check

> [!CHECK]
> - What has to happen before you take the logarithm?
> - How do you bring $`x`$ down when it's in two exponents?
> - When does the sign of an inequality turn around?
