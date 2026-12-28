---
title: "MV15: A walk on the mountain"
group: "Unit 1: Surfaces and slopes"
summary: One hill, one camp, and every tool of this unit in action.
---
## What you'll learn

- how all the pictures of this unit belong together
- which tool answers which question
- what a computer does when it learns

## The hill

A hill has the height

```math
h(x, y) = 12 - x^2 - 2y^2
```

All numbers are in units of 100 meters. The camp is at $`(2, 1)`$.

```graph
alt: The hill h = 12 - x² - 2y² in space, with the camp above the point (2, 1) at the height 6.
slider a = 40 (0..360 step 5)
view: a, 25, 0.28
x: -4.6..4.6
y: -3.3..4.0
surface 12 - x^2 - 2y^2 for x in -3..3, y in -2..2
axes 4, 3.4, 14
point (2, 1, 6) "camp"
```

**How high is the camp?** Put it in: $`h(2, 1) = 12 - 4 - 2 = 6`$, so 600 meters.

**How steep is it toward the east, and toward the north?** The partial derivatives are $`h_x = -2x`$ and $`h_y = -4y`$. At the camp, both are $`-4`$. It goes down in both directions, and steeply.

**Which way is up?** The gradient is $`\nabla h = (-4, -4)`$, so go to the south-west. The slope there is $`|\nabla h| = \sqrt{32} \approx 5.66`$.

```graph
alt: A map of the hill h = 12 - x² - 2y² with level curves at 1, 4, 6, 8, 10 and 11. At the camp (2, 1), an arrow shows the steepest way up, toward the inside.
size: equal
x: -4..4
y: -2.8..2.8
levels 12 - x^2 - 2y^2 at 1, 4, 6, 8, 10, 11
vector (2, 1) (1.2, 0.2) "up"
point (2, 1) "camp"
point (0, 0)
```

**But the top is at $`(0, 0)`$!** Seen from $`(2, 1)`$, the top is in the direction $`(-2, -1)`$, and the gradient points in the direction $`(-1, -1)`$. That's no mistake. The gradient doesn't know where the top is. It only knows what's steepest **right here**.

**How steep is the straight way to the top?** Make $`(-2, -1)`$ 1 long, and take the dot product:

```math
(-4, -4) \cdot \frac{(-2, -1)}{\sqrt{5}} = \frac{12}{\sqrt{5}} \approx 5.37
```

It's a little gentler than the steepest way, as it has to be.

**Where can you walk without climbing?** Perpendicular to the gradient, so along $`(1, -1)`$ or $`(-1, 1)`$. The whole level way around the hill is the ellipse $`x^2 + 2y^2 = 6`$.

**How high is a place close by?** Use the tangent plane:

```math
\begin{aligned}
z &= 6 - 4(x - 2) - 4(y - 1) \\
&= 18 - 4x - 4y
\end{aligned}
```

At $`(1.9, 1.1)`$, it gives 6 again. The true height is 5.97.

**You walk with the velocity $`(-1, 0.5)`$. How fast do you climb?** Use the chain rule: $`-4 \cdot (-1) + (-4) \cdot 0.5 = 2`$. So 200 meters of height per hour, if the velocity is per hour.

## Which tool for which question?

| The question | The tool |
|---|---|
| What does the surface look like? | cuts and level curves |
| How steep is it along one axis? | a partial derivative |
| Which way is steepest, and how steep is it? | the gradient and its length |
| How steep is it in my direction? | the gradient times an arrow of length 1 |
| How high is it close by? | the tangent plane |
| How fast do I climb? | the chain rule |
| Which line or plane touches it? | the gradient is perpendicular to it |

## Downhill in the fog

Now turn the hill around and make it a valley. You're somewhere on the slope, in the fog, and you want to get to the bottom. What do you do? You feel for the steepest way down, take a small step, and feel again:

```math
(x, y) \;\to\; (x, y) - s \cdot \nabla f
```

The number $`s`$ is the size of the step. This simple recipe is called **gradient descent**. If $`f`$ measures how wrong a computer's answers are, and $`x`$ and $`y`$ are the settings of the program, then every step makes the answers a little better. Real programs have millions or billions of settings. The recipe is the same.

> [!PITFALL]
> If the steps are too large, you jump across the valley and end up higher than before. If they're too small, it takes forever.

> [!TIP]
> `steepest(12 - x^2 - 2y^2, (2, 1))` ([try it](/math#steepest%2812%20-%20x%5E2%20-%202y%5E2%2C%20%282%2C%201%29%29)) shows the ways out of the camp, and `slopeto(12 - x^2 - 2y^2, (2, 1), (-2, -1))` ([try it](/math#slopeto%2812%20-%20x%5E2%20-%202y%5E2%2C%20%282%2C%201%29%2C%20%28-2%2C%20-1%29%29)) the way to the top.

## Practice

Another hill has the height $`h = 9 - x^2 - 2y^2`$. You're at $`(2, 1)`$.

1. How high are you?
2. What's the gradient there?
3. How large is the steepest slope?
4. How steep is it in the direction $`(1, 0)`$?
5. Which plane touches the hill there? Write $`z = \ldots`$
6. Which level curve goes through your place? Bring it into the form $`x^2 + 2y^2 = \ldots`$
7. You walk with the velocity $`(-1, -1)`$. How fast does your height change?
8. How high is the top?

Now for a valley, $`f = x^2 + y^2`$. You start at $`(4, 2)`$ and take steps with $`s = 0.25`$.

9. Where are you after one step?
10. And after two steps?

:::solution Answers
1. $`3`$. $`9 - 4 - 2`$
2. $`(-4, -4)`$
3. $`4\sqrt{2}`$. The length of the gradient, about 5.66.
4. $`-4`$. That's $`h_x`$.
5. $`z = 15 - 4x - 4y`$. $`3 - 4(x - 2) - 4(y - 1)`$
6. $`x^2 + 2y^2 = 6`$. From $`9 - x^2 - 2y^2 = 3`$
7. $`8`$. $`(-4) \cdot (-1) + (-4) \cdot (-1)`$
8. $`9`$. Above the origin.
9. $`(2, 1)`$. The gradient is $`(8, 4)`$, and a quarter of it is $`(2, 1)`$.
10. $`(1, 0.5)`$. Each step cuts the way in half.
:::

## Self-check

> [!CHECK]
> - Why doesn't the gradient always point to the top?
> - Which question does each tool answer?
> - How does a computer use the gradient to learn?

## Checkpoint

You can read a landscape from its formula: its shape, its slopes, its steepest ways. In the next unit, you look for its most interesting places: the peaks, the valleys and the passes.
