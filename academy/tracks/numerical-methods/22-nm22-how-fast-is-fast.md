---
title: "NM22: How fast is fast?"
group: "Unit 2: Solving equations step by step"
summary: The order says whether a method crawls, walks or flies.
---
## What you'll learn

- the difference between linear and quadratic
- how to measure the order from three errors
- what a higher order is worth

## Three runners

Here are the errors of three methods. All of them get to 0 in the end.

| Step | Bisection | Secant | Newton |
|---|---|---|---|
| 1 | $`0.5`$ | $`0.081`$ | $`0.086`$ |
| 2 | $`0.25`$ | $`0.014`$ | $`0.0025`$ |
| 3 | $`0.125`$ | $`0.00042`$ | $`0.0000021`$ |
| 4 | $`0.0625`$ | $`0.0000021`$ | $`0.0000000000016`$ |

Bisection leaves **half** of the error, each time. That's called **linear**: every step brings the same number of new digits. Newton's method **squares** the error. That's called **quadratic**: every step brings as many new digits as you've already got.

> **If the next error is about $`C \cdot e^p`$, then $`p`$ is the order. Order 1 is linear, and order 2 is quadratic.**

The secant method is in between, with an order of about 1.6.

> [!NOTE]
> In [NM14](/tracks/numerical-methods/nm14-fewer-steps), the order said what happens if you make the **step size** smaller. Here, it says what one more **step** does. Both ask the same: how quickly does the error melt away?

## Measure it

You need three errors in a row, $`e_1`$, $`e_2`$ and $`e_3`$. Then

```math
p \approx \frac{\ln(e_3 / e_2)}{\ln(e_2 / e_1)}
```

Try it with 0.1, 0.01 and 0.0001. The quotients are 0.1 and 0.01, and

```math
\frac{\ln 0.01}{\ln 0.1} = 2
```

You can also see it from the exponents. If the errors are $`10^{-1}`$, $`10^{-2}`$ and $`10^{-4}`$, the exponents double. For $`10^{-1}`$, $`10^{-2}`$, $`10^{-3}`$, they grow by the same step each time: that's order 1.

## What's a good linear method?

Two linear methods can still be very different. What counts is the part of the error that's left:

| What's left | Steps for one more digit |
|---|---|
| $`0.9`$ | $`22`$ |
| $`0.5`$ | $`4`$ |
| $`0.1`$ | $`1`$ |
| $`0.01`$ | half a step |

For half, that's $`0.5^4 = 0.0625`$, and that's less than a tenth. With 0.9, you need 22 steps: $`0.9^{22} \approx 0.098`$.

> [!PITFALL]
> The order tells you what happens **close** to the goal. From far away, a method of order 2 can wander around for a hundred steps, and bisection would be there long before.

> [!TIP]
> `pace([1.5, 1.4166667, 1.4142157], sqrt(2))` ([try it](/math#pace%28%5B1.5%2C%201.4166667%2C%201.4142157%5D%2C%20sqrt%282%29%29)) works out the errors, their quotients and the order.

## Practice

What's the order?

1. The errors are 0.1, 0.05, 0.025.
2. The errors are $`10^{-1}`$, $`10^{-3}`$, $`10^{-9}`$.
3. The errors are 0.2, 0.04, 0.0016.

And now:

4. A linear method leaves $`\frac{1}{10}`$ of the error. How many steps make 6 more digits?
5. A method of order 2 is off by $`10^{-3}`$, and $`C = 1`$. How large is the error after one step? Give the exponent.
6. And after three steps? Give the exponent.
7. A linear method leaves $`0.5`$ of the error. How many steps make it at least 100 times smaller?
8. A linear method leaves 0.2 of the error. The error is 0.05. What's the next one?
9. Which is faster in the end: order 1 with $`C = 0.001`$, or order 2?

:::solution Answers
1. $`1`$. Half of the error is left each time.
2. $`3`$. The exponents get three times as large.
3. $`2`$. $`0.2^2 = 0.04`$ and $`0.04^2 = 0.0016`$
4. $`6`$. One digit for each step
5. $`-6`$. $`(10^{-3})^2 = 10^{-6}`$
6. $`-24`$. The exponents are $`-6`$, $`-12`$ and $`-24`$.
7. $`7`$. $`2^6 = 64`$ is too small, and $`2^7 = 128`$ is enough.
8. $`0.01`$. $`0.2 \cdot 0.05`$
9. Order 2. As soon as the error is small enough, squaring beats any fixed part.
:::

## Self-check

> [!CHECK]
> - What does a linear method do to the error, and what does a quadratic one do?
> - How do you find the order from three errors?
> - Why isn't the order everything?

## Checkpoint

You can now judge a method by its speed. Next comes the simplest one of all: press the same key of your calculator again and again. [NM23](/tracks/numerical-methods/nm23-what-goes-in-comes-out).
