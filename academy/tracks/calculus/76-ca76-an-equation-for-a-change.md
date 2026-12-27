---
title: "CA76: An equation for a change"
group: "Unit 6: Differential equations"
summary: Sometimes you don't know a quantity, only how it changes. That's enough to find it.
---
## What you'll learn

- what a differential equation is
- how to check whether a function solves one
- why there are always many solutions, and how a start picks one

## You know the change, not the thing

Nobody can look up how many bacteria there will be tomorrow. But you know how they multiply: the more there are, the faster it goes. As an equation:

```math
y' = 2y
```

The unknown here isn't a number. It's a **function** $`y`$ of $`x`$. An equation with a derivative of an unknown function is called a **differential equation**.

> **A solution is a function that makes the equation true for every $`x`$.**

You've solved some of them already. $`y' = 2x`$ asks for an antiderivative, so $`y = x^2 + C`$. The new part is that $`y`$ itself can stand on the right side. Then you can't just integrate, because you don't know yet what.

## Checking is easy

You don't need a method to test a solution. Take its derivatives and put them in.

*Does $`y = e^{2x}`$ solve $`y' = 2y`$?* The left side is $`y' = 2e^{2x}`$. The right side is $`2y = 2e^{2x}`$. They're the same, so yes.

*Does $`y = \frac{5}{x}`$ solve $`x y' + y = 0`$?*

```math
x \cdot \left(-\frac{5}{x^2}\right) + \frac{5}{x} = -\frac{5}{x} + \frac{5}{x} = 0
```

Yes. And you can see that the 5 doesn't matter. Any other number works, too.

## One equation, many functions

All the functions $`y = C e^{2x}`$ solve $`y' = 2y`$. That's the **general solution**. To pick one, you need a **start**: a value at one place. With $`y(0) = 3`$ you get $`C = 3`$, so $`y = 3e^{2x}`$.

```graph
alt: Many short strokes show the slopes of y' = 2y. Through every point runs exactly one solution. A movable point on the y-axis picks the curve through it.
title: Drag the point to pick another solution
x: -1.5..1.5
y: -4..4
xstep: 1
ystep: 1
drag A = (0, 1)
slopes 2y
follow 2y from (0, 2)
follow 2y from (0, -1)
follow 2y from A
```

It makes sense: how something changes tells you nothing about how much there was at the start.

## Order

The **order** is the highest derivative in the equation. $`y' = 2y`$ has the order 1. Newton's law has the order 2, because a force changes the velocity, and the velocity is a derivative already: $`m y'' = F`$. For the order 2 you need two facts to start with, such as the place and the velocity.

> [!PITFALL]
> Put the function in on **both** sides, everywhere $`y`$ stands. $`y = x^2`$ doesn't solve $`y' = 2y`$: the left side is $`2x`$, and the right side is $`2x^2`$.

> [!TIP]
> [`issolution(y = 5/x, x*y' + y = 0)`](/math#issolution%28y%20%3D%205%2Fx%2C%20x%2Ay%27%20%2B%20y%20%3D%200%29) puts a function in for you, and [`y' = 2y, y(0) = 3`](/math#y%27%20%3D%202y%2C%20y%280%29%20%3D%203) solves the equation. You can also type $`y'`$ as `dy/dx`.

## Practice

1. Does $`y = x^3`$ solve $`x y' = 3y`$?
2. Does $`y = \sin x`$ solve $`y'' + y = 0`$?
3. Does $`y = e^{-x}`$ solve $`y' = y`$?
4. Does $`y = \dfrac{1}{x}`$ solve $`y' = -y^2`$?
5. Solve $`y' = 6x^2`$ with $`y(0) = 1`$.
6. All solutions of $`y' = 3y`$ are $`y = C e^{3x}`$. Which one has $`y(0) = 5`$?
7. For which $`r`$ does $`y = e^{rx}`$ solve $`y' = -4y`$?
8. What's the order of $`y'' + 3y' = x`$?
9. "The mold grows as fast as twice its size." Write that as an equation for $`y`$.

:::solution Answers
1. Yes. Both sides are $`3x^3`$.
2. Yes. $`y''`$ is $`-\sin x`$.
3. No. The left side is $`-e^{-x}`$.
4. Yes. Both sides are $`-\frac{1}{x^2}`$.
5. $`y = 2x^3 + 1`$
6. $`y = 5e^{3x}`$
7. $`r = -4`$
8. 2
9. $`y' = 2y`$
:::

## Self-check

> [!CHECK]
> - What is the unknown in a differential equation?
> - How do you test a solution without solving anything?
> - Why isn't the equation alone enough to know $`y`$?

## Checkpoint

The strokes in the picture tell you nearly everything, before you've worked out a single formula: [CA77](/tracks/calculus/ca77-a-field-full-of-slopes).
