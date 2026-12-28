---
title: "MV10: The arrow uphill"
group: "Unit 1: Surfaces and slopes"
summary: Put the two slopes into one arrow, and it shows you the steepest way up.
---
## What you'll learn

- what the gradient is
- what its direction and its length tell you
- why nature so often goes against it

## Two slopes, one arrow

Fog on the mountain. You can't see a thing, but you can feel the ground: toward the east, it goes up by 2 meters per meter, and toward the north by 1. Which way is up?

Go more to the east than to the north, exactly in the proportion of the slopes: along the arrow $`(2, 1)`$. This arrow has a name:

```math
\nabla f = (f_x, f_y)
```

It's the **gradient** of $`f`$, and the sign is read "nabla" or "del". For $`f = x^2 + 2y^2`$, it's $`\nabla f = (2x, 4y)`$. At $`(1, 1)`$, that's $`(2, 4)`$.

> **The gradient points in the direction in which the function grows fastest. Its length is the slope in that direction.**

```graph
alt: Level curves of x² + 2y² with an arrow at each place. The arrows cross the curves at right angles, point outward, and get longer where the curves are close.
x: -3..3
y: -2..2
levels x^2 + 2y^2 at 0.5, 1.5, 3, 5
arrows (2x, 4y)
```

Each point has its own arrow. They all lie flat on the map, and they show where you'd have to walk to climb as fast as possible. Where the level curves are close together, the arrows are long. That fits: it's steep there.

## Why it's the steepest way

Take a small step $`(dx, dy)`$. From [MV8](/tracks/multivariable-calculus/mv08-good-enough-nearby), you know how much the height changes:

```math
df = f_x \, dx + f_y \, dy = \nabla f \cdot (dx, dy)
```

That's a **dot product**. If all your steps are equally long, this product is largest when both arrows point in the same direction ([LA13](/tracks/linear-algebra/la13-never-more-than)). So step along $`\nabla f`$. Then it's the length of the gradient times the length of the step, and the slope is

```math
|\nabla f| = \sqrt{f_x^2 + f_y^2}
```

With 2 and 1 in the fog, it's $`\sqrt{5} \approx 2.24`$: steeper than either of the two slopes alone.

## Up, down, level

One arrow tells you three things:

- $`\nabla f`$ is the steepest way **up**
- $`-\nabla f`$ is the steepest way **down**. That's the way water flows.
- Perpendicular to it, it stays **level** at first.

And if $`\nabla f = (0, 0)`$, there's no steepest way at all. The ground is level there, and that can be a peak, the bottom of a valley or a pass. Unit 2 is about these places.

## Nature follows it

Heat flows from warm to cold, exactly along $`-\nabla T`$. Smoke drifts from where there's a lot of it to where there's little. Air is pushed from high to low pressure. And a computer that learns goes down the gradient of its mistakes, step by step. That's how large language models get trained, with billions of letters instead of two.

> [!PITFALL]
> The gradient isn't an arrow that points up into the air. It lies on the map. For a function of two letters, it has two numbers, and for three letters, it has three.

> [!TIP]
> `gradient(x^2 + 2y^2, (1, 1))` ([try it](/math#gradient%28x%5E2%20%2B%202y%5E2%2C%20%281%2C%201%29%29)) puts the point in. `steepest(x^2 + 2y^2, (1, 1))` ([try it](/math#steepest%28x%5E2%20%2B%202y%5E2%2C%20%281%2C%201%29%29)) lists the ways up, down and level.

## Practice

1. What's $`\nabla f`$ for $`f = x^2 + y^2`$ at $`(1, 2)`$?
2. What's $`\nabla f`$ for $`f = xy`$ at $`(3, 5)`$?
3. What's $`\nabla f`$ for $`f = x^2 y`$ at $`(1, -1)`$?
4. $`f = 3x + 4y`$. How large is the steepest slope?
5. $`f = 2x^2 + y^2`$. How large is the steepest slope at $`(1, 2)`$?
6. In which direction does water flow on $`z = x^2 + y^2`$, seen from $`(1, 2)`$? Write the arrow.
7. At which point is the gradient of $`x^2 + y^2 - 4x`$ zero?
8. The temperature is $`T = 100 - x^2 - 2y^2`$. A bug at $`(3, 2)`$ is cold. In which direction should it walk?
9. $`f = xyz`$. What's $`\nabla f`$ at $`(1, 2, 3)`$?

:::solution Answers
1. $`(2, 4)`$
2. $`(5, 3)`$. The slope along $`x`$ is $`y`$.
3. $`(-2, 1)`$. $`(2xy, x^2)`$
4. $`5`$. The length of $`(3, 4)`$, and it's the same everywhere.
5. $`4\sqrt{2}`$. The length of $`(4, 4)`$
6. $`(-2, -4)`$. Against the gradient.
7. $`(2, 0)`$. $`2x - 4 = 0`$ and $`2y = 0`$
8. $`(-6, -8)`$. That's the gradient at this point.
9. $`(6, 3, 2)`$. $`(yz, xz, xy)`$
:::

## Self-check

> [!CHECK]
> - What are the parts of the gradient?
> - What does its length tell you?
> - Where does water flow, and why?

## Checkpoint

You know the steepest way. But maybe you don't want to go there. How steep is it in the direction of the cabin? [MV11](/tracks/multivariable-calculus/mv11-any-direction-you-like)
