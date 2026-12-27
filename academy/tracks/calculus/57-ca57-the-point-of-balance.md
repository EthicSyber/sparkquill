---
title: "CA57: The point of balance"
group: "Unit 4: More ways to integrate"
summary: Every shape has one point where you can hold it up with a fingertip.
---
## What you'll learn

- how to find the balance point of weights on a line
- how to find it for a flat shape
- a shortcut for the volume of a doughnut

## A seesaw

Two children sit on a seesaw. It balances if weight times distance is the same on both sides. With weights at several places, the **balance point** is the average of the places, and each place counts as often as its weight says:

```math
\bar{x} = \frac{m_1 x_1 + m_2 x_2}{m_1 + m_2}
```

With 3 kilograms at 1 and 5 kilograms at 9, that's $`\frac{3 \cdot 1 + 5 \cdot 9}{8} = 6`$. It's closer to the heavy one.

## A flat shape

Cut the area between two curves into upright strips, as always. A strip at the place $`x`$ weighs as much as it's high, so its place counts with the height:

```math
\bar{x} = \frac{1}{A} \int_a^b x \cdot \left(f(x) - g(x)\right) dx
```

Up and down, each strip balances in its own middle, at $`\frac{f(x) + g(x)}{2}`$. Times its height, that's a difference of squares:

```math
\bar{y} = \frac{1}{A} \int_a^b \frac{\left(f(x)\right)^2 - \left(g(x)\right)^2}{2} \, dx
```

Here, $`A`$ is the area. The point $`(\bar{x}, \bar{y})`$ is also called the **centroid**.

*Where does the shape below $`y = x^2`$ from 0 to 2 balance?* The area is $`\frac{8}{3}`$, so:

```math
\begin{aligned}
\bar{x} &= \frac{3}{8} \int_0^2 x \cdot x^2 \, dx = \frac{3}{8} \cdot 4 = \frac{3}{2} \\
\bar{y} &= \frac{3}{8} \int_0^2 \frac{x^4}{2} \, dx = \frac{3}{8} \cdot \frac{16}{5} = \frac{6}{5}
\end{aligned}
```

```graph
alt: The area below x squared from 0 to 2. Its balance point (3/2, 6/5) is marked. It lies to the right of the middle, where the shape is high.
title: It balances where most of the shape is
x: -0.4..2.8
y: -0.5..4.7
xstep: 1
ystep: 1
y = x^2 for 0..2
area x^2 for 0..2
segment (2, 0) (2, 4)
point G = (3/2, 6/5)
```

## Symmetry first

If a shape has a line of symmetry, the balance point is on it. So the shape between $`y = 4 - x^2`$ and the x-axis has $`\bar{x} = 0`$, and you only need the other one:

```math
\bar{y} = \frac{3}{32} \int_{-2}^2 \frac{\left(4 - x^2\right)^2}{2} \, dx = \frac{8}{5}
```

A triangle balances where its three medians meet ([GE49](/tracks/geometry/ge49-the-circles-of-a-triangle)), at a third of its height. The integral agrees, and it works for shapes that have no medians.

## A doughnut in one line

In about the year 340, Pappus of Alexandria wrote down a surprising shortcut:

> **Spin a flat shape around an axis that doesn't cut it. The volume is its area times the way that its balance point travels.**

A doughnut is a disc with the radius $`r`$ that goes around a circle with the radius $`R`$. Its area is $`\pi r^2`$, and its center travels $`2\pi R`$. So the volume is $`\pi r^2 \cdot 2\pi R`$. With rings, that's half a page of work.

It's also why the chain in [CA56](/tracks/calculus/ca56-heavy-lifting) was so easy: only the way of the balance point counts.

> [!PITFALL]
> The balance point doesn't have to be **in** the shape. That of a ring is in the hole, and so is that of a banana.

> [!TIP]
> [`centroid(x^2, 0, 2)`](/math#centroid%28x%5E2%2C%200%2C%202%29) finds the point for the area below a curve, [`centroid(x, x^2)`](/math#centroid%28x%2C%20x%5E2%29) for the area between two of them.

## Practice

1. There are 2 kilograms at the place 1 and 6 kilograms at the place 5. Where's the balance point?
2. A rod from 0 to 6 gets heavier along the way. At the place $`x`$, a meter of it weighs $`x`$ kilograms. Where does it balance?
3. Where does the triangle below $`y = x`$ from 0 to 3 balance?
4. The same for the area below $`y = \sqrt{x}`$ from 0 to 4.
5. The same for the area between $`y = x`$ and $`y = x^2`$.
6. The same for the upper half of a disc, below $`y = \sqrt{4 - x^2}`$.
7. The same for the area below $`y = \sin x`$ from 0 to $`\pi`$.
8. A doughnut has $`r = 1`$ and $`R = 3`$. What's its volume?

:::solution Answers
1. $`4`$
2. $`4`$
3. $`(2, 1)`$
4. $`\left(\dfrac{12}{5}, \dfrac{3}{4}\right)`$
5. $`\left(\dfrac{1}{2}, \dfrac{2}{5}\right)`$
6. $`\left(0, \dfrac{8}{3\pi}\right)`$
7. $`\left(\dfrac{\pi}{2}, \dfrac{\pi}{8}\right)`$
8. $`6\pi^2`$
:::

## Self-check

> [!CHECK]
> - What does the $`x`$ in front of the height do in the integral?
> - What do you know without any integral if a shape is symmetric?
> - How do you get the volume of a doughnut from its balance point?

## Checkpoint

One more kind of slice, for curves that run around a center: [CA58](/tracks/calculus/ca58-around-the-pole).
