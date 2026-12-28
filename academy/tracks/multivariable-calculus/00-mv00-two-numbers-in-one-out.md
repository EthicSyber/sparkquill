---
title: "MV0: Two numbers in, one out"
group: "Unit 1: Surfaces and slopes"
summary: A function can depend on more than one thing. Most of the interesting ones do.
---
## What you'll learn

- what a function of two or more letters is
- how to read $`f(x, y)`$
- which points you're allowed to put in

## A ride in a taxi

A taxi costs 3 euros to get in, 2 euros for each kilometer and 50 cents for each minute. What does a ride cost? That depends on **two** things, the way and the time:

```math
P(k, m) = 3 + 2k + 0.5m
```

For 6 kilometers in 10 minutes, you pay $`P(6, 10) = 3 + 12 + 5 = 20`$ euros. In a traffic jam, the same 6 kilometers may take 30 minutes, and $`P(6, 30) = 30`$.

Until now, one number went into a function, and one came out. Here, two go in, and still only one comes out. Such functions are everywhere:

- the **temperature** outside depends on where you are, so on two coordinates of the map
- the **height** of the ground does, too, and that's the best picture for this whole track
- the **volume** of a can depends on its radius and its height: $`V(r, h) = \pi r^2 h`$
- the **monthly rate** of a loan depends on the amount, the interest and the time, and that's three

> **A function of two letters gives you one number for each point $`(x, y)`$ of the plane.**

## The order counts

Let $`f(x, y) = x^2 - y`$. The first number goes in for $`x`$, and the second one for $`y`$:

```math
f(3, 1) = 9 - 1 = 8
```

Swap them, and you get $`f(1, 3) = 1 - 3 = -2`$. You can also put in letters: $`f(a, a) = a^2 - a`$.

## A picture of it

With one letter, the graph is a curve: above each $`x`$, you mark the height $`f(x)`$. With two letters, there's a whole plane at the bottom, and above each point $`(x, y)`$, you mark the height $`z = f(x, y)`$. All these points together are a **surface**. This one belongs to $`z = 4 - x^2 - y^2`$:

```graph
alt: The surface z = 4 - x² - y² in space: a round hill with its top at height 4, above the point (0, 0). A slider turns it around.
slider a = 35 (0..360 step 5)
view: a, 25, 0.6
x: -2.8..2.8
y: -1.5..3.1
surface 4 - x^2 - y^2 for x in -1.5..1.5, y in -1.5..1.5
axes 2.4, 2.4, 5
```

Move the slider, and you walk around it. The coordinates in space work as in [PC20](/tracks/precalculus/pc20-a-third-direction): $`x`$ and $`y`$ on the ground, and $`z`$ up.

## Where it works

$`f(x, y) = \sqrt{9 - x^2 - y^2}`$ doesn't take every point. Below the root, nothing negative is allowed, so $`x^2 + y^2 \le 9`$. That's a disk with the radius 3.

The points that a function takes are its **domain**, as always. For one letter, the domain was a piece of a line. For two letters, it's a piece of the **plane**, and it can have any shape: a disk, a half plane, or everything except a curve.

> [!PITFALL]
> For $`\frac{1}{x - y}`$, it isn't enough to say "$`x`$ can't be 0". What's forbidden is $`x = y`$, and that's a whole line of points.

> [!TIP]
> `cut(x^2 - y, x = 3)` ([try it](/math#cut%28x%5E2%20-%20y%2C%20x%20%3D%203%29)) puts a number in for one letter and leaves the other one alone. You'll need that very soon.

## Practice

Let $`f(x, y) = x^2 y - 3y`$ in problems 1 and 2.

1. What's $`f(2, 5)`$?
2. What's $`f(5, 2)`$?
3. A ride in the taxi above is 9 kilometers long and takes 14 minutes. How much is it, in euros?
4. Let $`g(x, y) = xy`$. What's $`g(a, a + 1)`$, without brackets?
5. A box without a lid needs $`S(x, y, z) = xy + 2xz + 2yz`$ of cardboard. How much is $`S(3, 2, 1)`$?
6. Which points can you put into $`\sqrt{x + y}`$? Write an inequality.
7. What's the largest value of $`25 - x^2 - y^2`$?
8. The domain of $`\sqrt{16 - x^2 - y^2}`$ is a disk. What's its radius?
9. How many numbers do you need to put in for the volume of a cylinder?

:::solution Answers
1. $`5`$. $`4 \cdot 5 - 3 \cdot 5`$
2. $`44`$. $`25 \cdot 2 - 3 \cdot 2`$
3. $`28`$. $`3 + 18 + 7`$
4. $`a^2 + a`$
5. $`16`$. $`6 + 6 + 4`$
6. $`x + y \ge 0`$. That's half of the plane, above a slanted line.
7. $`25`$. You take something away everywhere except at $`(0, 0)`$.
8. $`4`$
9. $`2`$. The radius and the height.
:::

## Self-check

> [!CHECK]
> - What goes into a function of two letters, and what comes out?
> - Why does the graph of such a function need three axes?
> - What does a domain look like now?

## Checkpoint

A formula with two letters is a landscape. In [MV1](/tracks/multivariable-calculus/mv01-shapes-from-formulas), you learn to see the landscape in the formula.
