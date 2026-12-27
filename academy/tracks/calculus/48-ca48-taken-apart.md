---
title: "CA48: Taken apart"
group: "Unit 4: More ways to integrate"
summary: A hard fraction is a sum of easy ones.
---
## What you'll learn

- how to integrate one polynomial over another
- what to do with a squared factor and with one that has no zeros
- when to divide first

## Easy pieces

In [PC37](/tracks/precalculus/pc37-take-a-fraction-apart) you took fractions apart. Here's why that's worth it. *What's $`\int \frac{1}{x^2 - 1} \, dx`$?* As it stands, there's no rule for it. But $`x^2 - 1 = (x - 1)(x + 1)`$, so there are two simple fractions in there:

```math
\frac{1}{x^2 - 1} = \frac{1}{2} \cdot \frac{1}{x - 1} - \frac{1}{2} \cdot \frac{1}{x + 1}
```

And simple fractions become logarithms:

```math
\int \frac{1}{x^2 - 1} \, dx = \frac{\ln|x - 1|}{2} - \frac{\ln|x + 1|}{2} + C = \frac{1}{2} \ln\left|\frac{x - 1}{x + 1}\right| + C
```

A short reminder of how to find the numbers on top: write $`1 = A(x + 1) + B(x - 1)`$ and put in the zeros. With $`x = 1`$ you get $`A = \frac{1}{2}`$, with $`x = -1`$ you get $`B = -\frac{1}{2}`$.

```graph
alt: The graph of 1 over (x squared minus 1) for x greater than 1, and below it the two simple fractions it's made of, one half over (x minus 1) and minus one half over (x plus 1).
title: Two simple curves add up to a harder one
x: 0.6..5
y: -0.8..2.6
xstep: 1
ystep: 1
y = 1/(x^2 - 1) for 1.17..5
dashed curve (t, 1/(2*(t - 1))) for t in 1.2..5
dashed curve (t, -1/(2*(t + 1))) for t in 1..5
text (1.75, 0.2) "sum"
text (2.5, 0.75) "½ · 1/(x − 1)"
text (3.4, -0.45) "−½ · 1/(x + 1)"
```

## What can come up

Every polynomial can be split into factors of the first degree and quadratic ones without real zeros. So there are only three kinds of pieces:

| Piece | Antiderivative |
|---|---|
| $`\frac{1}{x - 3}`$ | $`\ln\left\vert x - 3\right\vert`$ |
| $`\frac{1}{(x - 3)^2}`$ | $`-\frac{1}{x - 3}`$ |
| $`\frac{1}{x^2 + 9}`$ | $`\frac{1}{3}\arctan\frac{x}{3}`$ |

*An example with a quadratic factor, as in [PC38](/tracks/precalculus/pc38-stubborn-bottoms):*

```math
\int \frac{1}{x(x^2 + 1)} \, dx = \int \left(\frac{1}{x} - \frac{x}{x^2 + 1}\right) dx = \ln|x| - \frac{\ln(x^2 + 1)}{2} + C
```

That's a remarkable result. For **every** fraction of two polynomials there's an antiderivative, made of powers, logarithms and arctangents. No other family of functions behaves that well.

## Divide first

All this needs a top with a **lower degree** than the bottom. If it isn't lower, divide ([AT24](/tracks/algebra-2/at24-a-faster-division)), and only the rest goes into the fractions:

```math
\int \frac{x^3}{x^2 - 1} \, dx = \int \left(x + \frac{x}{x^2 - 1}\right) dx = \frac{x^2}{2} + \frac{\ln|x^2 - 1|}{2} + C
```

## An old debt

How do you integrate $`\frac{1}{\cos x}`$? Multiply top and bottom by $`\cos x`$, and with $`u = \sin x`$ it's a fraction of polynomials:

```math
\int \frac{1}{\cos x} \, dx = \int \frac{\cos x}{1 - \sin^2 x} \, dx = \int \frac{1}{1 - u^2} \, du = \frac{1}{2} \ln\left|\frac{1 + \sin x}{1 - \sin x}\right| + C
```

In 1599, Edward Wright added up this integral by hand, in tiny steps. He needed it for sea maps on which a steady compass course is a straight line.

> [!PITFALL]
> A squared factor needs **two** fractions: $`\frac{x}{(x - 1)^2} = \frac{A}{x - 1} + \frac{B}{(x - 1)^2}`$. If you forget the first one, the system has no solution.

> [!TIP]
> [`apart(1/(x^2 - 1))`](/math#apart%281%2F%28x%5E2%20-%201%29%29) takes the fraction apart, [`integrate(1/(x^2 - 1))`](/math#integrate%281%2F%28x%5E2%20-%201%29%29) goes all the way.

## Practice

1. $`\int \dfrac{1}{x^2 - 4} \, dx`$
2. $`\int \dfrac{1}{x(x + 1)} \, dx`$
3. $`\int \dfrac{5x - 1}{x^2 - 1} \, dx`$
4. $`\int \dfrac{x}{(x - 1)^2} \, dx`$
5. $`\int \dfrac{x^2}{x^2 - 1} \, dx`$
6. $`\int_2^3 \dfrac{1}{x^2 - x} \, dx`$
7. $`\int \dfrac{2x + 3}{x^2 + 1} \, dx`$
8. $`\int \dfrac{x + 2}{x(x^2 + 1)} \, dx`$

:::solution Answers
1. $`\dfrac{1}{4} \ln\left|\dfrac{x - 2}{x + 2}\right| + C`$
2. $`\ln|x| - \ln|x + 1| + C`$
3. $`2\ln|x - 1| + 3\ln|x + 1| + C`$
4. $`\ln|x - 1| - \dfrac{1}{x - 1} + C`$
5. $`x + \dfrac{1}{2} \ln\left|\dfrac{x - 1}{x + 1}\right| + C`$
6. $`\ln\dfrac{4}{3}`$
7. $`\ln(x^2 + 1) + 3\arctan x + C`$
8. $`2\ln|x| - \ln(x^2 + 1) + \arctan x + C`$
:::

## Self-check

> [!CHECK]
> - Which three kinds of simple fractions are there?
> - When do you have to divide first?
> - Why do logarithms show up here so often?

## Checkpoint

You've got a whole toolbox now. Which tool goes with which integral? [CA49](/tracks/calculus/ca49-which-way-in).
