---
title: "AT46: Equations with logarithms"
group: "Unit 4: Exponentials and logarithms"
summary: Put the logarithms together, undo the last one, and test what you get. False solutions are common here.
---
## What you'll learn

- how to solve an equation with one logarithm
- what to do with two of them
- why you have to test every solution

## One logarithm: raise the base

To undo $`\log_2`$, make both sides an exponent of 2:

```math
\begin{aligned}
\log_2 (x - 1) &= 5 && \text{raise 2 to both sides} \\
x - 1 &= 2^5 && \text{add 1} \\
x &= 33
\end{aligned}
```

If there's something in front, remove it first:

```math
\begin{aligned}
3 \ln x + 1 &= 7 && \text{subtract 1} \\
3 \ln x &= 6 && \text{divide by 3} \\
\ln x &= 2 && \text{raise } e \text{ to both sides} \\
x &= e^2 \approx 7.389
\end{aligned}
```

## Two logarithms: put them together

```math
\begin{aligned}
\log x + \log (x - 3) &= 1 && \text{a sum becomes a product} \\
\log (x(x - 3)) &= 1 && \text{raise 10 to both sides} \\
x(x - 3) &= 10 && \text{bring everything to one side} \\
x^2 - 3x - 10 &= 0 && \text{factor} \\
(x - 5)(x + 2) &= 0
\end{aligned}
```

That gives $`x = 5`$ or $`x = -2`$. Now test both in the **first** line:

- $`x = 5`$: $`\log 5 + \log 2 = \log 10 = 1`$. Fine.
- $`x = -2`$: $`\log (-2)`$ has no value. A **false solution**.

So $`x = 5`$ is the only one.

> [!PITFALL]
> Where does the false one come from? $`(-2) \cdot (-5) = 10`$ is positive, so the **product** has a logarithm. The two factors don't. Putting logarithms together lets in numbers that weren't allowed before.

## A logarithm on each side

Different numbers have different logarithms. So if two logarithms with the same base are equal, what's inside is equal, too:

```math
\begin{aligned}
2 \ln x &= \ln (x + 6) && \text{the 2 goes into the exponent} \\
\ln x^2 &= \ln (x + 6) && \text{the insides are equal} \\
x^2 &= x + 6 && \text{bring everything to one side} \\
x^2 - x - 6 &= 0 && \text{factor} \\
(x - 3)(x + 2) &= 0
\end{aligned}
```

Test: 3 works, since $`2 \ln 3 = \ln 9`$. For $`-2`$, $`\ln x`$ has no value. The solution is $`x = 3`$.

> [!TIP]
> For the test you don't have to work anything out. It's enough that everything inside a logarithm is **above 0**.

## Practice

1. Solve $`\log_2 x = 7`$.
2. Solve $`\ln x = 3`$.
3. Solve $`\log (x - 2) = 2`$.
4. Solve $`2 \log_3 x = 4`$.
5. Solve $`\log x + \log (x + 3) = 1`$.
6. Solve $`\log_2 x + \log_2 (x - 2) = 3`$.
7. Solve $`2 \ln x = \ln (x + 12)`$.
8. Solve $`\log (x - 5) = \log (3 - x)`$.
9. Solve $`\ln (x + 1) - \ln x = 1`$.
10. Solve $`\log x^2 = 2`$.

:::solution Answers
1. $`x = 128`$
2. $`x = e^3`$
3. $`x = 102`$
4. $`x = 9`$
5. $`x = 2`$. The other one, -5, would need the logarithm of a negative number.
6. $`x = 4`$. The other one, -2, is a false solution.
7. $`x = 4`$. The other one, -3, is a false solution.
8. No solution. You get 4, and then there's -1 inside both logarithms.
9. $`x = \dfrac{1}{e - 1}`$
10. $`x = 10 \text{ or } x = -10`$. Here, both work, because $`x^2`$ is positive for both.
:::

## Self-check

> [!CHECK]
> - How do you undo $`\log_5`$?
> - Why can putting logarithms together create a false solution?
> - What's the quickest test for a solution?
