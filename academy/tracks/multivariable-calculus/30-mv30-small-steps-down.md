---
title: "MV30: Small steps down"
group: "Unit 2: Peaks and valleys"
summary: How a computer finds a valley without solving anything.
---
## What you'll learn

- how gradient descent works, step by step
- what happens if the steps are too large or too small
- what it can't promise

## In the fog

You're on a mountain in thick fog, and you want to get down to the valley. You can't see anything. But you can feel with your feet which way is steepest. So take a step in this direction, feel again, take another step.

That's **gradient descent**. The gradient points uphill ([MV10](/tracks/multivariable-calculus/mv10-the-arrow-uphill)), so go the opposite way:

```math
\text{new point} = \text{old point} - s \cdot \nabla f
```

The number $`s`$ is the **step size**. You met this at the end of the last unit ([MV15](/tracks/multivariable-calculus/mv15-a-walk-on-the-mountain)). Now take a closer look at it.

## Two runs

$`f = x^2 + 3y^2`$ has the gradient $`(2x, 6y)`$. Start at $`(4, 2)`$ with $`s = 0.1`$:

| Step | Point | Height |
|---|---|---|
| 0 | $`(4, 2)`$ | $`28`$ |
| 1 | $`(3.2, 0.8)`$ | $`12.16`$ |
| 2 | $`(2.56, 0.32)`$ | $`6.86`$ |
| 3 | $`(2.048, 0.128)`$ | $`4.24`$ |

For this function, you can see through the whole thing: each step multiplies $`x`$ by $`1 - 2s = 0.8`$ and $`y`$ by $`1 - 6s = 0.4`$. Both shrink to 0, but at a different speed.

```graph
alt: A map of x² + 3y² with a path of steps from (4, 2) to the middle. With the step size 0.1, it first goes steeply down to the long axis, and then slowly along it.
title: Step size 0.1
x: -2..5
y: -2.2..2.6
size: equal
levels x^2 + 3y^2 at 1, 4, 9, 16, 28
segment (4, 2) (3.2, 0.8)
segment (3.2, 0.8) (2.56, 0.32)
segment (2.56, 0.32) (2.048, 0.128)
segment (2.048, 0.128) (1.638, 0.0512)
segment (1.638, 0.0512) (1.311, 0.02048)
segment (1.311, 0.02048) (1.049, 0.008192)
segment (1.049, 0.008192) (0.8389, 0.003277)
segment (0.8389, 0.003277) (0.6711, 0.001311)
point (4, 2) "start"
point (0, 0)
```

With $`s = 0.3`$, the factor for $`y`$ is $`1 - 1.8 = -0.8`$. The path jumps over the valley and back:

```graph
alt: The same map with the step size 0.3. The path jumps from one side of the valley to the other, but gets closer to the middle.
title: Step size 0.3
x: -2..5
y: -2.2..2.6
size: equal
levels x^2 + 3y^2 at 1, 4, 9, 16, 28
segment (4, 2) (1.6, -1.6)
segment (1.6, -1.6) (0.64, 1.28)
segment (0.64, 1.28) (0.256, -1.024)
segment (0.256, -1.024) (0.1024, 0.8192)
segment (0.1024, 0.8192) (0.04096, -0.6554)
segment (0.04096, -0.6554) (0.01638, 0.5243)
segment (0.01638, 0.5243) (0.006554, -0.4194)
point (4, 2) "start"
point (0, 0)
```

And with $`s = 0.4`$? The factor is $`-1.4`$. Then $`y`$ **grows** with every step, and you fly out of the valley.

> **Too small, and it takes forever. Too large, and it explodes. The steepest direction sets the limit.**

A long, narrow valley is the worst case: across it, only tiny steps are safe, and along it, tiny steps bring you nowhere.

> [!PITFALL]
> The step isn't always $`s`$ long. It's $`s`$ times the length of the gradient. So the steps get shorter by themselves when the ground gets flatter, and at a level place, nothing moves at all.

## What it can't do

- **It finds *a* valley, not the deepest one.** In the fog, you can't know that there's a deeper valley behind the next ridge.
- **It can stop on a pass**, because it's level there. That's rare in practice: the slightest push to the side, and it rolls on.

## Why everybody uses it

The exact way needs all the second derivatives, and equations that you can solve. With a million letters, there are a million slopes, but half a trillion different second derivatives. Slopes are all that gradient descent needs. That's how large networks learn: the height is the error, and the letters are the numbers inside the network ([LA31](/tracks/linear-algebra/la31-a-machine-that-learns)). There, each step uses only a small random part of the data, and many tricks change the step size on the way.

> [!TIP]
> `descend(x^2 + 3y^2, (4, 2), 0.1, 10)` ([try it](/math#descend%28x%5E2%20%2B%203y%5E2%2C%20%284%2C%202%29%2C%200.1%2C%2010%29)) makes the table. Try it with the step sizes 0.3 and 0.4.

## Practice

$`f = x^2 + 4y^2`$, start at $`(2, 1)`$, step size $`s = 0.1`$:

1. What's the gradient at the start?
2. Where are you after one step?
3. Where are you after two steps?
4. How high was the start?
5. How high is the point after one step?
6. By which factor does $`y`$ change in each step?
7. From which step size on does $`y`$ stop getting closer to 0?

With one letter, $`f = x^2`$, start at $`x = 6`$:

8. Where are you after one step with $`s = 0.5`$?
9. Where are you after one step with $`s = 1`$?

:::solution Answers
1. $`(4, 8)`$
2. $`(1.6, 0.2)`$. $`(2, 1) - 0.1 \cdot (4, 8)`$
3. $`(1.28, 0.04)`$. The gradient there is $`(3.2, 1.6)`$.
4. $`8`$. $`4 + 4`$
5. $`2.72`$. $`2.56 + 0.16`$
6. $`0.2`$. $`1 - 8s`$
7. $`0.25`$. Then $`1 - 8s = -1`$, and $`y`$ jumps from side to side forever.
8. $`0`$. Right at the bottom. The slope is 12, and half of it is 6.
9. $`-6`$. And the next step brings you back to 6.
:::

## Self-check

> [!CHECK]
> - Why is there a minus in the formula?
> - What's bad about a long, narrow valley?
> - Why can't you be sure that it's the deepest valley?

## Checkpoint

You can find the best place in five different ways now. Which one is right for which question? One last hike puts them all on one map: [MV31](/tracks/multivariable-calculus/mv31-the-map-of-a-landscape).
