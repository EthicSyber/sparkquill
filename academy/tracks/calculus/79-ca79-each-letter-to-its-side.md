---
title: "CA79: Each letter to its side"
group: "Unit 6: Differential equations"
summary: If you can sort the letters, you can solve the equation with two integrals.
---
## What you'll learn

- how to separate the variables
- where the constant goes, and why only one
- how solutions get lost, and how some end early

## Sort, then integrate

*Solve $`y' = x y`$.* Write $`y'`$ as $`\frac{dy}{dx}`$. Then bring everything with $`y`$ to the left and everything with $`x`$ to the right:

```math
\frac{1}{y} \, dy = x \, dx
```

Put an integral sign in front of both sides:

```math
\int \frac{1}{y} \, dy = \int x \, dx \qquad \ln\left\vert y\right\vert = \frac{x^2}{2} + C
```

One constant is enough. A second one on the left could move to the right.

Now get $`y`$ alone. Take $`e`$ to the power of both sides:

```math
\left\vert y\right\vert = e^{x^2/2 + C} = e^C \cdot e^{x^2/2}
```

$`e^C`$ is just a number, and the sign of $`y`$ can go into it, too. Call the result $`C`$ again:

```math
y = C e^{x^2/2}
```

> **Separate the variables, integrate both sides, solve for $`y`$.**

Is it allowed to tear $`\frac{dy}{dx}`$ apart? It's substitution ([CA38](/tracks/calculus/ca38-gears-in-reverse)) in short form. $`\frac{y'}{y} = x`$ is what you integrate, and $`y' \, dx`$ is $`dy`$.

## With a start

*Solve $`y' = -\frac{x}{y}`$ with $`y(0) = 5`$.*

```math
\int y \, dy = \int -x \, dx \qquad \frac{y^2}{2} = -\frac{x^2}{2} + C \qquad x^2 + y^2 = 2C
```

These are circles! The start gives $`2C = 25`$. Of the two halves, only the upper one goes through $`(0, 5)`$:

```math
y = \sqrt{25 - x^2}
```

```graph
alt: The slope field of y' = -x/y. Every stroke is at a right angle to the line from the middle to its point. The solutions are half circles, and one goes through a movable point.
title: The solutions are half circles
x: -7..7
y: -5..5
size: equal
drag A = (0, 4)
slopes -x/y
follow -x/y from A
```

## Over before you know it

*Solve $`y' = y^2`$ with $`y(0) = 1`$.*

```math
\int \frac{1}{y^2} \, dy = \int 1 \, dx \qquad -\frac{1}{y} = x + C \qquad y = -\frac{1}{x + C}
```

The start gives $`C = -1`$, so $`y = \frac{1}{1 - x}`$. The equation looks harmless, but the solution shoots up to infinity at $`x = 1`$. It doesn't go on after that.

> [!PITFALL]
> When you divide by $`y`$, you lose the case $`y = 0`$. For $`y' = y^2`$, the function $`y = 0`$ is a solution, but no $`C`$ gives it. So look at where you'd divide by 0, and add what's missing.

> [!TIP]
> [`y' = x*y`](/math#y%27%20%3D%20x%2Ay) and [`y' = -x/y, y(0) = 5`](/math#y%27%20%3D%20-x%2Fy%2C%20y%280%29%20%3D%205) show each step.

## Practice

Find all solutions, or the one through the start.

1. $`y' = 3x^2 y`$
2. $`y' = \dfrac{x}{y}`$ with $`y(0) = 2`$
3. $`y' = e^{-y}`$ with $`y(0) = 0`$
4. $`y' = 2x(y - 1)`$
5. $`y' = \dfrac{1}{3y^2}`$ with $`y(0) = 2`$
6. $`y' = y \cos x`$ with $`y(0) = 4`$
7. $`y' = 1 + y^2`$ with $`y(0) = 0`$
8. $`y' = 2x y^2`$ with $`y(0) = \dfrac{1}{4}`$
9. Which solution do you lose in $`y' = x(y - 3)^2`$ when you divide?

:::solution Answers
1. $`y = C e^{x^3}`$
2. $`y = \sqrt{x^2 + 4}`$
3. $`y = \ln(x + 1)`$
4. $`y = 1 + C e^{x^2}`$
5. $`y = \sqrt[3]{x + 8}`$
6. $`y = 4 e^{\sin x}`$
7. $`y = \tan x`$
8. $`y = \dfrac{1}{4 - x^2}`$
9. $`y = 3`$
:::

## Self-check

> [!CHECK]
> - Which equations can you separate? Is $`y' = x + y`$ one of them?
> - Why does $`e^C`$ turn into a new $`C`$?
> - Which solutions disappear when you divide?

## Checkpoint

The most important equation of all is a separable one. It runs money, medicine and atoms: [CA80](/tracks/calculus/ca80-growing-like-itself).
