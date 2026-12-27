---
title: "AT44: Change the base"
group: "Unit 4: Exponentials and logarithms"
summary: Every logarithm can be written with any base you like. One division, and your calculator can do them all.
---
## What you'll learn

- how to work out $`\log_2 10`$ with the keys $`\log`$ or $`\ln`$
- how to compare logarithms with different bases
- why all logarithms have the same shape

## One division

Your calculator has $`\log`$ and $`\ln`$, but what's $`\log_2 10`$? Call it $`x`$. Then $`2^x = 10`$. Now take $`\ln`$ on **both sides**, and the exponent comes to the front:

```math
\begin{aligned}
2^x &= 10 && \text{take the logarithm} \\
x \cdot \ln 2 &= \ln 10 && \text{divide by } \ln 2 \\
x &= \frac{\ln 10}{\ln 2} \approx 3.322
\end{aligned}
```

Check: $`2^{3.322} \approx 10.0`$. The same works for every base and every number:

> **$`\log_b y = \dfrac{\ln y}{\ln b} = \dfrac{\log y}{\log b}`$**

The base goes **below**. You may use any base for the division, as long as it's the same above and below.

> [!TIP]
> Mix-ups are easy to notice. $`\log_2 10`$ has to be between 3 and 4. If you get 0.301, you've divided the wrong way round.

## Exact with a common base

*What is $`\log_8 32`$?* 32 isn't a power of 8 with a whole exponent, but both are powers of 2. Change to the base 2:

```math
\log_8 32 = \frac{\log_2 32}{\log_2 8} = \frac{5}{3}
```

And really, $`8^{5/3} = 2^5 = 32`$.

## They all have the same shape

Dividing by $`\ln b`$ means dividing by a fixed number. So every logarithm is $`\ln x`$ times a number, and all their graphs are the same curve, only stretched or squeezed in height ([AT6](/tracks/algebra-2/at06-flip-and-stretch)). The point that moves with the slider is the one where the height is 1. It's always at $`b`$.

```graph
alt: The curve of the logarithm with a base b that a slider sets, next to the natural logarithm. For larger b the curve is flatter. All of them go through the point (1, 0).
x: -1..10
y: -3..5
xstep: 1
ystep: 1
slider b = 2 (1.5..10 step 0.5)
y = ln(x)/ln(b)
y = ln(x)
point (1, 0)
point (b, 1)
show "Factor 1/ln(b)" = 1/ln(b)
```

> [!NOTE]
> In computer science you'll read that something takes "$`\log n`$ steps", with no base at all. Now you know why nobody cares: another base only changes the number in front.

## Practice

1. What is $`\log_2 20`$, with three decimals?
2. What is $`\log_3 20`$, with three decimals?
3. What is $`\log_7 100`$, with three decimals?
4. What is $`\log_4 32`$?
5. What is $`\log_9 27`$?
6. What is $`\log_4 \frac{1}{8}`$?
7. Write $`\log_5 x`$ with the natural logarithm.
8. What is $`\dfrac{\ln 100}{\ln 10}`$?
9. What is $`\log_2 3 \cdot \log_3 8`$?
10. Which one is larger, $`\log_2 5`$ or $`\log_3 10`$?

:::solution Answers
1. 4.322, because $`\frac{\ln 20}{\ln 2} \approx 4.322`$.
2. 2.727, because $`\frac{\ln 20}{\ln 3} \approx 2.727`$.
3. 2.367, because $`\frac{\ln 100}{\ln 7} \approx 2.367`$.
4. $`\dfrac{5}{2}`$
5. $`\dfrac{3}{2}`$
6. $`-\dfrac{3}{2}`$
7. $`\dfrac{\ln x}{\ln 5}`$
8. $`2`$
9. $`3`$
10. $`\log_2 5`$ is larger. $`2^{2.3} \approx 4.92`$, so $`\log_2 5`$ is a bit above 2.3. And $`3^{2.1} \approx 10.05`$, so $`\log_3 10`$ is a bit below 2.1.
:::

## Self-check

> [!CHECK]
> - Where does the base go, above or below?
> - How do you get $`\log_8 32`$ without a calculator?
> - Why do the graphs of all logarithms have the same shape?
