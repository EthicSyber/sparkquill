---
title: "RA75: Flat but not zero"
group: "Unit 5: Sequences of functions"
summary: A function with a Taylor series that converges everywhere, to the wrong function. And why that's useful.
---
## What you'll learn

- a function whose derivatives at 0 are all 0, though it isn't 0
- the difference between "smooth" and "equal to its Taylor series"
- how to join two curves without anybody noticing

## The flattest curve

```math
f(x) = \begin{cases} e^{-\frac{1}{x^2}} & \text{for } x \ne 0 \\ 0 & \text{for } x = 0 \end{cases}
```

```graph
alt: The curve of e to the minus 1 over x squared, from -3 to 3. Around 0, it looks as if it's lying on the axis. Further out, it climbs toward 1.
title: It looks flat, but it only touches 0 once
x: -3..3
y: -0.2..1.2
xstep: 1
ystep: 1
y = e^(-1/x^2) for -3..-0.05
y = e^(-1/x^2) for 0.05..3
point (0, 0)
```

For $`x \to 0`$, $`\frac{1}{x^2}`$ grows without end, so $`f(x)`$ goes to 0. There's no gap. But look how fast:

| $`x`$ | $`f(x)`$ |
|---|---|
| 1 | 0.37 |
| 0.5 | 0.018 |
| 0.25 | 0.0000001 |
| 0.1 | a zero, a point, 43 zeros, and then the first digit |

The curve seems to lie on the axis, but it only touches it at one single point.

## All derivatives at 0

> [!NOTE]
> $`f`$ has derivatives of every order, and all of them are 0 at 0.

> **Why?** Away from 0, use the rules. The first derivative is $`\frac{2}{x^3}e^{-\frac{1}{x^2}}`$. Each further one is a polynomial in $`\frac{1}{x}`$ times $`e^{-\frac{1}{x^2}}`$, because the rules never give anything else.
>
> Now for 0 itself. Let $`k`$ be any whole number, and write $`t = \frac{1}{x^2}`$. Then the size of $`\frac{1}{x^k}e^{-\frac{1}{x^2}}`$ is $`t^{\frac{k}{2}} \cdot e^{-t}`$, and that goes to 0 for $`t \to \infty`$, because the exponential beats every power ([RA73](/tracks/real-analysis/ra73-the-exponential-from-nothing)). So every such product goes to 0.
>
> Say $`f^{(n)}(0) = 0`$. Then the quotient for the next derivative is $`\frac{f^{(n)}(x) - 0}{x}`$, again such a product. So $`f^{(n + 1)}(0) = 0`$. By induction, that's true for all $`n`$. ∎

## The Taylor series is wrong

All derivatives at 0 are 0. So the Taylor series is

```math
0 + 0 \cdot x + 0 \cdot x^2 + 0 \cdot x^3 + \dots
```

It converges for every $`x`$, without any trouble. Its sum is 0. But $`f(1) = \frac{1}{e}`$. In the language of [RA56](/tracks/real-analysis/ra56-the-rest-of-a-polynomial): all Taylor polynomials are 0, and the rest is the whole function. The rest never gets smaller.

> [!NOTE]
> A function is **smooth** if it has derivatives of every order. It's **analytic** if it's equal to its Taylor series around each place. Every analytic function is smooth. The other direction is false.

Polynomials, $`e^x`$, sine and cosine are analytic. To prove it, you have to show that the rest goes to 0. Now you know why nobody lets you skip that step.

For an analytic function, a tiny piece determines everything. If you know it close to 0, you know all derivatives there, and so all factors of the series. Smooth functions are free: they can be 0 for a while, and then begin to rise without any warning.

## Useful flatness

Take $`h(x) = e^{-\frac{1}{x}}`$ for $`x > 0`$, and 0 for $`x \le 0`$. The same proof shows that $`h`$ is smooth. With it, you can build:

- a **bump**: $`h(x) \cdot h(1 - x)`$ is positive between 0 and 1, and exactly 0 outside
- a **ramp**: $`\frac{h(x)}{h(x) + h(1 - x)}`$ is 0 up to 0, 1 from 1 on, and smooth everywhere

```graph
alt: A smooth ramp: 0 on the left, then a gentle climb between 0 and 1, and then 1.
title: From 0 to 1, and no derivative jumps
x: -1..2
y: -0.2..1.2
xstep: 1
ystep: 1
segment (-1, 0) (0, 0)
y = e^(-1/x)/(e^(-1/x) + e^(-1/(1 - x))) for 0.02..0.98
segment (1, 1) (2, 1)
```

So you can join any two smooth curves without a corner, a kink, or a jump in any derivative. In [RA49](/tracks/real-analysis/ra49-smooth-means-no-gaps), you joined two pieces so that the first derivative fits. This ramp makes **all** of them fit. Engineers use it to switch something on gently, and mathematicians use it to cut a big problem into small ones.

> [!PITFALL]
> "The Taylor series converges" and "it converges **to the function**" are two different claims.

> [!TIP]
> `limit(e^(-1/x^2)/x^10, x, 0)` ([try it](/math#limit%28e%5E%28-1%2Fx%5E2%29%2Fx%5E10%2C%20x%2C%200%29)) shows that even divided by $`x^{10}`$, it goes to 0.

## Practice

Let $`f(x) = e^{-\frac{1}{x^2}}`$ with $`f(0) = 0`$.

1. What's $`f(\frac{1}{2})`$, as a power of $`e`$? Give the exponent.
2. What's $`f''(0)`$?
3. What does $`\frac{f(x)}{x^{100}}`$ go to for $`x \to 0`$?
4. What does $`f(x)`$ go to for $`x \to \infty`$?
5. What's the Taylor polynomial of degree 8 of $`f`$ at 0, put in at $`x = 3`$?

And now:

6. $`g(x) = f(x) + \cos(x)`$. What's the sum of its Taylor series around 0 at $`x = \pi`$?
7. Is $`g`$ from exercise 6 equal to its Taylor series at $`x = \pi`$?
8. The ramp $`\frac{h(x)}{h(x) + h(1 - x)}`$ is 0 up to 0 and 1 from 1 on. What's its value at $`\frac{1}{2}`$?
9. A smooth function is 0 for all $`x \le 2`$. What's its fifth derivative at 2?

:::solution Answers
1. $`-4`$. $`\frac{1}{(1/2)^2} = 4`$
2. $`0`$. All of them are.
3. $`0`$. The exponential beats every power.
4. $`1`$. $`e^0`$
5. $`0`$. The polynomial is 0 everywhere.
6. $`-1`$. The series only sees the cosine.
7. No. $`f(\pi)`$ is missing, and it isn't 0.
8. $`\frac{1}{2}`$. $`h(\frac{1}{2})`$ over twice the same number
9. $`0`$. From the left, all derivatives are 0, and they have no gap.
:::
