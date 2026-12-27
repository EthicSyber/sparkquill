---
title: "CA4: Two factors"
group: "Unit 1: Derivatives"
summary: The derivative of a product isn't the product of the derivatives. A growing rectangle shows what it is.
---
## What you'll learn

- why you can't just multiply the derivatives
- the product rule and the picture behind it
- how to use it

## A guess that fails

$`x^2 \cdot x^3`$ is $`x^5`$, so its derivative is $`5x^4`$. If you multiply the two derivatives, you get $`2x \cdot 3x^2 = 6x^3`$. That isn't even close. Something else must be going on.

## A rectangle that grows

Take a rectangle with the sides $`u`$ and $`v`$. Its area is the product. Now both sides grow a little:

```graph
alt: A rectangle with the sides u and v. A strip is added at the right side and another one on top, and a small corner fills the gap between the two strips. A slider changes how much both sides grow.
title: Two strips and a corner
grid: none
size: equal
x: -1..8
y: -1..6
slider h = 0.6 (0..1.5 step 0.1)
polygon (0, 0) (5, 0) (5, 3) (0, 3)
polygon (5, 0) (5 + h, 0) (5 + h, 3) (5, 3)
polygon (0, 3) (5, 3) (5, 3 + h) (0, 3 + h)
polygon (5, 3) (5 + h, 3) (5 + h, 3 + h) (5, 3 + h)
text (2.5, 1.5) "u*v"
text (2.5, -0.5) "u"
text (-0.5, 1.5) "v"
show "both strips" = 8h
show "corner" = h^2
```

- The strip on the right: $`u`$ grows, and $`v`$ stays.
- The strip on top: $`v`$ grows, and $`u`$ stays.
- The corner is tiny. With a small step it doesn't count, just like the $`h^2`$ in the power rule.

So the product changes by two strips. That's the **product rule**:

```math
(u \cdot v)' = u' \cdot v + u \cdot v'
```

> **The first one changes while the second one waits. Then the other way around.**

## Check it

For $`u = x^2`$ and $`v = x^3`$ it has to be $`5x^4`$:

```math
2x \cdot x^3 + x^2 \cdot 3x^2 = 2x^4 + 3x^4 = 5x^4
```

## Use it

*What's the derivative of $`(x^2 + 1)\sqrt{x}`$?* Write down all four pieces first:

| $`u = x^2 + 1`$ | $`v = \sqrt{x}`$ |
|---|---|
| $`u' = 2x`$ | $`v' = \frac{1}{2\sqrt{x}}`$ |

```math
\frac{d}{dx} ((x^2 + 1)\sqrt{x}) = 2x\sqrt{x} + \frac{x^2 + 1}{2\sqrt{x}}
```

You need this rule above all when multiplying out isn't possible, for example with a root, a sine or an exponential.

## Three factors

Each of them gets its turn, while the others wait:

```math
(u \cdot v \cdot w)' = u' v w + u v' w + u v w'
```

> [!TIP]
> [`diff((x^2 + 1)*sqrt(x))`](/math#diff%28%28x%5E2%20%2B%201%29%2Asqrt%28x%29%29) names $`u`$ and $`v`$ and shows how they go into the rule.

## Practice

1. $`u = 4`$, $`u' = 3`$, $`v = 2`$ and $`v' = 5`$ at some place. What's $`(u \cdot v)'`$ there?
2. Find the derivative of $`(x + 1)(x^2 - 3)`$.
3. Find the derivative of $`x^3(2x + 5)`$.
4. Find the derivative of $`(x^2 + x)(x^2 - x)`$.
5. Find the derivative of $`x\sqrt{x}`$ with the product rule.
6. $`f(2) = 3`$ and $`f'(2) = 4`$. What's the slope of $`x \cdot f(x)`$ at 2?
7. A field is 50 m long and 20 m wide. It gets 2 m longer and 1 m wider every year. How fast does the area grow now, in m² per year?
8. How steep is $`y = (x^2 - 1)(x + 4)`$ at $`x = 1`$?

:::solution Answers
1. $`26`$, because $`3 \cdot 2 + 4 \cdot 5 = 26`$.
2. $`3x^2 + 2x - 3`$
3. $`8x^3 + 15x^2`$
4. $`4x^3 - 2x`$
5. $`\dfrac{3\sqrt{x}}{2}`$
6. $`11`$, because $`1 \cdot 3 + 2 \cdot 4 = 11`$.
7. $`90`$, because $`2 \cdot 20 + 50 \cdot 1 = 90`$.
8. $`10`$
:::

## Self-check

> [!CHECK]
> - Which two strips are added to the rectangle?
> - Why doesn't the corner count?
> - What does the rule look like for three factors?

## Checkpoint

Where there's a rule for products, there's one for fractions, too: [CA5](/tracks/calculus/ca05-one-over-the-other).
