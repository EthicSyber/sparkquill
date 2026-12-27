---
title: "CA83: Places of rest"
group: "Unit 6: Differential equations"
summary: Where does it stay, and does it come back when you push it?
---
## What you'll learn

- how to find the places where nothing changes
- how to tell a stable one from an unstable one
- how much you can take from a population before it collapses

## Nothing moves

If only $`y`$ stands on the right side, look for the values where the slope is 0. If you start there, you stay there forever. Such a value is an **equilibrium**: a place of rest.

*Where does $`y' = y(3 - y)`$ rest?* At $`y = 0`$ and at $`y = 3`$.

But the two are very different. Look at the sign of $`y'`$ in between:

| y | y' | So y |
|---|---|---|
| below 0 | negative | falls |
| between 0 and 3 | positive | climbs |
| above 3 | negative | falls |

From both sides, $`y`$ moves toward 3. A push, and it comes back. That's **stable**. From 0, it moves away. That's **unstable**, like a ball on top of a hill.

```graph
alt: The slope field of y' = y(3 - y) with dashed lines at 0 and 3. Solutions that start above 0 all move to 3. Solutions that start below 0 fall away.
title: One place pulls, the other one pushes away
x: -1..4
y: -2..5
xstep: 1
ystep: 1
drag A = (0, 0.3)
slopes y*(3 - y)
follow y*(3 - y) from A
follow y*(3 - y) from (0, 4.5)
follow y*(3 - y) from (0, -0.2)
dashed curve (t, 3) for t in -1..4 "stable"
dashed curve (t, 0) for t in -1..4
text (3, 0.15) "unstable"
```

## A quick test

Call the right side $`f(y)`$. If $`f`$ goes from plus to minus at the place of rest, it's stable. That's the case when the slope of $`f`$ is negative there.

> **At a place of rest, look at $`f'`$. If it's negative, the place is stable. If it's positive, it's unstable.**

For $`f(y) = 3y - y^2`$ it's $`f'(y) = 3 - 2y`$. So $`f'(0) = 3`$ is unstable, and $`f'(3) = -3`$ is stable. If $`f'`$ is 0, look at the signs. For $`y' = y^2`$, the place 0 is stable from below and unstable from above.

## How many fish can you catch?

A lake has room for 10 tons of fish, and they grow by $`P(1 - \frac{P}{10})`$ tons a year. Now you catch $`h`$ tons a year:

```math
P' = P\left(1 - \frac{P}{10}\right) - h
```

*Where does it rest for $`h = 1.6`$?* Put 0 on the left and multiply by $`-10`$:

```math
P^2 - 10P + 16 = 0 \qquad (P - 2)(P - 8) = 0
```

At 2 it's unstable, and at 8 it's stable. With more than 2 tons at the start, the lake settles at 8. With less, the fish die out.

```graph
alt: The slope field of the lake with a slider for the catch h. With h = 1.6 there are two places of rest, at 2 and at 8. As h grows, they move toward each other and meet at 5 when h is 2.5. Beyond that, every solution falls to 0.
title: Catch more and more, and suddenly it's over
x: 0..12
y: -1..12
xstep: 2
ystep: 2
slider h = 1.6 (0..3 step 0.1)
slopes y*(1 - y/10) - h
follow y*(1 - y/10) - h from (0, 11)
follow y*(1 - y/10) - h from (0, 5)
follow y*(1 - y/10) - h from (0, 1.5)
```

Move the slider. The two places come closer, and at $`h = 2.5`$ they meet at $`P = 5`$. If you catch a bit more, there's no place of rest left, and the lake is empty in the end. It doesn't get worse bit by bit. It tips over.

> [!PITFALL]
> This only works without an $`x`$ or $`t`$ on the right side. For $`y' = x - y`$, the slope is 0 along $`y = x`$, but nothing rests there.

> [!TIP]
> [`rests(y' = y*(3 - y))`](/math#rests%28y%27%20%3D%20y%2A%283%20-%20y%29%29) finds the places and says which are stable.

## Practice

Find the places of rest. Which are stable?

1. $`y' = 5 - y`$
2. $`y' = y(y - 2)`$
3. $`y' = y^2 - 9`$
4. $`y' = y - y^3`$
5. $`P' = P\left(1 - \dfrac{P}{10}\right) - 0.9`$

And three questions:

6. How many places of rest does $`y' = y^2 + 1`$ have?
7. $`y' = y(3 - y)`$ with $`y(0) = 100`$. Where does it go?
8. A lake grows by $`P\left(1 - \dfrac{P}{20}\right)`$ tons a year. How much can you catch each year at most?

:::solution Answers
1. $`y = 5`$, stable
2. $`y = 0`$, stable, and $`y = 2`$, unstable
3. $`y = -3`$, stable, and $`y = 3`$, unstable
4. $`y = -1`$, stable, $`y = 0`$, unstable, and $`y = 1`$, stable
5. $`P = 1`$, unstable, and $`P = 9`$, stable
6. None. The slope is always at least 1.
7. To 3.
8. 5 tons, because the growth is largest at $`P = 10`$.
:::

## Self-check

> [!CHECK]
> - What's the difference between a ball in a bowl and a ball on a hill?
> - How does the slope of the right side tell you what's stable?
> - Why does the lake tip over all at once?

## Checkpoint

So far, the letters could be sorted. For $`y' + y = x`$ they can't. You need a trick, and it's a good one: [CA84](/tracks/calculus/ca84-the-helpful-factor).
