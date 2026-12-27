---
title: "CA72: New series from old"
group: "Unit 5: Series"
summary: Put in, multiply, divide, integrate. Derivatives are the last resort.
---
## What you'll learn

- how to find series without taking derivatives
- how to solve hard limits at a glance
- how to integrate a function that has no antiderivative

## Put in

The eighth derivative of $`e^{-x^2}`$ would take you a page. But the series of $`e^x`$ is true for every number, also for $`-x^2`$:

```math
e^{-x^2} = 1 - x^2 + \frac{x^4}{2!} - \frac{x^6}{3!} + \dots = \sum_{k=0}^{\infty} \frac{(-1)^k x^{2k}}{k!}
```

The same goes for a factor outside. Divide the sine series by $`x`$, and there's nothing left to divide by:

```math
\frac{\sin x}{x} = 1 - \frac{x^2}{3!} + \frac{x^4}{5!} - \dots
```

You can see the limit at 0. It's 1.

## Multiply

Multiply two series like polynomials, and only keep the powers you need. *What are the first terms of $`e^x \sin x`$?*

```math
\left(1 + x + \frac{x^2}{2} + \dots\right)\left(x - \frac{x^3}{6} + \dots\right) = x + x^2 + \left(\frac{1}{2} - \frac{1}{6}\right) x^3 + \dots
```

So it starts with $`x + x^2 + \frac{x^3}{3}`$.

## Limits at a glance

Near 0, the lowest power decides. *What's $`\lim_{x \to 0} \frac{x - \sin x}{x^3}`$?* With L'Hôpital's rule ([CA27](/tracks/calculus/ca27-when-limits-fight)) you'd need three rounds. With the series you need one line:

```math
\frac{x - \sin x}{x^3} = \frac{\frac{x^3}{6} - \frac{x^5}{120} + \dots}{x^3} = \frac{1}{6} - \frac{x^2}{120} + \dots \to \frac{1}{6}
```

## The integral nobody can write down

The bell curve $`e^{-x^2}`$ has no antiderivative made of the functions you know ([CA50](/tracks/calculus/ca50-when-no-formula-helps)). It does have a series, and you can integrate that term by term:

```math
\int_0^1 e^{-x^2} \, dx = 1 - \frac{1}{3} + \frac{1}{5 \cdot 2!} - \frac{1}{7 \cdot 3!} + \frac{1}{9 \cdot 4!} - \dots
```

The five terms you see give $`0.7475`$. The signs take turns, so the error is less than the next term, $`\frac{1}{11 \cdot 5!} \approx 0.0008`$. The right value is $`0.7468`$.

```graph
alt: The bell curve e to the minus x squared, with its polynomial of degree 8 dashed. From minus 1 to 1 the two can't be told apart, and the colored area from 0 to 1 is below both.
title: From 0 to 1, the copy does the job
x: -2.3..2.3
y: -0.3..1.5
xstep: 1
ystep: 0.5
y = e^(-x^2)
dashed curve (t, 1 - t^2 + t^4/2 - t^6/6 + t^8/24) for t in -1.7..1.7
area e^(-x^2) for 0..1
text (-1.95, 0.75) "degree 8"
```

All of statistics is built on this integral. The tables for the bell curve came from sums like this one.

## A series tells you derivatives

*What's the sixth derivative of $`e^{x^2}`$ at 0?* The number in front of $`x^6`$ is $`\frac{1}{3!}`$. It has to be $`\frac{f^{(6)}(0)}{6!}`$. So the derivative is $`\frac{6!}{3!} = 120`$.

> [!PITFALL]
> Before you put something in, look at whether it goes to 0 at the center. For $`e^{\cos x}`$ at 0, $`\cos x`$ goes to 1, so write it as $`e \cdot e^{\cos x - 1}`$ first.

> [!TIP]
> [`taylor(e^x*sin(x), 0, 5)`](/math#taylor%28e%5Ex%2Asin%28x%29%2C%200%2C%205%29) finds the first powers of any product, and [`powerseries(x*e^(-x^2))`](/math#powerseries%28x%2Ae%5E%28-x%5E2%29%29) finds the general term if there's a pattern.

## Practice

In problems 1 to 5, find the terms up to the power given.

1. $`e^{x^2}`$ up to $`x^4`$
2. $`x \sin x`$ up to $`x^6`$
3. $`\cos(x^2)`$ up to $`x^8`$
4. $`e^x \cos x`$ up to $`x^3`$
5. $`\dfrac{e^x}{1 - x}`$ up to $`x^2`$
6. $`\lim_{x \to 0} \dfrac{e^x - 1 - x}{x^2}`$
7. $`\lim_{x \to 0} \dfrac{\cos x - 1 + \frac{x^2}{2}}{x^4}`$
8. $`\lim_{x \to 0} \dfrac{x - \arctan x}{x^3}`$
9. What do the first two terms of the series give for $`\int_0^1 \sin(x^2) \, dx`$?
10. What's the eighth derivative of $`\cos(x^2)`$ at 0?

:::solution Answers
1. $`1 + x^2 + \dfrac{x^4}{2}`$
2. $`x^2 - \dfrac{x^4}{6} + \dfrac{x^6}{120}`$
3. $`1 - \dfrac{x^4}{2} + \dfrac{x^8}{24}`$
4. $`1 + x - \dfrac{x^3}{3}`$
5. $`1 + 2x + \dfrac{5x^2}{2}`$
6. $`\dfrac{1}{2}`$
7. $`\dfrac{1}{24}`$
8. $`\dfrac{1}{3}`$
9. $`\dfrac{1}{3} - \dfrac{1}{42} = \dfrac{13}{42}`$
10. $`1680`$, which is $`\frac{8!}{4!}`$.
:::

## Self-check

> [!CHECK]
> - What are the four ways to make a new series?
> - Why does the lowest power decide a limit at 0?
> - How do you integrate $`e^{-x^2}`$?

## Checkpoint

Roots are still missing. Isaac Newton found their series before he was 24: [CA73](/tracks/calculus/ca73-any-power-at-all).
