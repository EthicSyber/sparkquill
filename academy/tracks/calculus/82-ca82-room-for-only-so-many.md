---
title: "CA82: Room for only so many"
group: "Unit 6: Differential equations"
summary: At first it grows like an exponential function. Then it gets crowded.
---
## What you'll learn

- the logistic equation, and where it comes from
- how to solve it with partial fractions
- when the growth is fastest

## When it gets crowded

With $`P' = rP`$, a few rabbits would cover the whole earth within years. In real life, food runs out. If there's room for $`K`$ animals, let the growth slow down as $`P`$ gets close to $`K`$:

```math
P' = r P \left(1 - \frac{P}{K}\right)
```

This is the **logistic equation**. For a small $`P`$, the bracket is nearly 1, and it grows like an exponential function. At $`P = K`$ the bracket is 0, and the growth stops. Above $`K`$, the bracket is negative, and there are fewer and fewer.

## Solve it

It's separable. Bring everything with $`P`$ to the left:

```math
\frac{K}{P(K - P)} \, dP = r \, dt
```

Take the fraction apart ([CA48](/tracks/calculus/ca48-taken-apart)). It's simply $`\frac{1}{P} + \frac{1}{K - P}`$, so

```math
\ln P - \ln(K - P) = rt + C
```

Flip the signs and take $`e`$ to the power of both sides, with a new $`C`$:

```math
\frac{K - P}{P} = C e^{-rt}
```

The left side is $`\frac{K}{P} - 1`$. Now solve for $`P`$:

```math
P = \frac{K}{1 + C e^{-rt}}
```

> **At the start, $`C = \frac{K - P_0}{P_0}`$: the free places for each animal.**

## A pond

*A pond has room for 500 fish. You put in 50, and $`r = 0.4`$ a year.* There are 450 free places for 50 fish, so $`C = 9`$:

```math
P = \frac{500}{1 + 9e^{-0.4t}}
```

After 5 years, that's about 225 fish. When is the pond half full? When $`9e^{-0.4t} = 1`$, so $`t = \frac{\ln 9}{0.4} \approx 5.5`$ years.

```graph
alt: Three things in one picture: the slope field of the logistic equation with room for 500, a dashed line at 500, and an S-shaped curve from a movable start. Small starts climb slowly, then fast, then level off at 500. Starts above 500 fall to 500.
title: An S, wherever you start
x: -1..16
y: -50..700
xstep: 2
ystep: 100
drag A = (0, 50)
slopes 0.4y*(1 - y/500)
follow 0.4y*(1 - y/500) from A
dashed segment (0, 500) (16, 500) "room for 500"
```

## The steepest place

How fast it grows is $`rP(1 - \frac{P}{K})`$. As a function of $`P`$, that's a parabola with the zeros 0 and $`K`$. Its top is in the middle.

> **It grows fastest when it's half full, at $`P = \frac{K}{2}`$.**

There, the S changes from bending up to bending down. For the pond, that's $`0.4 \cdot 250 \cdot \frac{1}{2} = 50`$ fish a year.

The same S describes how a rumor spreads, how a new phone sells and how an infection runs through a school. Few people know it, then everybody tells everybody, then there's nobody left to tell.

> [!PITFALL]
> $`P = 0`$ and $`P = K`$ are solutions, too. In the first line you divide by them. $`C = 0`$ gives back $`P = K`$, but no $`C`$ gives $`P = 0`$.

> [!TIP]
> [`P' = 0.4*P*(1 - P/500), P(0) = 50`](/math#P%27%20%3D%200.4%2AP%2A%281%20-%20P%2F500%29%2C%20P%280%29%20%3D%2050) finds the function.

## Practice

Use $`t`$ for the time.

1. What does $`P' = 0.3P\left(1 - \dfrac{P}{800}\right)`$ go to in the end, if $`P(0) = 20`$?
2. At which size does it grow fastest in problem 1?
3. Solve $`P' = P\left(1 - \dfrac{P}{10}\right)`$ with $`P(0) = 2`$.
4. Solve $`P' = 2P\left(1 - \dfrac{P}{100}\right)`$ with $`P(0) = 50`$.
5. $`P' = 0.5P(1 - P)`$ with $`P(0) = \dfrac{1}{5}`$. When is $`P = \dfrac{1}{2}`$? Write it exactly.
6. $`P' = P\left(1 - \dfrac{P}{10}\right)`$ with $`P(0) = 15`$. Does it grow or shrink?
7. Write $`P' = 0.6P - 0.002P^2`$ in the form with $`r`$ and $`K`$. What's $`K`$?
8. 1000 people live in a village. 10 know a rumor, and $`r = 1`$ a day. What's $`C`$?

:::solution Answers
1. To 800.
2. At 400.
3. $`P = \dfrac{10}{1 + 4e^{-t}}`$
4. $`P = \dfrac{100}{1 + e^{-2t}}`$
5. $`t = 2 \ln 4`$
6. It shrinks, down to 10.
7. $`K = 300`$, because $`0.6P\left(1 - \dfrac{P}{300}\right)`$ is the same.
8. $`C = 99`$
:::

## Self-check

> [!CHECK]
> - What do $`r`$ and $`K`$ stand for?
> - Why does the curve look like an S?
> - Where is the growth fastest, and how do you know?

## Checkpoint

You knew that the pond ends up with 500 fish before you had a formula. How much can you know without one? [CA83](/tracks/calculus/ca83-places-of-rest).
