---
title: "CA10: The slope of a logarithm"
group: "Unit 1: Derivatives"
summary: The logarithm fills a gap: it's the function whose slope is one over x.
---
## What you'll learn

- the derivative of ln x and why it's so simple
- logarithms with other bases
- why the rules for logarithms save work

## Get it from e

The logarithm undoes the exponential: $`e^{\ln x} = x`$. Take the derivative of both sides. On the left, the chain rule gives $`e^{\ln x}`$, and that's $`x`$, times the derivative we're looking for:

```math
x \cdot (\ln x)' = 1
```

Divide by $`x`$:

```math
\frac{d}{dx} \ln x = \frac{1}{x}
```

No root, no exponential, just $`\frac{1}{x}`$.

```graph
alt: The curve y = ln x with a tangent at a movable point. The slope shown below is always 1 divided by the place: steep near 0, and flatter and flatter further out.
title: Steep at first, and then flatter and flatter
x: -1..9
y: -4..4
xstep: 1
ystep: 1
slider a = 2 (0.3..8 step 0.1)
y = ln(x)
dashed line (a, ln(a)) (a + 1, ln(a) + 1/a)
point (a, ln(a))
show "slope at a" = 1/a
```

At 100, the logarithm climbs with the slope $`\frac{1}{100}`$. It never stops, but it gets very slow.

## A gap is filled

Look at which powers you get as derivatives:

| $`f(x)`$ | $`\frac{x^2}{2}`$ | $`x`$ | ? | $`-\frac{1}{x}`$ | $`-\frac{1}{2x^2}`$ |
|---|---|---|---|---|---|
| $`f'(x)`$ | $`x`$ | $`x^0`$ | $`x^{-1}`$ | $`x^{-2}`$ | $`x^{-3}`$ |

No power has the derivative $`x^{-1}`$. The logarithm is the missing one.

## Other bases and chains

A logarithm with another base is $`\log_a x = \frac{\ln x}{\ln a}`$ ([AT44](/tracks/algebra-2/at44-change-the-base)). And $`\ln a`$ is only a number:

```math
\frac{d}{dx} \frac{\ln x}{\ln a} = \frac{1}{x \ln a}
```

With an inside, you get a pattern that's worth remembering, the derivative of the inside over the inside:

```math
\frac{d}{dx} \ln(x^2 + 1) = \frac{2x}{x^2 + 1} \qquad (\ln u)' = \frac{u'}{u}
```

## Take it apart first

Logarithms turn products into sums and powers into factors ([AT42](/tracks/algebra-2/at42-products-become-sums)). Do that **before** you take the derivative:

```math
\ln\frac{x^3}{x + 1} = 3\ln x - \ln(x + 1)
```

So the derivative is $`\frac{3}{x} - \frac{1}{x + 1}`$. No quotient rule at all.

> [!NOTE]
> $`\ln 5x`$ and $`\ln x`$ have the same derivative. Surprised? $`\ln 5x = \ln 5 + \ln x`$, so the 5 only moves the curve up.

## Practice

Find the derivative in problems 1 to 6.

1. $`4\ln x`$
2. $`\ln(3x + 2)`$
3. $`x\ln x`$
4. $`\ln(x^5)`$
5. $`\ln(\cos x)`$
6. $`\dfrac{\ln x}{x}`$
7. How steep is $`y = \ln x`$ at $`x = \dfrac{1}{4}`$?
8. What's the tangent to $`y = \ln x`$ at $`x = 1`$? Answer with an equation.

:::solution Answers
1. $`\dfrac{4}{x}`$
2. $`\dfrac{3}{3x + 2}`$
3. $`\ln x + 1`$
4. $`\dfrac{5}{x}`$
5. $`-\tan x`$
6. $`\dfrac{1 - \ln x}{x^2}`$
7. $`4`$
8. $`y = x - 1`$
:::

## Self-check

> [!CHECK]
> - Which equation did we start from?
> - What's the pattern for the logarithm of something?
> - Why do 5x and x give the same derivative inside a logarithm?

## Checkpoint

So far, y was always alone on one side. A circle doesn't do you that favor: [CA11](/tracks/calculus/ca11-when-y-hides).
