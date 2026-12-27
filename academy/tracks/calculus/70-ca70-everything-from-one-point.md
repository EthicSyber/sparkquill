---
title: "CA70: Everything from one point"
group: "Unit 5: Series"
summary: For many functions, the endless Taylor polynomial is the function itself.
---
## What you'll learn

- the series of $`e^x`$, sine and cosine
- how a calculator can know $`\sin 1`$
- what the derivatives at one point say about the whole curve

## Never stop

Let the degree of the Taylor polynomial grow without end, and you have the **Taylor series**. With the center 0, it's also called a Maclaurin series. These three are the ones to know by heart:

```math
\begin{aligned}
e^x &= 1 + x + \frac{x^2}{2!} + \frac{x^3}{3!} + \dots = \sum_{k=0}^{\infty} \frac{x^k}{k!} \\
\sin x &= x - \frac{x^3}{3!} + \frac{x^5}{5!} - \dots = \sum_{k=0}^{\infty} \frac{(-1)^k x^{2k+1}}{(2k + 1)!} \\
\cos x &= 1 - \frac{x^2}{2!} + \frac{x^4}{4!} - \dots = \sum_{k=0}^{\infty} \frac{(-1)^k x^{2k}}{(2k)!}
\end{aligned}
```

They converge for **every** $`x`$, because the factorial beats every power ([CA65](/tracks/calculus/ca65-the-next-one-over-this-one)).

Look at how well they fit together. Take the derivative of the sine series term by term, and you get the cosine series. Take the one of $`e^x`$, and each term becomes the one before it. The series is its own slope! The sine is odd, and it has only odd powers. The cosine is even, and it has only even ones.

```graph
alt: A sine wave with its polynomials of degree 1, 5 and 9. The straight line leaves the wave soon after 1, degree 5 after about 3, and degree 9 follows it past the first valley.
title: The higher the degree, the longer the copy stays on the wave
x: -1..8.4
y: -2.2..2.4
xstep: pi/2
ystep: 1
y = sin(x)
dashed curve (t, t) for t in -1..2.3
dashed curve (t, t - t^3/6 + t^5/120) for t in -1..4.1
dashed curve (t, t - t^3/6 + t^5/120 - t^7/5040 + t^9/362880) for t in -1..6.35
text (1.15, 1.9) "1"
text (3.5, 1.9) "5"
text (5.75, 1.9) "9"
```

## How to know sin 1

A computer chip can add and multiply. It has no unit circle inside. But this it can do:

```math
\sin 1 \approx 1 - \frac{1}{6} + \frac{1}{120} - \frac{1}{5040} \approx 0.841468
```

The right value is $`0.841471`$. Four terms, and you're off by less than 3 millionths. Real programs first turn a large angle into a small one, and they fine-tune the numbers in front a little. But the idea is this one.

For $`x = 1`$, the first series gives you the number $`e`$ itself:

```math
e = 1 + 1 + \frac{1}{2} + \frac{1}{6} + \frac{1}{24} + \dots = \sum_{k=0}^{\infty} \frac{1}{k!}
```

## One point knows it all

Think about how strange this is. You only use the derivatives **at 0**. A tiny piece of the curve around 0 contains the whole wave, out to infinity.

It works with any center. For $`e^x`$ at 1, all the derivatives are $`e`$, so

```math
e^x = \sum_{k=0}^{\infty} \frac{e}{k!} (x - 1)^k
```

And it works backwards. The number in front of $`x^k`$ is $`\frac{f^{(k)}(0)}{k!}`$, so a series tells you every derivative at 0 at once. *What's the tenth derivative of $`\cos x`$ at 0?* The number in front of $`x^{10}`$ is $`-\frac{1}{10!}`$, so it's $`-1`$.

> [!NOTE]
> Not every function plays along. $`f(x) = e^{-1/x^2}`$, with $`f(0) = 0`$, is so flat at 0 that **all** its derivatives there are 0. Its Taylor series is 0, but the function isn't. In the next lesson, you'll see how to make sure.

> [!TIP]
> [`powerseries(sin(x))`](/math#powerseries%28sin%28x%29%29) writes down the general term. [`powerseries(e^x, 1)`](/math#powerseries%28e%5Ex%2C%201%29) moves the center to 1.

## Practice

In problems 1 to 4, write the function as a series with the center given.

1. $`e^{-x}`$ at 0
2. $`\cos(3x)`$ at 0
3. $`x^2 e^x`$ at 0
4. $`e^x`$ at 2
5. What's $`\sum_{k=0}^{\infty} \dfrac{2^k}{k!}`$?
6. What's $`\sum_{k=0}^{\infty} \dfrac{(-1)^k \pi^{2k}}{(2k)!}`$?
7. What's $`\sum_{k=0}^{\infty} \dfrac{(-1)^k}{(2k + 1)!}`$?
8. The series of a function starts with $`5 - 2x + 3x^2 + \dots`$ What's $`f''(0)`$?
9. What's the seventh derivative of $`\sin x`$ at 0?

:::solution Answers
1. $`\sum_{k=0}^{\infty} \dfrac{(-1)^k x^k}{k!}`$
2. $`\sum_{k=0}^{\infty} \dfrac{(-1)^k 9^k x^{2k}}{(2k)!}`$
3. $`\sum_{k=0}^{\infty} \dfrac{x^{k+2}}{k!}`$
4. $`\sum_{k=0}^{\infty} \dfrac{e^2 (x - 2)^k}{k!}`$
5. $`e^2`$
6. $`-1`$, because it's $`\cos \pi`$.
7. $`\sin 1`$
8. $`6`$, which is $`3 \cdot 2!`$.
9. $`-1`$
:::

## Self-check

> [!CHECK]
> - Can you write down the three series without looking?
> - Why does the sine have only odd powers?
> - How do you read a derivative off a series?

## Checkpoint

"Off by less than 3 millionths." How can you know that without knowing the right value? [CA71](/tracks/calculus/ca71-how-good-is-the-copy).
