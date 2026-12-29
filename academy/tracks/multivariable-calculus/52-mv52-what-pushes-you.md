---
title: "MV52: What pushes you"
group: "Unit 4: Curves and vector fields"
summary: One part of the acceleration makes you faster, the other one makes you turn.
---
## What you'll learn

- how to split an acceleration into two parts
- why a bend is four times as hard at twice the speed
- how to get back from the acceleration to the place

## Two jobs

An acceleration can do two things: change your speed, or change your direction. Split the arrow into a part **along** the way and a part to the **side**:

```graph
alt: A point runs along a curve. Its acceleration is split into two arrows: one along the way, and one to the inside of the bend.
x: -2.6..3.2
y: -0.8..4.6
size: equal
slider b = 0.8 (-1.4..1.4 step 0.1)
curve (t, t^2) for t in -2..2
vector (b, b^2) (b, b^2 + 2) "a"
vector (b, b^2) (b + 4b/(1 + 4b^2), b^2 + 8b^2/(1 + 4b^2)) "along"
vector (b, b^2) (b - 4b/(1 + 4b^2), b^2 + 2/(1 + 4b^2)) "side"
```

- **Along:** $`\frac{\vec{v} \cdot \vec{a}}{|\vec{v}|}`$. That's the shadow of $`\vec{a}`$ on the velocity ([LA50](/tracks/linear-algebra/la50-a-shadow-on-the-floor)). It makes you faster or slower.
- **To the side:** $`\frac{|\vec{v} \times \vec{a}|}{|\vec{v}|}`$. It makes you turn.

Compare the second one with the curvature ([MV51](/tracks/multivariable-calculus/mv51-tight-bends)). It's $`\kappa`$ times the speed squared:

> **In a bend with the radius $`R`$, the acceleration to the side is $`\frac{v^2}{R}`$.**

The speed is squared. Go into a bend twice as fast, and your tires have to hold four times as much. That's why there are signs in front of sharp bends.

## An example

On the path $`(t, t^2)`$ at $`t = 1`$, the velocity is $`(1, 2)`$ and the acceleration is $`(0, 2)`$. The speed is $`\sqrt{5}`$. Along the way, that's $`\frac{4}{\sqrt{5}}`$, and to the side $`\frac{2}{\sqrt{5}}`$. Pythagoras puts them back together: $`\frac{16}{5} + \frac{4}{5} = 4`$, the square of 2.

## The way back

Nature tells you accelerations. Force is mass times acceleration, so if you know the forces, you know $`\vec{a}`$. Then integrate twice, each coordinate on its own. Each time, a constant comes in, and the start tells you what it is.

A ball starts at $`(0, 2)`$ with the velocity $`(3, 20)`$. Gravity gives it $`(0, -10)`$, in meters and seconds:

1. The velocity is $`(3, 20 - 10t)`$.
2. The place is $`(3t, 2 + 20t - 5t^2)`$.

The two directions don't know about each other. Sideways, nothing pushes, so the 3 stays. That's the throw from [PC18](/tracks/precalculus/pc18-throw-something), and now you know where its formula comes from.

> [!PITFALL]
> $`\vec{a} = (0, 0)`$ doesn't mean that nothing moves. It means that nothing changes: same speed, same direction. And $`|\vec{a}|`$ isn't the derivative of the speed. Only the part along the way is.

> [!TIP]
> `motion((0, -10), (3, 20), (0, 2))` ([try it](/math#motion%28%280%2C%20-10%29%2C%20%283%2C%2020%29%2C%20%280%2C%202%29%29)) takes the acceleration, the velocity and the place at the start, and integrates twice.

## Practice

1. A car takes a bend with a radius of 100 m at 20 m/s. How large is the acceleration to the side, in m/s²?
2. And at 40 m/s?
3. For $`(\cos t, \sin t)`$, how large is the part along the way?
4. A point has $`\vec{v} = (3, 4)`$ and $`\vec{a} = (5, 0)`$. How large is the part along the way?
5. And the part to the side?
6. $`\vec{a} = (0, -10)`$, and at the start $`\vec{v} = (3, 20)`$ at the place $`(0, 0)`$. Where is it at the time $`t`$?
7. After how many seconds does it land?
8. $`\vec{a} = (6t, 2)`$, and it starts at rest at the origin. Where is it at the time $`t`$?
9. $`\vec{a} = (0, 0, -10)`$, and at the start $`\vec{v} = (1, 2, 30)`$ at the origin. How high does it get?

:::solution Answers
1. $`4`$. $`\frac{400}{100}`$
2. $`16`$. Twice the speed, four times as much.
3. $`0`$. The speed is always 1.
4. $`3`$. $`\frac{3 \cdot 5 + 4 \cdot 0}{5}`$
5. $`4`$. $`\frac{|3 \cdot 0 - 4 \cdot 5|}{5}`$, and $`3^2 + 4^2 = 5^2`$.
6. $`(3t, 20t - 5t^2)`$
7. $`4`$. $`20t = 5t^2`$
8. $`(t^3, t^2)`$. The velocity is $`(3t^2, 2t)`$.
9. $`45`$. At $`t = 3`$, it stops climbing, and $`30 \cdot 3 - 5 \cdot 9 = 45`$.
:::

## Self-check

> [!CHECK]
> - Which part of the acceleration changes the speed?
> - Why are bends so dangerous at high speed?
> - What do you need besides the acceleration to know where something is?

## Checkpoint

Until now, you looked at the curve itself. Now put something on it: a weight, a height, a temperature. [MV53](/tracks/multivariable-calculus/mv53-a-wire-with-weight).
