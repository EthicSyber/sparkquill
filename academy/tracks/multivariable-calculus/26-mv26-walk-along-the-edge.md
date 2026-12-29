---
title: "MV26: Walk along the edge"
group: "Unit 2: Peaks and valleys"
summary: A round edge is a path, and along a path there's only one letter.
---
## What you'll learn

- how to describe a round edge with one letter
- how to find the highest and the lowest place on it
- how to finish the search in a disk

## Around the pond

Where's the highest and the lowest value of $`f = x^2 + 2y^2 - x`$ in the disk $`x^2 + y^2 \le 1`$?

**Inside** is quick: $`2x - 1 = 0`$ and $`4y = 0`$ give the point $`(\frac{1}{2}, 0)`$. It's in the disk, and $`f = \frac{1}{4} - \frac{1}{2} = -\frac{1}{4}`$.

**The edge** is a circle. There's no letter that stays fixed on it. But you can walk around it, and then your place depends only on the time ([PC17](/tracks/precalculus/pc17-around-and-around)):

```math
x = \cos t \qquad y = \sin t \qquad 0 \le t \le 2\pi
```

```graph
alt: The disk x² + y² ≤ 1 with level curves of x² + 2y² - x. A point moves around the edge with a slider, and its height is shown.
x: -1.7..1.9
y: -1.3..1.3
size: equal
levels x^2 + 2y^2 - x at 0, 0.5, 1, 1.5, 2
slider a = 0 (0..360 step 10)
circle (0, 0) 1
point P = (cos(a*pi/180), sin(a*pi/180)) "P"
point (0.5, 0) "inside"
show "height" = P_x^2 + 2P_y^2 - P_x
```

Move the slider and watch the height. It goes up, down a little, up and down again.

## One letter is left

Put the walk into the function:

```math
f = \cos^2 t + 2\sin^2 t - \cos t = 2 - \cos^2 t - \cos t
```

(because $`\sin^2 t = 1 - \cos^2 t`$). That's a normal function of $`t`$:

```graph
alt: The height along the edge as a function of the angle t: 2 - cos²(t) - cos(t). It has two equal peaks of 2.25, a valley of 0 at both ends, and a small valley of 2 in the middle.
x: 0..6.4
y: -0.4..2.8
y = 2 - cos(x)^2 - cos(x)
point (2pi/3, 9/4) "9/4"
point (4pi/3, 9/4) "9/4"
point (pi, 2) "2"
point (0, 0) "0"
```

Its derivative is

```math
2\cos t \sin t + \sin t = \sin t \,(2\cos t + 1) = 0
```

A product again, so there are two cases:

- $`\sin t = 0`$: the points $`(1, 0)`$ and $`(-1, 0)`$, with $`f = 0`$ and $`f = 2`$.
- $`\cos t = -\frac{1}{2}`$: the points $`(-\frac{1}{2}, \pm\frac{\sqrt{3}}{2})`$, with $`f = 2 - \frac{1}{4} + \frac{1}{2} = \frac{9}{4}`$.

**Compare all of them:** $`-\frac{1}{4}`$, $`0`$, $`2`$, $`\frac{9}{4}`$. In the disk, the smallest value is $`-\frac{1}{4}`$, inside, and the largest one is $`\frac{9}{4}`$, at two places on the edge.

> **On the edge, the function has one letter less. Describe the edge as a path, put it in, and use what you know from curves.**

Often you don't even need the derivative. On the unit circle, $`xy = \cos t \sin t = \frac{1}{2}\sin 2t`$, and a sine is never larger than 1. So $`xy`$ is at most $`\frac{1}{2}`$.

> [!PITFALL]
> A circle has no ends, so $`t = 0`$ and $`t = 2\pi`$ aren't special places. But if the region is a half disk, there are corners where the arc meets the straight edge, and they belong on the list.

> [!TIP]
> `within(x^2 + 2y^2 - x, x^2 + y^2 <= 1)` ([try it](/math#within%28x%5E2%20%2B%202y%5E2%20-%20x%2C%20x%5E2%20%2B%20y%5E2%20%3C%3D%201%29)) searches the inside and the edge.

## Practice

Look at the edge of the unit disk, the circle $`x^2 + y^2 = 1`$.

1. What's the largest value of $`xy`$ there?
2. What's the largest value of $`x + y`$?
3. What's the largest value of $`3x + 4y`$?
4. What's the smallest value of $`x^2 - y^2`$?

Now $`f = x^2 + y^2 - 2x`$ in the disk $`x^2 + y^2 \le 4`$.

5. What's $`f`$ at the level place inside?
6. On the edge, $`x = 2\cos t`$ and $`y = 2\sin t`$. What's $`f`$ there, as a function of $`t`$?
7. So what's the largest value in the disk?
8. And the smallest one?
9. How large is $`x^2 + y^2`$ on the circle $`(3\cos t, 3\sin t)`$?

:::solution Answers
1. $`\frac{1}{2}`$. $`\frac{1}{2}\sin 2t`$
2. $`\sqrt{2}`$. At $`t = 45°`$: $`\frac{\sqrt{2}}{2} + \frac{\sqrt{2}}{2}`$
3. $`5`$. It's the dot product of $`(3, 4)`$ with an arrow of the length 1, so at most the length of $`(3, 4)`$.
4. $`-1`$. $`\cos^2 t - \sin^2 t = \cos 2t`$
5. $`-1`$. At $`(1, 0)`$
6. $`4 - 4\cos t`$. $`x^2 + y^2`$ is 4 there.
7. $`8`$. At $`t = \pi`$, the point $`(-2, 0)`$
8. $`-1`$. On the edge, it's never below 0.
9. $`9`$. Everywhere, because the radius is 3
:::

## Self-check

> [!CHECK]
> - How do you describe a circle with one letter?
> - Why can the largest value be on the edge, although the slope of $`f`$ isn't 0 there?
> - Which values do you compare at the end?

## Checkpoint

Sines and cosines work for a circle. But what about an edge such as $`x^3 + y^3 = 6xy`$, where you know no path? There's a way that needs no path at all, only two arrows: [MV27](/tracks/multivariable-calculus/mv27-where-the-curves-touch).
