---
title: "NM13: Not too small"
group: "Unit 1: Rounding and errors"
summary: A smaller step makes a better slope. Until it doesn't.
---
## What you'll learn

- the difference between a truncation error and a rounding error
- why a tiny step gives a bad slope
- how to pick the best step

## Two kinds of errors

How do you get the slope of $`x^2`$ at 1 if you only have a calculator? Take a small step $`h`$, and divide:

```math
\frac{f(1 + h) - f(1)}{h}
```

That's the slope of a line through two points. The derivative would be the limit for $`h \to 0`$, but you stop early, at some small $`h`$. The error that you make by stopping is called the **truncation error**. It has nothing to do with computers. You'd make it with infinitely many digits, too.

For $`x^2`$, you can even see it:

```math
\frac{(1 + h)^2 - 1}{h} = \frac{2h + h^2}{h} = 2 + h
```

The true slope is 2, so the truncation error is $`h`$. Make $`h`$ ten times smaller, and the error is ten times smaller. So take a tiny one!

## Then comes the rounding

Let a machine with 6 digits do it for $`\sqrt{x}`$ at 2, where the true slope is 0.353553:

| $`h`$ | Slope | Error |
|---|---|---|
| 0.1 | 0.3493 | 0.0043 |
| 0.01 | 0.353 | 0.00055 |
| 0.001 | 0.36 | 0.0064 |
| 0.0001 | 0.4 | 0.046 |
| 0.00001 | 1 | 0.65 |
| 0.000001 | 0 | 0.35 |

At first, it gets better. Then it gets worse, and at the end, the slope is 0. That's cancellation, of course: $`f(2 + h)`$ and $`f(2)`$ are nearly the same, and the smaller $`h`$ is, the more digits vanish. And then you divide by the tiny $`h`$, and the error blows up.

> **The truncation error gets smaller with $`h`$. The rounding error gets larger. In between is the best step.**

## The V

With 16 digits, the total error is about

```math
h + \frac{10^{-16}}{h}
```

Here's the picture. On the way to the right, $`h`$ gets smaller: at 3, it's $`10^{-3}`$, and at 8, it's $`10^{-8}`$. The height is the power of ten of the error.

```graph
alt: The size of the total error for smaller and smaller steps. From the left, it goes down in a straight line, reaches its lowest point at 8 and goes up again.
title: First down, then up
x: -0.5..16.5
y: -9.5..1.5
xstep: 2
ystep: 2
y = ln(10^(-x) + 10^(x - 16))/ln(10) for x in 0..16
point (8, ln(2*10^(-8))/ln(10)) "best"
```

The two parts are equal if $`h^2 = 10^{-16}`$, so at $`h = 10^{-8}`$. That's the lowest point, and there, the slope has only about 8 good digits. **Half** of your digits are gone, even with the best step.

> **For a slope from two points, take a step of about $`\sqrt{\varepsilon}`$, so about $`10^{-8}`$.**

In unit 4, you'll find better formulas that get more out of the same digits.

> [!PITFALL]
> "The smaller, the better" is the most common mistake with numerical methods. It holds on paper. On a computer, $`h = 10^{-16}`$ gives you 0, because $`1 + 10^{-16}`$ is 1.

> [!TIP]
> `tinysteps(sqrt(x), 2, 6)` ([try it](/math#tinysteps%28sqrt%28x%29%2C%202%2C%206%29)) makes this table for any function, and names the best step.

## Practice

1. For $`x^2`$ at 1, what's the truncation error with $`h = 0.01`$?
2. The formula gives $`2 + h`$. What slope do you get with $`h = 0.5`$?
3. For $`x^2`$ at 3, the formula gives $`6 + h`$. What's the error with $`h = 0.1`$?
4. What's $`\frac{f(2 + h) - f(2)}{h}`$ for $`f(x) = 5x`$, whatever $`h`$ is?
5. The total error is $`h + \frac{0.0001}{h}`$. What's the best $`h`$?
6. How large is the total error there?
7. And with $`h = 0.001`$?
8. A 32-bit number has about 7 digits, so the total error is about $`h + \frac{10^{-7}}{h}`$. Which power of ten is closest to the best $`h`$: $`10^{-1}`$, $`10^{-3}`$ or $`10^{-6}`$?
9. You add up only the first 10 terms of a series. Is what's missing a truncation error or a rounding error?

:::solution Answers
1. $`0.01`$. The error is $`h`$.
2. $`2.5`$. $`2 + 0.5`$
3. $`0.1`$. The true slope is 6.
4. $`5`$. On a straight line, there's no truncation error at all.
5. $`0.01`$. $`h^2 = 0.0001`$
6. $`0.02`$. $`0.01 + 0.01`$
7. $`0.101`$. $`0.001 + 0.1`$, so five times worse
8. $`10^{-3}`$. $`\sqrt{10^{-7}} \approx 0.0003`$ lies closest to it.
9. A truncation error. You stopped early.
:::

## Self-check

> [!CHECK]
> - Which error would you make even with infinitely many digits?
> - Why does the rounding error grow if $`h`$ shrinks?
> - Where's the lowest point of the V?

## Checkpoint

Every step can be a little wrong. So why not make fewer steps? [NM14](/tracks/numerical-methods/nm14-fewer-steps).
