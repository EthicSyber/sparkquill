---
title: "AT48: How long does it take?"
group: "Unit 4: Exponentials and logarithms"
summary: Two measurements give you the model, and a logarithm tells you when it gets there.
---
## What you'll learn

- how to find an exponential model from two points
- how to work out when something is reached
- how old things are dated, and how coffee gets cold

## A model from two points

A curve $`y = a \cdot b^x`$ goes through $`(2, 12)`$ and $`(5, 96)`$. Divide the two equations, and $`a`$ cancels out:

```math
\begin{aligned}
\frac{a \cdot b^5}{a \cdot b^2} &= \frac{96}{12} \\
b^3 &= 8 \\
b &= 2
\end{aligned}
```

Then put one point in: $`a \cdot 2^2 = 12`$, so $`a = 3`$. The model is $`y = 3 \cdot 2^x`$.

> **From two points: the quotient of the heights is $`b`$ to the power of the distance.**

## When is it reached?

*An account holds 500 and pays 3% a year. When does it hold 800?*

```math
\begin{aligned}
500 \cdot 1.03^t &= 800 && \text{divide by 500} \\
1.03^t &= 1.6 && \text{take the logarithm} \\
t &= \frac{\ln 1.6}{\ln 1.03} \approx 15.9
\end{aligned}
```

If the interest comes once a year, you have to wait for the end of year 16. The model gives a number, and you decide what it means.

**How long until it doubles?** The start doesn't matter, only the factor: $`b^t = 2`$, so

```math
t = \frac{\ln 2}{\ln b}
```

At 3% that's $`\frac{\ln 2}{\ln 1.03} \approx 23.4`$ years.

> [!TIP]
> To estimate it in your head, divide 70 by the percentage. For 3% that's about 23 years, for 7% about 10. It works because $`\ln 2 \approx 0.693`$, and it's good for small percentages.

## How old is it?

Living things take in carbon-14. When they die, it decays, with a half-life of 5,730 years. *A piece of wood has 60% of its carbon-14 left. How old is it?*

```math
\begin{aligned}
0.5^{t/5730} &= 0.6 && \text{take the logarithm} \\
\frac{t}{5730} \cdot \ln 0.5 &= \ln 0.6 && \text{multiply by 5730, divide by } \ln 0.5 \\
t &= 5730 \cdot \frac{\ln 0.6}{\ln 0.5} \approx 4223
\end{aligned}
```

About 4,200 years.

## Coffee

Coffee of 90 °C stands in a room of 20 °C. It isn't the temperature that shrinks by the same factor. It's the **difference** to the room:

```math
T = 20 + 70 \cdot e^{-0.1 t}
```

Here $`t`$ is in minutes. The 70 is the difference at the start, and 20 is the asymptote: colder than the room it won't get.

```graph
alt: A falling curve that starts at 90 and gets close to the dashed line at height 20. A slider sets the number of minutes, and a point shows the temperature at that time.
title: Coffee in a room of 20 °C
x: 0..60
y: 0..100
xstep: 10
ystep: 20
slider m = 10 (0..60 step 1)
y = 20 + 70*e^(-0.1x)
dashed line (0, 20) (1, 20)
point (m, 20 + 70*e^(-0.1m))
show "Temperature" = 20 + 70*e^(-0.1m)
```

*When is it down to 50 °C?* First get the power alone:

```math
\begin{aligned}
20 + 70e^{-0.1t} &= 50 && \text{subtract 20, divide by 70} \\
e^{-0.1t} &= \frac{3}{7} && \text{take the natural logarithm} \\
-0.1t &= \ln \frac{3}{7} && \text{divide by } -0.1 \\
t &= -10 \ln \frac{3}{7} \approx 8.5
\end{aligned}
```

> [!NOTE]
> $`b^t`$ and $`e^{k t}`$ are the same thing in two notations, because $`b = e^{\ln b}`$. So $`k = \ln b`$. A growth of 5% per step is $`1.05^t = e^{t \cdot \ln 1.05}`$, and $`\ln 1.05 \approx 0.0488`$.

