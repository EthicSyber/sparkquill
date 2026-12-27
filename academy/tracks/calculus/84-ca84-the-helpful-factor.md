---
title: "CA84: The helpful factor"
group: "Unit 6: Differential equations"
summary: You can't sort the letters? Multiply by the right function, and the left side becomes a derivative.
---
## What you'll learn

- how to recognize a linear equation of the first order
- how to find the factor that makes it easy
- how the solution splits into two parts

## The product rule in disguise

*Solve $`x y' + y = x^2`$.* The letters can't be sorted. But look at the left side for a moment. It's what the product rule gives for $`x \cdot y`$:

```math
(x y)' = x y' + y
```

So the equation says $`(xy)' = x^2`$. Integrate both sides, and divide:

```math
x y = \frac{x^3}{3} + C \qquad y = \frac{x^2}{3} + \frac{C}{x}
```

That was luck. The trick is to make this luck happen every time.

## Make your own luck

The form to start from is

```math
y' + p(x) \, y = q(x)
```

These equations are **linear**: there's no $`y^2`$, no $`\sin y`$, and no $`y \cdot y'`$. Multiply everything by a function $`m`$. The left side becomes $`m y' + m p y`$. For the product rule, it should be $`m y' + m' y`$. So you need $`m' = m p`$, and you know what solves that:

> **The factor $`m = e^{\int p \, dx}`$ turns the left side into $`(m y)'`$. It's called the integrating factor.**

*Solve $`y' + y = x`$.* Here $`p = 1`$, so $`m = e^x`$:

```math
(e^x y)' = x e^x
```

Integrate by parts on the right side ([CA44](/tracks/calculus/ca44-the-product-rule-backwards)) and divide by $`e^x`$:

```math
e^x y = x e^x - e^x + C \qquad y = x - 1 + C e^{-x}
```

## Another one

*Solve $`y' + 2x y = 4x`$ with $`y(0) = 5`$.* The integral of $`2x`$ is $`x^2`$, so $`m = e^{x^2}`$:

```math
(e^{x^2} y)' = 4x e^{x^2} \qquad e^{x^2} y = 2e^{x^2} + C \qquad y = 2 + C e^{-x^2}
```

The start gives $`C = 3`$.

## Two parts

Look at $`y = x - 1 + C e^{-x}`$ once more. The part $`x - 1`$ is one solution of $`y' + y = x`$. The part $`C e^{-x}`$ has all the solutions of $`y' + y = 0`$, with 0 on the right.

> **All solutions = one solution + all solutions with 0 on the right side.**

That's true for every linear equation, and you'll need it again soon. You can see it in the picture: far to the right, $`C e^{-x}`$ is gone, and all solutions follow $`x - 1`$.

```graph
alt: Five solutions of y' + y = x. They start at different heights, and all of them come closer and closer to the dashed line y = x - 1.
title: The start is soon forgotten
x: -1..6
y: -4..5
xstep: 1
ystep: 1
y = x - 1 + 4e^(-x)
y = x - 1 + 2e^(-x)
y = x - 1 - e^(-x)
y = x - 1 - 3e^(-x)
dashed curve (t, t - 1) for t in -1..6
```

> [!PITFALL]
> The number in front of $`y'`$ has to be 1 before you read off $`p`$. $`x y' + 2y = x`$ first becomes $`y' + \frac{2}{x} y = 1`$, so $`m = e^{2 \ln x} = x^2`$.

> [!TIP]
> [`y' + y = x`](/math#y%27%20%2B%20y%20%3D%20x) and [`x*y' + 2y = x`](/math#x%2Ay%27%20%2B%202y%20%3D%20x) show the factor and each step.

## Practice

1. What's the integrating factor for $`y' + 3y = x`$?
2. What's the integrating factor for $`y' + \dfrac{4}{x} y = 1`$ with $`x > 0`$?
3. Solve $`y' + 2y = 6`$.
4. Solve $`y' + y = e^{-x}`$.
5. Solve $`y' + \dfrac{1}{x} y = 3x`$ with $`y(1) = 2`$.
6. Solve $`y' - y = e^{2x}`$ with $`y(0) = 0`$.
7. Solve $`x y' + 2y = x`$.
8. Solve $`y' + y \cos x = \cos x`$.

:::solution Answers
1. $`e^{3x}`$
2. $`x^4`$
3. $`y = 3 + C e^{-2x}`$
4. $`y = x e^{-x} + C e^{-x}`$
5. $`y = x^2 + \dfrac{1}{x}`$
6. $`y = e^{2x} - e^x`$
7. $`y = \dfrac{x}{3} + \dfrac{C}{x^2}`$
8. $`y = 1 + C e^{-\sin x}`$
:::

## Self-check

> [!CHECK]
> - What does a linear equation look like?
> - What does the factor do to the left side?
> - Which two parts does every solution have?

## Checkpoint

These equations are made for tanks, rivers and electric circuits: [CA85](/tracks/calculus/ca85-tanks-and-circuits).
