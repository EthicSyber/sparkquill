---
title: "NM29: Newton for two"
group: "Unit 2: Solving equations step by step"
summary: Two curves cross somewhere. Replace both with their tangents, and solve what's left.
---
## What you'll learn

- how Newton's method works for two equations
- how each step turns into a small linear system
- where your phone uses it

## Two curves

You're looking for a point on the circle $`x^2 + y^2 = 4`$ that also lies on the hyperbola $`xy = 1`$.

```graph
alt: The circle x squared plus y squared = 4 and the hyperbola x times y = 1. They cross at two points on the upper right, near (1.93, 0.52) and (0.52, 1.93), and at two points on the lower left. The start (2, 0.5) is marked close to the first one.
title: Where do the circle and the hyperbola meet?
x: -2.6..2.6
y: -2.6..2.6
xstep: 1
ystep: 1
size: equal
curve (2cos(t), 2sin(t)) for t in 0..2pi
y = 1/x for x in 0.39..2.6
y = 1/x for x in -2.6..-0.39
point (1.9319, 0.5176)
point (0.5176, 1.9319)
point (-1.9319, -0.5176)
point (-0.5176, -1.9319)
hollow point (2, 0.5)
```

There are four of them. The one on the right is near $`(2, 0.5)`$. How do you get closer?

Write both equations with 0 on one side:

```math
f(x, y) = x^2 + y^2 - 4 \qquad g(x, y) = xy - 1
```

At $`(2, 0.5)`$, $`f`$ is 0.25 and $`g`$ is 0. So you're on the hyperbola, but not yet on the circle.

## Straight pieces

Near a point, a function with two letters is almost a plane. You know its slopes: the partial derivatives from [MV5](/tracks/multivariable-calculus/mv05-only-one-letter-moves). If you go $`p`$ to the right and $`q`$ up, then $`f`$ changes by about $`f_x \cdot p + f_y \cdot q`$. You want it to become 0, and $`g`$ as well:

```math
\begin{aligned} f_x \cdot p + f_y \cdot q &= -f \\ g_x \cdot p + g_y \cdot q &= -g \end{aligned}
```

Those are two linear equations for the step $`(p, q)`$. Here, $`f_x = 2x`$, $`f_y = 2y`$, $`g_x = y`$ and $`g_y = x`$. At $`(2, 0.5)`$, you get

```math
\begin{aligned} 4p + q &= -0.25 \\ 0.5p + 2q &= 0 \end{aligned}
```

The second one says $`p = -4q`$. In the first one, that's $`-15q = -0.25`$, so $`q = \frac{1}{60}`$ and $`p = -\frac{1}{15}`$. The new point is about $`(1.9333, 0.5167)`$.

One more step leads to $`(1.931853, 0.517637)`$, and the next one is right to ten digits. The error is squared again.

> **Newton's method for several equations: work out the values and all the slopes, solve a linear system, take the step, and do it again.**

The table of all the slopes is the **Jacobian matrix**. For ten equations, it's a table of ten by ten. The method stays the same.

## What can go wrong

Everything that you know from one equation:

- If the planes don't meet in one point, there's no step. At $`(1, 1)`$, the slopes of $`f`$ are 2 and 2, and those of $`g`$ are 1 and 1. Both rows say the same.
- A bad start leads far away, or to another one of the four points.
- There's no bracket here. With two letters, you can't lock up a point between two others. So a good start is worth even more.

## Where are you?

A satellite sends its place and the time. Your phone gets the message a bit later, and from the delay, it knows the distance. Each satellite gives one equation like

```math
(x - a)^2 + (y - b)^2 + (z - c)^2 = r^2
```

There are four unknowns: your place $`x`$, $`y`$, $`z`$ and the error of the clock in your phone. So it needs four satellites, and it solves four equations with Newton's method. If it starts at the center of the Earth, it's there after about five steps.

> [!PITFALL]
> Update $`x`$ and $`y`$ together. If you change $`x`$ first and then use the new $`x`$ in the slopes for $`y`$, it's another method.

> [!TIP]
> `newtonsystem((x^2 + y^2 - 4, x*y - 1), (2, 0.5))` ([try it](/math#newtonsystem%28%28x%5E2%20%2B%20y%5E2%20-%204%2C%20x%2Ay%20-%201%29%2C%20%282%2C%200.5%29%29)) shows the slopes and every point. It works for up to four letters.

## Practice

The system is $`x^2 + y = 3`$ and $`x - y = -1`$. The start is $`(1, 1)`$. So $`f = x^2 + y - 3`$ and $`g = x - y + 1`$.

1. What's $`f`$ at the start?
2. What's $`g`$ at the start?
3. What's $`f_x`$ at the start?
4. The equations for the step are $`2p + q = 1`$ and $`p - q = -1`$. What's $`p`$?
5. What's $`q`$?
6. What's the new point?
7. Does it solve both equations?

And now:

8. Three equations with three letters: how many slopes do you have to work out for each step?
9. $`f`$ and $`g`$ are linear already. How many steps does Newton's method need?

:::solution Answers
1. $`-1`$. $`1 + 1 - 3`$
2. $`1`$. $`1 - 1 + 1`$
3. $`2`$. $`2 \cdot 1`$
4. $`0`$. Add both equations: $`3p = 0`$.
5. $`1`$. $`2 \cdot 0 + 1 = 1`$
6. $`(1, 2)`$. $`(1 + 0, 1 + 1)`$
7. Yes. $`1^2 + 2 = 3`$ and $`1 - 2 = -1`$
8. $`9`$. Each equation has three.
9. $`1`$. Then the planes are the functions themselves.
:::

## Self-check

> [!CHECK]
> - What takes the place of the tangent?
> - What do you have to solve in each step?
> - Why does a phone need four satellites?

## Checkpoint

You've met methods for one equation and for many. All of them get closer and closer, and none of them ever says "done". So you have to decide. [NM30](/tracks/numerical-methods/nm30-when-to-stop).
