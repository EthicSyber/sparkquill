---
title: "MV12: Square on the level curve"
group: "Unit 1: Surfaces and slopes"
summary: The gradient crosses every level curve at a right angle, and that gives you tangents for free.
---
## What you'll learn

- why the gradient is perpendicular to the level curve
- how to get tangents to curves without solving for $`y`$
- how to get tangent planes to spheres and other closed surfaces

## A right angle, always

Walk along a level curve. Your height doesn't change, so the slope in your direction is 0:

```math
\nabla f \cdot \vec{u} = 0
```

And a dot product is 0 when the arrows are perpendicular.

> **At each point, the gradient is perpendicular to the level curve through this point.**

You know it from maps: the steepest way up crosses the lines at right angles.

## Tangents for free

*Which line touches the ellipse $`x^2 + 4y^2 = 8`$ at $`(2, 1)`$?* You could solve for $`y`$, or use the slope from [CA11](/tracks/calculus/ca11-when-y-hides). Here's a third way. Read the ellipse as a **level curve** of $`f = x^2 + 4y^2`$, for the height 8.

- The gradient is $`(2x, 8y)`$, so $`(4, 8)`$ at this point.
- It's perpendicular to the curve, so it's perpendicular to the tangent, too.
- Its numbers go in front of $`x`$ and $`y`$: $`4x + 8y = c`$. The point gives $`c = 8 + 8 = 16`$.

```math
4x + 8y = 16
```

Divide by 4, and it's $`x + 2y = 4`$.

```graph
alt: The level curve x² + 4y² = 8 with the point (2, 1). The gradient there is an arrow that crosses the curve at a right angle, and the tangent x + 2y = 4 touches it.
size: equal
x: -3.5..4.5
y: -2.2..3.6
levels x^2 + 4y^2 at 8
vector (2, 1) (3, 3) "gradient"
dashed line (2, 1) (4, 0) "tangent"
point (2, 1)
```

(The arrow is drawn shorter here. Only its direction matters.)

It doesn't matter if the tangent is steep, level or upright. An upright line was always a special case for a slope. For the gradient, it's a line like every other.

## The same in space

A sphere isn't the graph of a function $`z = f(x, y)`$. Above each point, it has two heights. But it's a **level surface** of a function with three letters: $`F = x^2 + y^2 + z^2`$. The gradient is perpendicular to it, so it's the normal vector of the tangent plane.

*Which plane touches the sphere $`x^2 + y^2 + z^2 = 9`$ at $`(1, 2, 2)`$?* The gradient is $`(2x, 2y, 2z) = (2, 4, 4)`$. Shorter: $`(1, 2, 2)`$. So

```math
x + 2y + 2z = 1 + 4 + 4 = 9
```

> [!NOTE]
> On a sphere around the origin, the perpendicular arrow is the radius itself. It has to be: every radius meets the surface at a right angle.

Is a surface given as $`z = f(x, y)`$? Bring everything to one side: $`F = f(x, y) - z`$. Its gradient is $`(f_x, f_y, -1)`$, exactly the arrow from [MV7](/tracks/multivariable-calculus/mv07-a-plane-that-touches). So the new way covers the old one.

> [!PITFALL]
> Look at the number of letters. For the **curve** $`x^2 + 4y^2 = 8`$, the gradient has two numbers and lies in the plane. For the **surface** $`z = x^2 + 4y^2`$, the perpendicular arrow has three.

> [!TIP]
> `level(x^2 + 4y^2, (2, 1))` ([try it](/math#level%28x%5E2%20%2B%204y%5E2%2C%20%282%2C%201%29%29)) names the gradient on the curve, and `tangentplane(x^2 + y^2 + z^2 = 9, (1, 2, 2))` ([try it](/math#tangentplane%28x%5E2%20%2B%20y%5E2%20%2B%20z%5E2%20%3D%209%2C%20%281%2C%202%2C%202%29%29)) finds the plane.

## Practice

1. Which arrow is the gradient of $`x^2 + y^2`$ at the point $`(3, 4)`$ of the circle $`x^2 + y^2 = 25`$?
2. Which line touches this circle there? Write the equation as short as possible.
3. Which line touches $`xy = 6`$ at $`(2, 3)`$?
4. Which line touches $`x^2 - y^2 = 3`$ at $`(2, 1)`$?
5. How many degrees are between the gradient and the level curve?
6. The gradient is $`(2, 1)`$. In which directions does it stay level? Write one arrow.
7. Which plane touches $`x^2 + y^2 + z^2 = 14`$ at $`(1, 2, 3)`$?
8. Which plane touches $`xyz = 6`$ at $`(1, 2, 3)`$?
9. Which plane touches the cone $`x^2 + y^2 - z^2 = 0`$ at $`(3, 4, 5)`$?

:::solution Answers
1. $`(6, 8)`$
2. $`3x + 4y = 25`$. Half of the gradient is enough.
3. $`3x + 2y = 12`$. The gradient is $`(y, x) = (3, 2)`$.
4. $`2x - y = 3`$. The gradient is $`(4, -2)`$, so $`(2, -1)`$ is enough.
5. $`90`$
6. $`(-1, 2)`$. The opposite one, $`(1, -2)`$, is right, too.
7. $`x + 2y + 3z = 14`$. The normal vector is the radius.
8. $`6x + 3y + 2z = 18`$. The gradient is $`(yz, xz, xy)`$.
9. $`3x + 4y - 5z = 0`$. The gradient is $`(6, 8, -10)`$.
:::

## Self-check

> [!CHECK]
> - Why is the gradient perpendicular to the level curve?
> - How do you get the tangent of a curve from it?
> - How do you find a tangent plane if you can't solve for $`z`$?

## Checkpoint

So far, you stood still and looked around. Now start walking: how fast does the height change while you follow a path? [MV13](/tracks/multivariable-calculus/mv13-every-way-counts)
