---
title: "MV8: Good enough nearby"
group: "Unit 1: Surfaces and slopes"
summary: Replace a surface with its tangent plane, and see how far measuring errors reach.
---
## What you'll learn

- how to estimate values with the tangent plane
- what $`df`$ means
- how errors in a measurement add up

## The stand-in

*What's $`\sqrt{3.1^2 + 3.9^2}`$, without a calculator?* At $`(3, 4)`$, it's easy: $`\sqrt{9 + 16} = 5`$. And $`(3.1, 3.9)`$ is close by. So use the tangent plane as a stand-in for $`f(x, y) = \sqrt{x^2 + y^2}`$.

The slopes are $`f_x = \frac{x}{\sqrt{x^2 + y^2}}`$ and $`f_y = \frac{y}{\sqrt{x^2 + y^2}}`$. At $`(3, 4)`$, they're $`0.6`$ and $`0.8`$. You go 0.1 along $`x`$, and $`-0.1`$ along $`y`$:

```math
5 + 0.6 \cdot 0.1 + 0.8 \cdot (-0.1) = 4.98
```

The true value is about 4.982. The plane is off by only 0.002.

> **New value ≈ old value + slope along $`x`$ · step along $`x`$ + slope along $`y`$ · step along $`y`$**

This is called the **linear approximation**. It's the formula of the tangent plane, used for calculating.

## Small steps have names

If the steps are small, people write $`dx`$ and $`dy`$ for them, and $`df`$ for the change that they cause:

```math
df = f_x \, dx + f_y \, dy
```

That's the **total differential** of $`f`$. It says: **the changes simply add up**, each one with its own slope. For $`A = xy`$, the area of a rectangle, it's

```math
dA = y \, dx + x \, dy
```

You can see both parts: a thin strip on one side, $`y`$ long and $`dx`$ wide, and a thin strip on the other side. What's missing is the tiny corner $`dx \cdot dy`$. It's so small that nobody misses it.

## How wrong can it be?

Nobody measures exactly. You measure a table top: 30 cm by 20 cm, each side up to 0.1 cm too long or too short. *How wrong can the area be?*

In the worst case, both errors go in the same direction. So add them up **without** their signs:

```math
|f_x| \cdot 0.1 + |f_y| \cdot 0.1 = 20 \cdot 0.1 + 30 \cdot 0.1 = 5
```

The area is 600 cm², give or take 5 cm².

It gets even shorter with percentages. Divide $`dA = y \, dx + x \, dy`$ by $`A = xy`$:

```math
\frac{dA}{A} = \frac{dx}{x} + \frac{dy}{y}
```

> [!NOTE]
> In a product, the errors in percent add up. If one side is 2% off and the other one 3%, the area can be about 5% off. An exponent counts as often as it says: for $`\pi r^2 h`$, the error of $`r`$ counts twice.

> [!PITFALL]
> The plane is only a good stand-in **close** to the point. With $`(3, 4)`$ as the start, you get 13.2 for $`(10, 9)`$, and the true value is 13.45. How far you may go depends on how much the surface bends.

> [!TIP]
> `nearby(sqrt(x^2 + y^2), (3, 4), (3.1, 3.9))` ([try it](/math#nearby%28sqrt%28x%5E2%20%2B%20y%5E2%29%2C%20%283%2C%204%29%2C%20%283.1%2C%203.9%29%29)) calculates with the plane and compares. `errorof(x*y, (30, 20), (0.1, 0.1))` ([try it](/math#errorof%28x%2Ay%2C%20%2830%2C%2020%29%2C%20%280.1%2C%200.1%29%29)) adds up the errors.

## Practice

Use the tangent plane in problems 1 to 4.

1. $`f = xy`$. Start at $`(3, 4)`$. What do you get for $`f(3.1, 4.2)`$?
2. By how much is that too small?
3. $`f = x^2 + y^2`$. Start at $`(1, 2)`$. What do you get for $`f(1.1, 2.1)`$?
4. $`f = \sqrt{x^2 + y^2}`$. Start at $`(3, 4)`$. What do you get for $`f(3.05, 3.95)`$?
5. A sheet is 50 cm by 30 cm, and each side can be 0.1 cm off. By how many cm² can the area be off?
6. A can has the radius 5 cm and the height 10 cm. The radius grows by 0.1 cm. By about how many cm³ does the volume grow? Write a multiple of $`\pi`$.
7. The voltage is 1% off and the current 2%. The power is their product. By how many percent can it be off?
8. $`f = x^2 y`$. $`x`$ is 1% off and $`y`$ is 3% off. By how many percent can $`f`$ be off?
9. $`f = x^2 y`$. What's $`df`$ for $`x = 2`$, $`y = 3`$, $`dx = 0.1`$ and $`dy = 0.2`$?

:::solution Answers
1. $`13`$. $`12 + 4 \cdot 0.1 + 3 \cdot 0.2`$
2. $`0.02`$. It's the corner $`0.1 \cdot 0.2`$.
3. $`5.6`$. $`5 + 2 \cdot 0.1 + 4 \cdot 0.1`$
4. $`4.99`$. $`5 + 0.6 \cdot 0.05 - 0.8 \cdot 0.05`$
5. $`8`$. $`30 \cdot 0.1 + 50 \cdot 0.1`$
6. $`10\pi`$. $`2\pi r h \cdot 0.1`$
7. $`3`$
8. $`5`$. The error of $`x`$ counts twice.
9. $`2`$. $`2xy \, dx + x^2 \, dy = 1.2 + 0.8`$
:::

## Self-check

> [!CHECK]
> - What do you need to estimate a value close by?
> - Why do errors get added without their signs?
> - What happens to the percentages in a product?

## Checkpoint

All of this works if a plane fits the surface. Does one always fit? Not quite: [MV9](/tracks/multivariable-calculus/mv09-smooth-enough).
