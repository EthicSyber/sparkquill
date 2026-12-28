---
title: "MV11: Any direction you like"
group: "Unit 1: Surfaces and slopes"
summary: The slope toward any point of the compass is one dot product away.
---
## What you'll learn

- how to find the slope in any direction
- why the direction needs the length 1
- how the slope depends on the angle to the gradient

## The way to the cabin

The cabin isn't in the east and not in the north, and not on the steepest way either. It's 3 kilometers east and 4 north. How steep is the way toward it?

From the last lesson, you know what a small step does: $`df = \nabla f \cdot (dx, dy)`$. The slope is the change **per unit of way**. So take a step of the length 1 in this direction. Call it $`\vec{u}`$:

```math
D_{\vec{u}} f = \nabla f \cdot \vec{u}
```

> **The slope in a direction is the gradient times an arrow of length 1 in this direction.**

It's called the **directional derivative**. $`f_x`$ is the special case with $`\vec{u} = (1, 0)`$, and $`f_y`$ the one with $`\vec{u} = (0, 1)`$.

## Step by step

*How steep is $`f = x^2 + xy`$ at $`(1, 2)`$ in the direction $`(3, 4)`$?*

1. The gradient: $`(2x + y, x)`$, so $`(4, 1)`$ at this point.
2. The direction has the length $`\sqrt{9 + 16} = 5`$. Divide by it: $`\vec{u} = (0.6, 0.8)`$.
3. The dot product:

```math
4 \cdot 0.6 + 1 \cdot 0.8 = 3.2
```

For each meter in this direction, you climb 3.2 meters. (That's more of a wall than a path.)

> [!PITFALL]
> Don't forget step 2. With $`(3, 4)`$ itself, you'd get 16, and with $`(6, 8)`$, you'd get 32. But the way to the cabin doesn't get steeper because the cabin is further away.

## All around the compass

If $`\varphi`$ is the angle between your direction and the gradient, then the dot product is

```math
D_{\vec{u}} f = |\nabla f| \cos\varphi
```

Turn the arrow with the slider, and watch the slope. Where is it largest, where is it 0, and where is it most negative?

```graph
alt: The slope of a surface in every direction, as a point at this distance from the middle. An arrow of length 1 can be turned with a slider. The gradient (1.5, 1) is the longest way, and the slope in the chosen direction is shown.
size: equal
x: -2..2
y: -1.6..1.6
slider u = 0 (0..360 step 5)
vector (0, 0) (1.5, 1) "gradient"
vector (0, 0) (cos(u*pi/180), sin(u*pi/180)) "way"
circle (0, 0) 1
show "slope" = 1.5cos(u*pi/180) + sin(u*pi/180)
```

- $`\varphi = 0°`$: the full slope, straight up.
- $`\varphi = 60°`$: half of it. That's how trails wind up a mountain. They go across the slope, so it's a longer way, but a gentle one.
- $`\varphi = 90°`$: no slope at all.
- $`\varphi = 180°`$: straight down.

So two numbers, $`f_x`$ and $`f_y`$, know the slope in **every** direction. That's only true for smooth surfaces, and now you know why [MV9](/tracks/multivariable-calculus/mv09-smooth-enough) made such a fuss about it.

> [!TIP]
> `slopeto(x^2 + x*y, (1, 2), (3, 4))` ([try it](/math#slopeto%28x%5E2%20%2B%20x%2Ay%2C%20%281%2C%202%29%2C%20%283%2C%204%29%29)) makes the arrow 1 long for you.

## Practice

Let $`f = x^2 + y^2`$ in problems 1 to 3. How steep is it at $`(1, 2)`$ in this direction?

1. $`(1, 0)`$
2. $`(3, 4)`$
3. $`(-3, -4)`$

Let $`f = xy`$ in problems 4 and 5. How steep is it at $`(2, 3)`$ in this direction?

4. $`(1, 1)`$
5. $`(2, -3)`$
6. The gradient is $`(5, 12)`$. What's the largest slope there is?
7. The gradient has the length 10. How steep is it in a direction that's 60° away from it?
8. $`f = 3x + 4y`$. How steep is it in the direction $`(-4, 3)`$?
9. $`f = xyz`$. How steep is it at $`(1, 1, 1)`$ in the direction $`(1, 2, 2)`$?

:::solution Answers
1. $`2`$. That's just $`f_x`$.
2. $`4.4`$. $`2 \cdot 0.6 + 4 \cdot 0.8`$
3. $`-4.4`$. The opposite way goes down as steeply.
4. $`\frac{5}{\sqrt{2}}`$. The gradient is $`(3, 2)`$, and $`\vec{u} = \left(\frac{1}{\sqrt{2}}, \frac{1}{\sqrt{2}}\right)`$.
5. $`0`$. $`3 \cdot 2 - 2 \cdot 3`$, so this direction is level.
6. $`13`$. The length of the gradient.
7. $`5`$. $`10 \cdot \cos 60°`$
8. $`0`$. The direction is perpendicular to $`(3, 4)`$.
9. $`\frac{5}{3}`$. The gradient is $`(1, 1, 1)`$, and the direction has the length 3.
:::

## Self-check

> [!CHECK]
> - Why do you divide the direction by its length?
> - In which directions is the slope 0?
> - Which two directions give you $`f_x`$ and $`f_y`$?

## Checkpoint

Perpendicular to the gradient, the ground is level. And you know the curves on which the ground is level! [MV12](/tracks/multivariable-calculus/mv12-square-on-the-level-curve)
