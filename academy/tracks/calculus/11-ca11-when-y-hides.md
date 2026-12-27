---
title: "CA11: When y hides"
group: "Unit 1: Derivatives"
summary: A circle isn't a function, but it has a slope at every point. You don't even need to solve for y.
---
## What you'll learn

- how to find a slope without solving for y
- why every y brings a factor y'
- how to find tangents to circles and stranger curves

## A circle has slopes

Take the circle $`x^2 + y^2 = 25`$. *How steep is it at $`(3, 4)`$?* You could solve for $`y`$ and get a root. But there's a better way. Leave the equation as it is, and take the derivative of both sides.

- $`x^2`$ gives $`2x`$, as always.
- $`y^2`$ is different. $`y`$ changes when you move along the curve, so it's a function of $`x`$, hidden inside the square. The chain rule gives $`2y \cdot y'`$.
- $`25`$ gives 0.

```math
2x + 2y \cdot y' = 0
```

Solve for $`y'`$:

```math
y' = -\frac{x}{y}
```

At $`(3, 4)`$ the slope is $`-\frac{3}{4}`$. This is called **implicit differentiation**.

```graph
alt: A circle with the radius 5 and its tangent at a point that moves around it with a slider. The radius to the point is dashed, and it always meets the tangent at a right angle.
title: The slope of a circle is -x/y
size: equal
x: -8..8
y: -7..7
slider w = 53 (5..175 step 1)
circle (0, 0) 5
dashed segment (0, 0) (5cos(w°), 5sin(w°))
line (5cos(w°), 5sin(w°)) (5cos(w°) - sin(w°), 5sin(w°) + cos(w°))
point (5cos(w°), 5sin(w°))
show "x" = 5cos(w°)
show "y" = 5sin(w°)
show "slope -x/y" = -cos(w°)/sin(w°)
```

It fits with geometry: the radius to $`(x, y)`$ has the slope $`\frac{y}{x}`$, and the tangent is perpendicular to it ([GE45](/tracks/geometry/ge45-tangents)).

## The recipe

1. Take the derivative of both sides. **Every $`y`$ brings a factor $`y'`$.**
2. Bring all terms with $`y'`$ to one side.
3. Take out $`y'`$ and divide.

*Example:* $`x^3 + y^3 = 6xy`$. On the right there's a product of $`x`$ and $`y`$, so it needs the product rule:

```math
\begin{aligned}
3x^2 + 3y^2 y' &= 6y + 6x y' \\
(3y^2 - 6x) y' &= 6y - 3x^2 \\
y' &= \frac{2y - x^2}{y^2 - 2x}
\end{aligned}
```

At $`(3, 3)`$, that's $`\frac{6 - 9}{9 - 6} = -1`$. Nobody would like to solve this equation for $`y`$.

## A slope with two letters

It's normal that the result has $`x`$ **and** $`y`$ in it. A circle has two points above and below $`x = 3`$, with two different slopes. So you have to say which one you mean.

> [!PITFALL]
> $`xy`$ is a product of two things that change. Its derivative is $`y + x y'`$, not just $`y'`$.

> [!TIP]
> [`implicit(x^2 + y^2 = 25, (3, 4))`](/math#implicit%28x%5E2%20%2B%20y%5E2%20%3D%2025%2C%20%283%2C%204%29%29) shows the steps, and [`tangent(x^2 + y^2 = 25, (3, 4))`](/math#tangent%28x%5E2%20%2B%20y%5E2%20%3D%2025%2C%20%283%2C%204%29%29) gives you the line.

## Practice

1. $`x^2 + y^2 = 100`$. What's the slope at $`(6, 8)`$?
2. $`y^2 = 4x`$. What's $`y'`$?
3. $`xy = 12`$. What's $`y'`$?
4. $`xy = 12`$. What's the slope at $`(3, 4)`$?
5. $`x^2 + 4y^2 = 8`$. What's the slope at $`(2, 1)`$?
6. What's the derivative of $`y^3`$ with respect to $`x`$? Answer in words or with $`y`$ and $`y'`$.
7. $`x^2 + y^2 = 25`$. What's the tangent at $`(-3, 4)`$? Answer with an equation.
8. $`x^2 + xy + y^2 = 7`$. What's the slope at $`(1, 2)`$?

:::solution Answers
1. $`-\dfrac{3}{4}`$
2. $`\dfrac{2}{y}`$
3. $`-\dfrac{y}{x}`$
4. $`-\dfrac{4}{3}`$
5. $`-\dfrac{1}{2}`$
6. It's $`3y^2 \cdot y'`$.
7. $`y = \dfrac{3}{4}x + \dfrac{25}{4}`$
8. $`-\dfrac{4}{5}`$
:::

## Self-check

> [!CHECK]
> - Why does y² give a factor y', and x² doesn't give one?
> - What do you do with a product of x and y?
> - Why are there two letters in the answer?

## Checkpoint

With this trick you can find the slope of every inverse function: [CA12](/tracks/calculus/ca12-the-way-back-has-a-slope).
