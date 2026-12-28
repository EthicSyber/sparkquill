---
title: "MV14: Tied together"
group: "Unit 1: Surfaces and slopes"
summary: An equation ties three letters together. Its slopes come without solving for anything.
---
## What you'll learn

- how to find the slope of $`z`$ from an equation
- why there's a minus sign in the formula
- a strange product that's always $`-1`$

## No formula for z

On the sphere $`x^2 + y^2 + z^2 = 9`$, the height $`z`$ depends on $`x`$ and $`y`$. You could solve for $`z`$, and you'd get two roots, one for the upper and one for the lower half. For other equations, such as $`z^3 + xz = 2`$, you'd rather not try.

You don't have to. Bring everything to one side, and call it $`F`$:

```math
F(x, y, z) = x^2 + y^2 + z^2 - 9 = 0
```

As long as you stay on the surface, $`F`$ stays 0. So its change is 0 as well. Take a step $`dx`$, and let $`y`$ stand still:

```math
F_x \, dx + F_z \, dz = 0
```

If $`x`$ pushes $`F`$ away from 0, $`z`$ has to push it back. Solve for the slope:

```math
\frac{\partial z}{\partial x} = -\frac{F_x}{F_z}
```

> **Divide the slope for the letter that moves by the slope for the letter that follows, and turn the sign around.**

For the sphere, that's $`-\frac{2x}{2z} = -\frac{x}{z}`$. At the point $`(1, 2, 2)`$, it's $`-\frac{1}{2}`$. One step to the right on the upper half of the sphere, and it goes down.

## It works for curves

With only $`x`$ and $`y`$, you know this from [CA11](/tracks/calculus/ca11-when-y-hides). For $`x^2 + y^2 = 25`$:

```math
\frac{dy}{dx} = -\frac{F_x}{F_y} = -\frac{2x}{2y} = -\frac{x}{y}
```

There, you took the derivative of both sides and solved for $`y'`$. Now you only need two partial derivatives and one fraction.

## Where it breaks down

At the equator of the sphere, $`z = 0`$, and you'd divide by 0. The surface goes straight up there. That's the only thing that can go wrong:

> [!NOTE]
> If $`F_z \ne 0`$ at a point, the equation makes $`z`$ a smooth function of the other letters close to this point, even if nobody can write it down. That's the **implicit function theorem**.

## Three letters that hold each other

For a certain amount of gas, the pressure, the volume and the temperature are tied together: $`pV = 8T`$. Each of them depends on the two others. So you can ask for three slopes:

- $`p = \frac{8T}{V}`$. If only the volume changes, $`\frac{\partial p}{\partial V} = -\frac{8T}{V^2}`$.
- $`V = \frac{8T}{p}`$. If only the temperature changes, $`\frac{\partial V}{\partial T} = \frac{8}{p}`$.
- $`T = \frac{pV}{8}`$. If only the pressure changes, $`\frac{\partial T}{\partial p} = \frac{V}{8}`$.

Multiply all three:

```math
-\frac{8T}{V^2} \cdot \frac{8}{p} \cdot \frac{V}{8} = -\frac{8T}{pV} = -1
```

If you could cancel $`\partial p`$, $`\partial V`$ and $`\partial T`$ like normal fractions, it would be $`+1`$.

> [!PITFALL]
> $`\frac{\partial z}{\partial x}`$ isn't a fraction. The $`\partial z`$ in one of them has nothing to do with the $`\partial z`$ in another one, because something else is standing still each time. With $`dy`$ and $`dx`$, canceling works. With $`\partial`$, it doesn't.

> [!TIP]
> `partial(x^2 + y^2 + z^2 = 9, x)` ([try it](/math#partial%28x%5E2%20%2B%20y%5E2%20%2B%20z%5E2%20%3D%209%2C%20x%29)) finds the slope of $`z`$ from an equation. For curves, `implicit(x^2 + y^2 = 25, (3, 4))` ([try it](/math#implicit%28x%5E2%20%2B%20y%5E2%20%3D%2025%2C%20%283%2C%204%29%29)) does the same.

## Practice

Let $`x^2 + y^2 + z^2 = 9`$ in problems 1 and 2.

1. What's $`\frac{\partial z}{\partial y}`$, with letters?
2. How large is it at $`(1, 2, 2)`$?
3. How steep is the curve $`x^2 + xy + y^2 = 7`$ at $`(1, 2)`$?
4. $`xyz = 6`$. What's $`\frac{\partial z}{\partial x}`$ at $`(1, 2, 3)`$?
5. $`z^3 + xz = 2`$. What's $`\frac{\partial z}{\partial x}`$ at $`x = 1`$, $`z = 1`$?
6. $`x + 2y + 4z = 12`$. What's $`\frac{\partial z}{\partial y}`$?
7. For which value of $`z`$ does the formula for the sphere break down?
8. $`pV = 8T`$. What's $`\frac{\partial p}{\partial T}`$ if the volume stays at 2?
9. What's $`\frac{\partial p}{\partial V} \cdot \frac{\partial V}{\partial T} \cdot \frac{\partial T}{\partial p}`$ for any gas?

:::solution Answers
1. $`-\frac{y}{z}`$
2. $`-1`$
3. $`-\frac{4}{5}`$. $`F_x = 2x + y = 4`$ and $`F_y = x + 2y = 5`$
4. $`-3`$. $`-\frac{yz}{xy} = -\frac{z}{x}`$
5. $`-\frac{1}{4}`$. $`F_x = z = 1`$ and $`F_z = 3z^2 + x = 4`$
6. $`-\frac{1}{2}`$. $`-\frac{2}{4}`$
7. $`0`$. That's the equator.
8. $`4`$. $`p = \frac{8T}{2} = 4T`$
9. $`-1`$. Not $`+1`$!
:::

## Self-check

> [!CHECK]
> - Where does the minus sign come from?
> - When does the formula not work?
> - Why can't you cancel round letters $`\partial`$?

## Checkpoint

That's every tool of this unit. In the last lesson, you take all of them up a mountain: [MV15](/tracks/multivariable-calculus/mv15-a-walk-on-the-mountain).
