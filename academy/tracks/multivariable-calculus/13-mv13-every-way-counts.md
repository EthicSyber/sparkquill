---
title: "MV13: Every way counts"
group: "Unit 1: Surfaces and slopes"
summary: The chain rule for several letters: multiply along each way, and add the ways.
---
## What you'll learn

- how fast a value changes while you walk
- how to draw the chain rule as a tree
- what to do if there's more than one letter at the end

## A walk

You walk across a hill, and your position changes with the time: $`x(t)`$ and $`y(t)`$. The height is $`z = f(x, y)`$, so it changes with the time, too. How fast?

In a short moment $`dt`$, you go $`dx = x'(t) \, dt`$ to the east and $`dy = y'(t) \, dt`$ to the north. The height changes by $`f_x \, dx + f_y \, dy`$ ([MV8](/tracks/multivariable-calculus/mv08-good-enough-nearby)). Divide by $`dt`$:

```math
\frac{dz}{dt} = f_x \cdot \frac{dx}{dt} + f_y \cdot \frac{dy}{dt}
```

*The slopes are $`f_x = 3`$ and $`f_y = -2`$, and you walk with $`x' = 4`$ and $`y' = 5`$.* Then the height changes by $`3 \cdot 4 - 2 \cdot 5 = 2`$ per minute.

## Draw a tree

$`z`$ depends on $`x`$ and $`y`$, and both depend on $`t`$. So $`t`$ has two ways to reach $`z`$:

```graph
alt: A tree of letters: z at the top depends on x and y in the middle, and both of them depend on t at the bottom. Two ways lead from z down to t.
grid: none
x: -3..3
y: -2.4..2.6
segment (0, 2) (-1.6, 0)
segment (0, 2) (1.6, 0)
segment (-1.6, 0) (0, -2)
segment (1.6, 0) (0, -2)
text (0, 2.25) "z"
text (-1.95, 0) "x"
text (1.95, 0) "y"
text (0, -2.3) "t"
text (-1.35, 1.2) "3"
text (1.4, 1.2) "−2"
text (-1.3, -1.2) "4"
text (1.3, -1.2) "5"
```

> **Multiply along each way. Then add up all the ways.**

With one letter, there was only one way, and that was the chain rule from [CA7](/tracks/calculus/ca07-gears). Speeds multiply along the way. What's new is only that there are several ways, and each one brings its share.

## An example

Let $`z = x^2 y`$ with $`x = t^2`$ and $`y = t^3`$.

| Way | Upper part | Lower part | Product |
|---|---|---|---|
| over $`x`$ | $`2xy`$ | $`2t`$ | $`2xy \cdot 2t`$ |
| over $`y`$ | $`x^2`$ | $`3t^2`$ | $`x^2 \cdot 3t^2`$ |

Add them, and put in $`x = t^2`$ and $`y = t^3`$:

```math
2 \cdot t^2 \cdot t^3 \cdot 2t + t^4 \cdot 3t^2 = 4t^6 + 3t^6 = 7t^6
```

Check it: $`z = t^4 \cdot t^3 = t^7`$, and the derivative is $`7t^6`$. It fits. Here, putting in first would have been shorter. But often, you don't have a formula at all, only slopes that somebody has measured.

> [!NOTE]
> It's a dot product again: $`\frac{dz}{dt} = \nabla f \cdot \vec{v}`$, with your velocity $`\vec{v} = (x', y')`$. The product rule hides in there, too. For $`z = xy`$, you get $`y \cdot x' + x \cdot y'`$.

## More letters at the bottom

What if $`x`$ and $`y`$ depend on **two** letters, $`s`$ and $`t`$? Then there are two derivatives, one for each of them, and each has its own ways:

```math
\begin{aligned}
z_s &= f_x \cdot x_s + f_y \cdot y_s \\
z_t &= f_x \cdot x_t + f_y \cdot y_t
\end{aligned}
```

The best example are polar coordinates, $`x = r\cos\theta`$ and $`y = r\sin\theta`$. *How does $`f`$ change if you walk straight away from the origin?*

```math
f_r = f_x \cos\theta + f_y \sin\theta
```

That's the slope in the direction $`(\cos\theta, \sin\theta)`$, exactly as in [MV11](/tracks/multivariable-calculus/mv11-any-direction-you-like).

> [!PITFALL]
> $`f_x`$ and $`f_y`$ have $`x`$ and $`y`$ in them. Before you're done, put in where you are: $`x = t^2`$ and $`y = t^3`$. A result with $`x`$, $`y`$ and $`t`$ all mixed isn't finished yet.

> [!TIP]
> `chain(x^2*y, x = t^2, y = t^3)` ([try it](/math#chain%28x%5E2%2Ay%2C%20x%20%3D%20t%5E2%2C%20y%20%3D%20t%5E3%29)) goes along every way. It takes two letters at the bottom, too: `chain(x*y, x = s + t, y = s - t)` ([try it](/math#chain%28x%2Ay%2C%20x%20%3D%20s%20%2B%20t%2C%20y%20%3D%20s%20-%20t%29)).

## Practice

What's $`\frac{dz}{dt}`$ in problems 1 to 4?

1. $`z = xy`$ with $`x = t^2`$ and $`y = t^3`$
2. $`z = x^2 + y^2`$ with $`x = \cos t`$ and $`y = \sin t`$
3. $`z = x^2 + y`$ with $`x = 3t`$ and $`y = \ln t`$
4. $`f_x = 2`$, $`f_y = -1`$, $`x' = 3`$, $`y' = 4`$
5. A rectangle is 6 cm long and 4 cm wide. The length grows by 2 cm per minute, and the width shrinks by 1 cm per minute. How fast does the area change, in cm² per minute?

Let $`z = x^2 + y^2`$ with $`x = s + t`$ and $`y = s - t`$ in problems 6 and 7.

6. What's $`z_s`$, with only $`s`$ and $`t`$ in it?
7. What's $`z_t`$?
8. $`z`$ depends on $`x`$, $`y`$ and $`w`$, and all three depend on $`t`$. How many products do you add?
9. The gradient of the temperature is $`(0.5, -0.2)`$ degrees per km. A plane flies with $`(400, 300)`$ km per hour. By how many degrees per hour does the temperature outside change?

:::solution Answers
1. $`5t^4`$. $`t^3 \cdot 2t + t^2 \cdot 3t^2`$
2. $`0`$. You walk along a circle, and that's a level curve.
3. $`18t + \frac{1}{t}`$. $`2 \cdot 3t \cdot 3 + 1 \cdot \frac{1}{t}`$
4. $`2`$. $`6 - 4`$
5. $`2`$. $`4 \cdot 2 + 6 \cdot (-1)`$
6. $`4s`$. $`2(s + t) + 2(s - t)`$
7. $`4t`$. $`2(s + t) - 2(s - t)`$
8. $`3`$. One for each way.
9. $`140`$. $`200 - 60`$
:::

## Self-check

> [!CHECK]
> - What do you multiply, and what do you add?
> - How do you see the number of products in the tree?
> - What does the rule have to do with the gradient?

## Checkpoint

Sometimes nobody tells you what $`z`$ is. You only get an equation in which all the letters are tied together. The chain rule can deal with that, too: [MV14](/tracks/multivariable-calculus/mv14-tied-together).
