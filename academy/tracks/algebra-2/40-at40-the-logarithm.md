---
title: "AT40: The logarithm"
group: "Unit 4: Exponentials and logarithms"
summary: A logarithm is an exponent. It answers the question: to which power?
---
## What you'll learn

- what $`\log_2 32`$ means
- how to go from a power to a logarithm and back
- what $`\log`$ and $`\ln`$ are

## To which power?

$`2^x = 32`$ is easy, because $`2^5 = 32`$. But what's $`x`$ in $`2^x = 10`$? There's an answer: the curve from [AT37](/tracks/algebra-2/at37-x-in-the-exponent) passes the height 10 at exactly one place, a bit after 3. The number just has no name yet.

So give it one. The **logarithm** of 10 with the base 2 is the exponent that makes 10 out of 2:

> **$`\log_b y`$ is the exponent for which $`b`$ to that power is $`y`$.**

Say "log base 2 of 32". Read it as a question: *2 to which power is 32?*

```math
\begin{aligned}
\log_2 32 &= 5 && \text{because } 2^5 = 32 \\
\log_3 9 &= 2 && \text{because } 3^2 = 9 \\
\log_{10} 1000 &= 3 && \text{because } 10^3 = 1000 \\
\log_2 \frac{1}{8} &= -3 && \text{because } 2^{-3} = \frac{1}{8} \\
\log_9 3 &= \frac{1}{2} && \text{because } 9^{1/2} = 3
\end{aligned}
```

## The same fact, written two ways

| Power | Logarithm |
|---|---|
| $`2^5 = 32`$ | $`\log_2 32 = 5`$ |
| $`10^{-2} = 0.01`$ | $`\log_{10} 0.01 = -2`$ |
| $`7^0 = 1`$ | $`\log_7 1 = 0`$ |
| $`7^1 = 7`$ | $`\log_7 7 = 1`$ |

The base stays the base. The other two change sides: what was the result goes in, and what was the exponent comes out.

The last two rows are true for every base: **the logarithm of 1 is 0**, and the logarithm of the base is 1.

## It undoes the power

Taking the logarithm is the inverse function of raising to a power ([AT10](/tracks/algebra-2/at10-the-way-back)). One after the other, nothing is left:

```math
\begin{aligned}
\log_2 2^x &= x \\
2^{\log_2 x} &= x && \text{for } x > 0
\end{aligned}
```

## Two bases with their own names

- $`\log`$ without a base means base **10**: $`\log 1000 = 3`$.
- $`\ln`$ means base $`e`$, the **natural logarithm**: $`\ln e^2 = 2`$.

Your calculator has a key for each of them. $`\log 500 \approx 2.699`$ fits, because 500 is between $`10^2`$ and $`10^3`$.

> [!PITFALL]
> There's no logarithm of 0 or of a negative number. A positive base to any power is positive, so the question "2 to which power is -4?" has no real answer.

> [!NOTE]
> Without a base, $`\log`$ isn't the same everywhere. In many programming languages, `log(x)` is the natural logarithm, and base 10 is `log10(x)`. In SparkQuill, `log(8, 2)` and `log_2(8)` are the same, and `log(8)` has base 10.

## Between which numbers?

*What's $`\log_2 50`$, roughly?* $`2^5 = 32`$ and $`2^6 = 64`$. So it's between 5 and 6. How to get more decimals comes in [AT44](/tracks/algebra-2/at44-change-the-base).

## Practice

1. What is $`\log_2 64`$?
2. What is $`\log 100000`$?
3. What is $`\log_3 \frac{1}{9}`$?
4. What is $`\log_5 1`$?
5. What is $`\log_4 2`$?
6. What is $`\ln e^7`$?
7. What is $`2^{\log_2 13}`$?
8. Write $`3^4 = 81`$ with a logarithm.
9. Solve $`\log_2 x = 6`$.
10. What is $`\log_2 (-4)`$?
11. Between which two whole numbers is $`\log_3 50`$?

:::solution Answers
1. $`6`$
2. $`5`$
3. $`-2`$
4. $`0`$
5. $`\dfrac{1}{2}`$
6. $`7`$
7. $`13`$
8. $`\log_3 81 = 4`$
9. $`x = 64`$
10. It isn't defined. No power of 2 is negative.
11. 3 and 4, because $`3^3 = 27`$ and $`3^4 = 81`$.
:::

## Self-check

> [!CHECK]
> - What question does $`\log_5 125`$ ask?
> - Why is $`\log_b 1`$ always 0?
> - Why is there no $`\log 0`$?
