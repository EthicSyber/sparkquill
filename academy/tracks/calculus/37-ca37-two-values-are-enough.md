---
title: "CA37: Two values are enough"
group: "Unit 3: Integrals"
summary: Find an antiderivative, put in both limits, subtract.
---
## What you'll learn

- the second half of the fundamental theorem
- how to work out a definite integral in two lines
- when the shortcut is not allowed

## From infinitely many strips to two numbers

The area function $`A(x) = \int_a^x f(t) \, dt`$ is an antiderivative of $`f`$. Now take **any** antiderivative $`F`$ you like. It's from the same family, so $`F(x) = A(x) + C`$. Subtract the values at the two limits:

```math
F(b) - F(a) = \left(A(b) + C\right) - \left(A(a) + C\right) = A(b) - 0
```

The $`C`$ is gone, and $`A(a) = 0`$, because there's no area yet. What's left is the integral:

```math
\int_a^b f(x) \, dx = F(b) - F(a)
```

That's the second half of the **fundamental theorem of calculus**. In [CA33](/tracks/calculus/ca33-thin-rectangles) it took a sum formula and a limit to find the area under $`x^2`$ from 0 to 3. Now it takes one line:

```math
\int_0^3 x^2 \, dx = \left[\frac{x^3}{3}\right]_0^3 = \frac{27}{3} - \frac{0}{3} = 9
```

The square brackets with the limits mean "the value at the top minus the value at the bottom".

```graph
alt: The antiderivative F(x) = x cubed over 3 from 0 to 3. At 0 it has the value 0, at 3 the value 9. The upright distance between the two values, 9, is the area under x squared.
title: How much F has climbed is the area under its slope
x: -1..4
y: -1..11
xstep: 1
ystep: 1
y = x^3/3 for -1..3.15
point (0, 0)
point (3, 9)
dashed segment (0, 0) (3, 0)
segment (3, 0) (3, 9)
text (3.5, 4.5) "9"
text (2, 4.6) "F"
```

There's a simple reason why this works. $`f`$ is the slope of $`F`$. Adding up all the small climbs $`f(x)\,dx`$ gives the whole climb, $`F(b) - F(a)`$.

## Three examples

```math
\begin{aligned}
\int_1^4 \sqrt{x} \, dx &= \left[\frac{2}{3}x^{3/2}\right]_1^4 = \frac{16}{3} - \frac{2}{3} = \frac{14}{3} \\
\int_0^{\pi} \sin x \, dx &= \left[-\cos x\right]_0^{\pi} = 1 - (-1) = 2 \\
\int_1^{e} \frac{1}{x} \, dx &= \left[\ln|x|\right]_1^{e} = 1 - 0 = 1
\end{aligned}
```

One hill of the sine has the area 2, exactly. Who would have guessed?

You don't need a $`+\,C`$ here. It would cancel anyway.

## When it's not allowed

*What's $`\int_{-1}^{1} \frac{1}{x^2} \, dx`$?* The shortcut says $`\left[-\frac{1}{x}\right]_{-1}^{1} = -1 - 1 = -2`$. But the curve is above the axis everywhere, so a negative number can't be right. The reason: at 0, the function has no value, and next to it the curve goes up without end. Before you use the theorem, check that the function has **no breaks between the limits**.

> [!PITFALL]
> Put brackets around the second value. $`\left[x^2 - 3x\right]_1^2 = (4 - 6) - (1 - 3) = 0`$. Without them, it's easy to subtract only the first term.

> [!TIP]
> [`integrate(sqrt(x), 1, 4)`](/math#integrate%28sqrt%28x%29%2C%201%2C%204%29) works out a definite integral. [`nint(e^(-x^2), 0, 1)`](/math#nint%28e%5E%28-x%5E2%29%2C%200%2C%201%29) gives a decimal when there's no antiderivative you could write down.

## Practice

1. $`\int_0^2 3x^2 \, dx`$
2. $`\int_1^3 (2x + 1) \, dx`$
3. $`\int_0^{\pi/2} \cos x \, dx`$
4. $`\int_0^1 e^x \, dx`$
5. $`\int_1^2 \dfrac{1}{x^2} \, dx`$
6. $`\int_{-1}^2 (x^2 - 1) \, dx`$
7. $`\int_1^5 \dfrac{3}{x} \, dx`$
8. $`\int_0^1 \dfrac{4}{1 + x^2} \, dx`$
9. Why can't you use the theorem for $`\int_{-2}^{3} \dfrac{1}{x} \, dx`$?

:::solution Answers
1. $`8`$
2. $`10`$
3. $`1`$
4. $`e - 1`$
5. $`\dfrac{1}{2}`$
6. $`0`$
7. $`3\ln 5`$
8. $`\pi`$, because $`4\arctan 1 = \pi`$.
9. $`\dfrac{1}{x}`$ has no value at 0, and 0 is between the limits.
:::

## Self-check

> [!CHECK]
> - Why does the constant $`C`$ not matter here?
> - What do you have to check before you use the theorem?
> - What does $`F(b) - F(a)`$ mean if $`f`$ is a speed?

## Checkpoint

You can integrate everything in the table now. For functions inside functions you need one more rule: [CA38](/tracks/calculus/ca38-gears-in-reverse).
