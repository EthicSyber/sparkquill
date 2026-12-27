---
title: "CA51: All the way to infinity"
group: "Unit 4: More ways to integrate"
summary: A shape without an end can have an area that's finite.
---
## What you'll learn

- what an integral up to infinity means
- which ones settle on a number and which ones don't
- how to compare instead of calculate

## A tail that never ends

*How large is the whole area under $`y = \frac{1}{x^2}`$, from 1 on, without an end?* You'd think it must be infinite. Find out: stop at some place $`b`$, and then let $`b`$ go as far as it likes.

```math
\int_1^b \frac{1}{x^2} \, dx = \left[-\frac{1}{x}\right]_1^b = 1 - \frac{1}{b}
```

Up to 10 it's $`0.9`$, up to 100 it's $`0.99`$. It never gets past 1. So the infinitely long shape has the area 1:

```math
\int_1^{\infty} \frac{1}{x^2} \, dx = \lim_{b \to \infty} \left(1 - \frac{1}{b}\right) = 1
```

An integral like this is called **improper**. If the limit is a number, the integral **converges**. If not, it **diverges**, and there's no area to speak of.

```graph
alt: Two curves from x = 1 on. The lower one, 1 over x squared, falls quickly, and the colored area below it is 1 in all. The upper one, 1 over x, falls more slowly, and its area grows without end.
title: One tail is thin enough, the other isn't
x: 0.4..8.3
y: -0.15..1.4
xstep: 1
ystep: 0.5
y = 1/x^2 for 0.88..8.3
dashed curve (t, 1/t) for t in 0.8..8.3
area 1/x^2 for 1..8.3
text (4.4, 0.42) "1/x"
text (1.9, 0.12) "1/x²"
```

## Thin enough?

The other curve in the picture, $`\frac{1}{x}`$, looks nearly the same. But:

```math
\int_1^b \frac{1}{x} \, dx = \ln b
```

The logarithm grows slowly, but it grows past every number. This area is infinite. It all depends on how fast the curve falls:

> **$`\int_1^{\infty} \frac{1}{x^p} \, dx`$ converges if $`p > 1`$, and then it's $`\frac{1}{p - 1}`$. If $`p \le 1`$, it diverges.**

Exponentials fall faster than any power, so their tails always converge:

```math
\int_0^{\infty} e^{-x} \, dx = \lim_{b \to \infty} \left(1 - e^{-b}\right) = 1
```

*A dose of medicine leaves the body at the rate $`5e^{-t/4}`$ milligrams per hour. How large was the dose?* Everything leaves in the end, so it's the whole area: $`\int_0^{\infty} 5e^{-t/4} \, dt = 20`$ milligrams.

## Both ends open

Cut anywhere you like, and work out both halves:

```math
\int_{-\infty}^{\infty} \frac{1}{1 + x^2} \, dx = \left[\arctan x\right]_{-\infty}^{0} + \left[\arctan x\right]_0^{\infty} = \frac{\pi}{2} + \frac{\pi}{2} = \pi
```

## Compare

Sometimes you only want to know **whether** it converges. $`e^{-x^2}`$ has no antiderivative you could write down. But from 1 on, $`x^2 \ge x`$, so $`e^{-x^2} \le e^{-x}`$. The larger curve has a finite area. So the smaller one has one, too.

(Its value, from $`-\infty`$ to $`\infty`$, is $`\sqrt{\pi}`$. There's a beautiful proof with a mountain instead of a curve. You'll see it when functions have two variables.)

> [!PITFALL]
> $`f(x) \to 0`$ is **not** enough for an area to be finite. $`\frac{1}{x}`$ goes to 0 as well, and its area is infinite. The curve has to get there fast enough.

> [!TIP]
> Write `inf` for infinity: [`integrate(1/x^2, 1, inf)`](/math#integrate%281%2Fx%5E2%2C%201%2C%20inf%29), or [`integrate(1/x, 1, inf)`](/math#integrate%281%2Fx%2C%201%2C%20inf%29) for one that diverges.

## Practice

Write "diverges" if there's no number.

1. $`\int_1^{\infty} \dfrac{1}{x^3} \, dx`$
2. $`\int_0^{\infty} e^{-2x} \, dx`$
3. $`\int_4^{\infty} \dfrac{1}{\sqrt{x}} \, dx`$
4. $`\int_0^{\infty} x e^{-x} \, dx`$
5. $`\int_0^{\infty} \dfrac{1}{x^2 + 4} \, dx`$
6. $`\int_{-\infty}^0 e^{3x} \, dx`$
7. $`\int_2^{\infty} \dfrac{1}{x^2 - x} \, dx`$
8. $`\int_e^{\infty} \dfrac{1}{x (\ln x)^2} \, dx`$
9. A leak loses $`12e^{-t/5}`$ liters per hour. How much is lost in all?

:::solution Answers
1. $`\dfrac{1}{2}`$
2. $`\dfrac{1}{2}`$
3. It diverges, because the exponent is only $`\frac{1}{2}`$.
4. $`1`$
5. $`\dfrac{\pi}{4}`$
6. $`\dfrac{1}{3}`$
7. $`\ln 2`$
8. $`1`$
9. $`60`$ liters
:::

## Self-check

> [!CHECK]
> - What does the infinity sign at the top of an integral mean?
> - For which exponents does $`\frac{1}{x^p}`$ have a finite tail?
> - How can you know that an area is finite without working it out?

## Checkpoint

A shape can also be endless upward: [CA52](/tracks/calculus/ca52-walls-and-gaps).
