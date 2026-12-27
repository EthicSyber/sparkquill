---
title: "CA30: The way back"
group: "Unit 3: Integrals"
summary: From a slope back to its function, and why the way back has more than one end.
---
## What you'll learn

- what an antiderivative is
- why there's always a $`+\,C`$
- how to check your answer in ten seconds

## Turning the question around

Until now you had a function and looked for its slope. Now you have the slope and look for the function. *Which function has the derivative $`2x`$?*

You know one from [CA1](/tracks/calculus/ca01-the-exponent-comes-down): $`x^2`$. A function whose derivative is $`f`$ is called an **antiderivative** of $`f`$. People often write it with a capital letter, $`F`$:

```math
F'(x) = f(x)
```

## More than one answer

But $`x^2 + 1`$ has the derivative $`2x`$, too. So do $`x^2 - 2`$ and $`x^2 + 100`$. A number that's added moves the curve up or down, and that doesn't change its slope anywhere.

```graph
alt: Four copies of the same parabola, y = x squared plus C, for C = -2, 0, 2 and 4. At x = 1, a short tangent is drawn on each of them. All four tangents are parallel, with the slope 2.
title: Move C: the curve goes up and down, its slope at 1 stays
x: -4..4
y: -3..8
xstep: 1
ystep: 1
slider c = 1 (-3..4 step 0.5)
y = x^2
y = x^2 + c
segment (0.4, -0.2) (1.6, 2.2)
segment (0.4, c - 0.2) (1.6, c + 2.2)
point (1, 1)
point (1, 1 + c)
show "C" = c
```

Are there any others? No. If two functions have the same slope everywhere, their difference has the slope 0 everywhere. By the mean value theorem ([CA21](/tracks/calculus/ca21-somewhere-in-between)), a function like that never changes, so it's a number. The answer to the question is therefore a whole family:

```math
x^2 + C \qquad \text{where C is any number}
```

## The sign for it

This family has a sign of its own, a long S, and a name, the **indefinite integral**:

```math
\int 2x \, dx = x^2 + C
```

Read it as "the integral of $`2x`$". The $`dx`$ at the end says which letter is the variable. Where the S comes from, you'll see in [CA34](/tracks/calculus/ca34-the-long-s).

## The check

Finding an antiderivative can be hard. Checking one never is: **take the derivative**. If you get back what's between the long S and the $`dx`$, your answer is right.

*Is $`\int x e^x \, dx = x e^x - e^x + C`$?* Use the product rule: $`e^x + x e^x - e^x = x e^x`$. Yes.

> [!PITFALL]
> Don't leave out the $`+\,C`$. Without it you've found one function out of infinitely many. In [CA32](/tracks/calculus/ca32-where-did-it-start) you'll see that $`C`$ is often the most interesting part.

> [!TIP]
> [`integrate(2x)`](/math#integrate%282x%29) finds antiderivatives and tells you how it got there.

## Practice

1. Find an antiderivative of $`2x`$ whose value at 0 is 7.
2. Is $`x^3 + 4`$ an antiderivative of $`3x^2`$?
3. $`\int \cos x \, dx`$
4. $`\int e^x \, dx`$
5. $`\int 5 \, dx`$
6. $`F(x) = \ln(x^2 + 1)`$ is an antiderivative of which function?
7. Is $`\int \ln x \, dx = x\ln x - x + C`$ right?
8. Two functions have the same derivative. At 0 their values are 3 and 8. How far are they apart at 10?

:::solution Answers
1. $`x^2 + 7`$
2. Yes. The derivative of $`x^3 + 4`$ is $`3x^2`$.
3. $`\sin x + C`$
4. $`e^x + C`$
5. $`5x + C`$
6. $`\dfrac{2x}{x^2 + 1}`$
7. Yes. The derivative is $`\ln x + 1 - 1 = \ln x`$.
8. $`5`$. Their difference is the same everywhere.
:::

## Self-check

> [!CHECK]
> - What does $`F' = f`$ say in words?
> - Why can't there be an antiderivative outside the family with $`+\,C`$?
> - How do you check an integral?

## Checkpoint

Guessing works for a start. Rules work better: [CA31](/tracks/calculus/ca31-rules-in-reverse).
