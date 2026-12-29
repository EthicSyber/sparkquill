---
title: "NM67: How far off is it?"
group: "Unit 5: Simulating motion"
summary: Run it twice, with a different step, and the two results tell you the error.
---
## What you'll learn

- how to estimate the error without knowing the truth
- how to turn two results into a better one
- how the error of one step and the error at the end are related

## Nobody knows the truth

For the coffee, there's a formula to compare with. For a real problem, there isn't. If you knew the answer, you wouldn't need a simulation. So how do you know how good your result is?

The answer is the same as for areas in [NM53](/tracks/numerical-methods/nm53-two-poor-guesses): **do it twice**, the second time with half the step. The difference tells you a lot.

## Two runs with Euler

Here's the coffee from [NM64](/tracks/numerical-methods/nm64-state-rule-step) after ten minutes:

- with 10 steps: 40.92
- with 20 steps: 41.51

Halving the step cut the error in half. So the way from 40.92 to 41.51 was the first half of the error, and the second half is still missing. That's another 0.59. So:

- The second result is off by about $`41.51 - 40.92 = 0.59`$. The real error is 0.56.
- A better guess is $`41.51 + 0.59 = 42.10`$. The real value is 42.07.

## For every order

A method with the order $`p`$ makes the error $`2^p`$ times smaller when you halve the step. So divide the difference of the two results by $`2^p - 1`$:

| Method | Order | Error of the finer run |
|---|---|---|
| Euler | 1 | the difference |
| Heun, midpoint | 2 | the difference divided by 3 |
| RK4 | 4 | the difference divided by 15 |

Again the coffee, now with RK4. Five steps give 42.073114, and ten steps give 42.072786. The difference is 0.000328. Divided by 15, that's about 0.00002. And the ten steps really are off by 0.00002.

## Is the order what you think?

Three runs show you the order itself. Take the steps $`h`$, $`\frac{h}{2}`$ and $`\frac{h}{4}`$, and compare the two differences:

- The results are 1.00, 1.16 and 1.20.
- The differences are 0.16 and 0.04. The second one is 4 times smaller.
- $`4 = 2^2`$, so the order is 2.

If the order isn't what it should be, there's a mistake in your program, the step is still too large, or the rule has a corner. This is the best test for a simulation there is.

## One step and all steps

In one step, Euler's error is like $`h^2`$. But for the whole way, you need $`\frac{1}{h}`$ times as many steps, and each one adds its error. So what's left is $`h`$:

> **A method whose steps are off by $`h^{p + 1}`$ has the order $`p`$.**

> [!PITFALL]
> Two results that agree in four digits don't have to be right in four digits. It only works if the step is already small enough. If you aren't sure, do a third run.

> [!TIP]
> `richardson([40.920706, 41.509155], 1)` ([try it](/math#richardson%28%5B40.920706%2C%2041.509155%5D%2C%201%29)) does the math for the coffee, and `steprace(y' = -0.1(y - 20), y(0) = 80, 10, 20)` ([try it](/math#steprace%28y%27%20%3D%20-0.1%28y%20-%2020%29%2C%20y%280%29%20%3D%2080%2C%2010%2C%2020%29)) knows the real errors.

## Practice

1. Euler's method says 5.2 with 10 steps and 5.6 with 20 steps. About how far off is the second result?
2. What's a better guess?
3. Heun's method says 3.10 with one step size and 3.13 with half of it. About how far off is the second result?
4. What's a better guess?
5. RK4 says 2.0300 and then, with half the step, 2.0015. About how far off is the second result?
6. In one step, a method's error is like $`h^3`$. What's its order?
7. Three runs, each with half the step of the one before, give 8, 6 and 5. What's the order?
8. Three runs like that give 3.4, 1.8 and 1.7. What's the order?
9. You want an error that's 10,000 times smaller, with a method of the order 4. How many times as many steps do you need?

:::solution Answers
1. $`0.4`$. For the order 1, it's just the difference.
2. $`6`$. $`5.6 + 0.4 = 6`$
3. $`0.01`$. $`\frac{3.13 - 3.10}{3} = 0.01`$
4. $`3.14`$. $`3.13 + 0.01 = 3.14`$
5. $`0.0019`$. $`\frac{2.03 - 2.0015}{15} = 0.0019`$
6. $`2`$. All steps together lose one power of $`h`$.
7. $`1`$. The differences are 2 and 1, so the factor is 2.
8. $`4`$. The differences are 1.6 and 0.1, so the factor is $`16 = 2^4`$.
9. $`10`$. $`10^4 = 10000`$
:::

## Self-check

> [!CHECK]
> - How do you estimate an error without knowing the truth?
> - By what do you divide the difference for the order 2?
> - What can be wrong if the order isn't what you expect?
