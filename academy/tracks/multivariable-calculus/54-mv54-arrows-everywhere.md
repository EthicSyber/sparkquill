---
title: "MV54: Arrows everywhere"
group: "Unit 4: Curves and vector fields"
summary: Wind, currents, gravity: at each point, there's a direction and a strength.
---
## What you'll learn

- what a vector field is
- how to read a field from its formula, and the other way around
- which way a leaf floats

## One arrow for each point

Look at a wind map. At each place, the wind has a direction and a strength, so there's an arrow. A function that gives an arrow for each point is a **vector field**:

```math
\vec{F}(x, y) = (P(x, y), Q(x, y))
```

$`P`$ says how far the arrow goes to the right, and $`Q`$ how far it goes up. To draw it, pick a few points, put them in, and start each arrow **at its point**.

```graph
alt: A field of arrows that turn around the origin counterclockwise. Further out, they're longer.
title: A whirl: (-y, x)
x: -3..3
y: -2.4..2.4
size: equal
arrows (-y, x)
```

At $`(2, 0)`$, this field has the arrow $`(0, 2)`$: straight up. At $`(0, 2)`$, it's $`(-2, 0)`$: to the left. Each arrow is at a right angle to the way from the middle, because $`(x, y) \cdot (-y, x) = 0`$. So it's a whirl.

```graph
alt: A field of arrows that all point away from the origin. Further out, they're longer.
title: A spring: (x, y)
x: -3..3
y: -2.4..2.4
size: equal
arrows (x, y)
```

Here, the arrow is the point itself, and everything flows away from the middle.

```graph
alt: A field of arrows that all lie flat. Above the x-axis they point to the right, below it to the left, and further away from the axis they're longer.
title: Layers: (y, 0)
x: -3..3
y: -2.4..2.4
size: equal
arrows (y, 0)
```

And here, layers slide over each other, like a pack of cards that you push at the top.

## Fields you know already

- **Gravity** pulls everything to the middle of the Earth, more weakly the further away you are.
- **Every gradient** is a field. $`\nabla f`$ points uphill at each place ([MV10](/tracks/multivariable-calculus/mv10-the-arrow-uphill)), and crosses the level curves at right angles.
- **Slope fields** ([CA77](/tracks/calculus/ca77-a-field-full-of-slopes)) are fields, too: $`y' = g(x, y)`$ belongs to the arrows $`(1, g)`$.

In space, there are three parts, and each one can use $`x`$, $`y`$ and $`z`$.

## Follow the arrows

Put a leaf into the water. At each moment, its velocity is the arrow at its place: $`x' = P`$ and $`y' = Q`$. Its path is called a **flow line**.

```graph
alt: The field (x, -y) with a movable leaf. The leaf runs along a curve on which x times y stays the same: it comes from above and leaves to the side.
title: Drag the leaf
x: -4..4
y: -3..3
size: equal
drag P = (0.5, 2.5)
arrows (x, -y)
curve (P_x*e^t, P_y*e^(-t)) for t in -3..3
```

For $`(x, -y)`$, the equations are $`x' = x`$ and $`y' = -y`$. So $`x`$ grows like $`e^t`$ and $`y`$ shrinks like $`e^{-t}`$ ([CA80](/tracks/calculus/ca80-growing-like-itself)). Their product stays the same: the leaf runs along a hyperbola.

> [!PITFALL]
> The arrows in a drawing are usually much shorter than the real ones, or they'd cover each other. Compare them with each other, not with the axes.

> [!TIP]
> In a graph, `arrows (-y, x)` draws a field. `drift((-y, x), (1, 0), 0.1, 10)` ([try it](/math#drift%28%28-y%2C%20x%29%2C%20%281%2C%200%29%2C%200.1%2C%2010%29)) follows a leaf in small steps.

## Practice

1. $`\vec{F} = (-y, x)`$. Which arrow is at $`(3, 1)`$?
2. How long is the arrow of this field at $`(3, 4)`$?
3. $`\vec{F} = (y, 0)`$. Which arrow is at $`(5, -2)`$?
4. Which field points to the origin at each place, $`(-x, -y)`$ or $`(y, x)`$?
5. What's the gradient field of $`f = x^2 y`$?
6. Where does the field $`(x + 2, y - 1)`$ stand still?
7. $`\vec{F} = (xy, z, x)`$. Which arrow is at $`(1, 2, 3)`$?
8. A leaf starts at $`(1, 0)`$ in the whirl $`(-y, x)`$. Where is it at the time $`t`$?
9. A leaf starts at $`(2, 3)`$ in the field $`(x, -y)`$. How large is $`xy`$ later on?

:::solution Answers
1. $`(-1, 3)`$
2. $`5`$. $`\sqrt{4^2 + 3^2}`$
3. $`(-2, 0)`$. Below the axis, it flows to the left.
4. $`(-x, -y)`$. It's the way back from the point.
5. $`(2xy, x^2)`$
6. $`(-2, 1)`$. Both parts have to be 0.
7. $`(2, 3, 1)`$
8. $`(\cos t, \sin t)`$. Its velocity is $`(-\sin t, \cos t)`$, and that's $`(-y, x)`$.
9. $`6`$. The product never changes.
:::

## Self-check

> [!CHECK]
> - What do $`P`$ and $`Q`$ tell you about an arrow?
> - How do you see from a formula that a field is a whirl?
> - What is a flow line?

## Checkpoint

You have a path, and you have a wind. How much does the wind help you on the way? [MV55](/tracks/multivariable-calculus/mv55-tailwind-and-headwind).
