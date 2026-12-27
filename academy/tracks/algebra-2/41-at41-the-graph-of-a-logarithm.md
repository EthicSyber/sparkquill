---
title: "AT41: The graph of a logarithm"
group: "Unit 4: Exponentials and logarithms"
summary: It's the exponential curve in the mirror. It rises forever, and slower than almost anything else.
---
## What you'll learn

- what the graph of a logarithm looks like
- how to find its domain
- how slowly it grows

## In the mirror

The logarithm is the inverse of the power, and the graph of an inverse is the mirror image in the line $`y = x`$ ([AT10](/tracks/algebra-2/at10-the-way-back)). You know one curve, so you know the other:

```graph
alt: The curve y = 2 to the power of x, and its mirror image y = log base 2 of x, with the dashed line y = x between them. A slider moves a point on the first curve, and its mirror image moves on the second one.
size: equal
x: -4..8
y: -4..8
xstep: 1
ystep: 1
slider a = 2 (-2..3 step 0.5)
y = 2^x
y = log(x, 2)
dashed line (0, 0) (1, 1)
point (a, 2^a)
point (2^a, a)
dashed segment (a, 2^a) (2^a, a)
```

Everything changes places with it:

| | $`y = 2^x`$ | $`y = \log_2 x`$ |
|---|---|---|
| goes through | $`(0, 1)`$ and $`(1, 2)`$ | $`(1, 0)`$ and $`(2, 1)`$ |
| domain | all real numbers | $`x > 0`$ |
| range | $`y > 0`$ | all real numbers |
| asymptote | $`y = 0`$ | $`x = 0`$ |

Every logarithm with a base above 1 looks like that, and every one goes through $`(1, 0)`$.

## What may go in

What's inside a logarithm has to be **above 0**. Not 0 either. So the domain comes from an inequality:

*Where does $`\log (2x - 6)`$ have a value?*

```math
\begin{aligned}
2x - 6 &> 0 && \text{add 6} \\
2x &> 6 && \text{divide by 2} \\
x &> 3
\end{aligned}
```

At $`x = 3`$, where the inside is 0, there's a vertical asymptote. The curve of $`\log (2x - 6)`$ is the usual one, moved and squeezed.

> [!PITFALL]
> A root allows 0, because $`\sqrt{0} = 0`$. A logarithm doesn't. For $`\sqrt{x - 3}`$ it's $`x \ge 3`$, for $`\log (x - 3)`$ it's $`x > 3`$.

## Slow, but without a limit

How far right do you have to go until $`y = \log x`$ reaches the height 6? Until $`10^6`$, a million. And for one more unit of height, ten times as far again.

Does it stop anywhere? No. For the height 100, go to $`10^{100}`$. There's no horizontal asymptote, it only looks like one.

> [!NOTE]
> That's why logarithms are good news in programming. A binary search halves what's left in every step, so for $`n`$ sorted items it needs about $`\log_2 n`$ steps. For a million, that's 20. For a billion, 30.

## Find the inverse

*What's the inverse of $`f(x) = \ln (x - 1)`$?* Write $`y = f(x)`$ and solve for $`x`$, as always. To undo $`\ln`$, make both sides an exponent of $`e`$:

```math
\begin{aligned}
y &= \ln (x - 1) && \text{raise } e \text{ to both sides} \\
e^y &= x - 1 && \text{add 1} \\
x &= e^y + 1
\end{aligned}
```

So $`f^{-1}(x) = e^x + 1`$.

## Practice

1. What's the domain of $`\log (x - 4)`$?
2. Which vertical asymptote does $`y = \ln (x + 2)`$ have?
3. Where does $`y = \log_2 x`$ cut the x-axis?
4. Let $`f(x) = \log_2 x`$. What is $`f(8)`$?
5. What's the inverse of $`f(x) = 5^x`$?
6. What's the inverse of $`f(x) = \ln (x - 3)`$?
7. What's the domain of $`\log (6 - 2x)`$?
8. At which $`x`$ does $`y = \log x`$ reach the height 4?
9. Is $`\log_2 x`$ ever larger than 100?
10. What's the domain of $`\ln (x^2 - 9)`$?

:::solution Answers
1. $`x > 4`$
2. $`x = -2`$
3. $`x = 1`$
4. $`3`$
5. $`\log_5 x`$
6. $`e^x + 3`$
7. $`x < 3`$
8. $`x = 10000`$
9. Yes, for every $`x > 2^{100}`$. The curve has no upper limit.
10. $`x < -3 \text{ or } x > 3`$
:::

## Self-check

> [!CHECK]
> - Which point is on the graph of every logarithm?
> - Why does the graph have a vertical asymptote, and no horizontal one?
> - What's the difference between the domains of $`\sqrt{x}`$ and $`\ln x`$?