> [!PITFALL]
> No model holds forever. Bacteria run out of food, and a market runs out of buyers. An exponential curve is right for a while, and then it's very wrong.

## Practice

1. How many years does it take to double at 7% a year? Round to one decimal.
2. A curve $`y = a \cdot b^x`$ goes through $`(0, 3)`$ and $`(4, 48)`$, and $`b`$ is positive. Find its rule.
3. A curve $`y = a \cdot b^x`$ goes through $`(1, 6)`$ and $`(3, 54)`$, and $`b`$ is positive. Find its rule.
4. A bone has 25% of its carbon-14 left. The half-life is 5,730 years. How old is it?
5. A cloth has 80% of its carbon-14 left. How old is it? Round to a whole number of years.
6. Write $`1.2^t`$ as $`e^{k t}`$. What's $`k`$, with four decimals?
7. Coffee follows $`T = 20 + 70 \cdot e^{-0.1 t}`$. After how many minutes is it at 40 °C? Round to one decimal.
8. 200 GB of data grow by 8% a month. The disk holds 1,000 GB. After how many months is it full? Round to one decimal.
9. A medicine loses 12% every hour. What's its half-life in hours? Round to one decimal.
10. 1,000 users become 5,000 in 6 months, with the same factor each month. How many months does it take from 1,000 to 20,000? Round to one decimal.

:::solution Answers
1. 10.2, because $`\frac{\ln 2}{\ln 1.07} \approx 10.2`$.
2. $`y = 3 \cdot 2^x`$
3. $`y = 2 \cdot 3^x`$
4. 11460 years. A quarter is left after two half-lives, and $`2 \cdot 5730 = 11460`$.
5. 1845, because $`5730 \cdot \frac{\ln 0.8}{\ln 0.5} \approx 1845`$.
6. 0.1823, because $`\ln 1.2 \approx 0.1823`$.
7. 12.5, because $`-10 \ln \frac{2}{7} \approx 12.5`$.
8. 20.9, because $`\frac{\ln 5}{\ln 1.08} \approx 20.9`$.
9. 5.4, because $`\frac{\ln 0.5}{\ln 0.88} \approx 5.4`$.
10. 11.2, because $`6 \cdot \frac{\ln 20}{\ln 5} \approx 11.2`$.
:::

## The whole unit on one page

| You want | Do this | Lesson |
|---|---|---|
| to read $`y = a \cdot b^x`$ | $`a`$ is the height at 0, $`b`$ the factor per step | AT37 |
| a formula for "doubles every $`T`$" | $`a \cdot 2^{t/T}`$ | AT38 |
| interest $`n`$ times a year, or always | $`K \left(1 + \frac{r}{n}\right)^{n t}`$, or $`K e^{r t}`$ | AT39 |
| to know what $`\log_b y`$ is | ask: $`b`$ to which power is $`y`$? | AT40 |
| the domain of a logarithm | what's inside has to be above 0 | AT41 |
| to split $`\log (u v)`$ and $`\log \frac{u}{v}`$ | $`\log u + \log v`$, and $`\log u - \log v`$ | AT42 |
| to split $`\log u^n`$ | $`n \log u`$ | AT43 |
| another base | $`\log_b y = \frac{\ln y}{\ln b}`$ | AT44 |
| $`x`$ in an exponent | power alone, logarithm on both sides | AT45 |
| $`x`$ in a logarithm | put together, raise the base, **test** | AT46 |
| to compare on a log scale | subtract, then turn it back into a factor | AT47 |
| a model from two points | the quotient of the heights gives $`b`$ | AT48 |

## Self-check

> [!CHECK]
> - Why does $`a`$ cancel out when you divide the two equations?
> - Why doesn't the doubling time depend on the start?
> - What shrinks by the same factor when coffee cools?

## Checkpoint

That's unit 4. Play the [Exponentials and logarithms](/decks/exponentials-and-logarithms) deck, where you type the answers, and [Endless logarithms](/decks/generate:logarithms), which has new numbers on every run.

You've seen the same step again and again: plus the same number, or times the same number. The last unit puts such numbers in a row, and adds them up.
