---
title: "LA14: Between the points"
group: "Unit 1: Vectors and their combinations"
summary: If the weights add up to 1, the mix stays between the points. Every letter on your screen uses that.
---
## What you'll learn

- how to reach every point between two others
- what the weights of a triangle say
- how a computer draws smooth curves

## Part of the way

Go from $`A = (1, 1)`$ to $`B = (7, 4)`$, but only a third of the way. The whole way is $`B - A = (6, 3)`$, so a third of it is $`(2, 1)`$, and you end at $`(3, 2)`$. In general, after the part $`t`$ you're at

```math
A + t(B - A) = (1 - t)A + tB
```

The right side is a linear combination with the weights $`1 - t`$ and $`t`$, and they **add up to 1**. With $`t = 0`$ you're at $`A`$, with $`t = 1`$ at $`B`$, and with $`t = \frac{1}{2}`$ in the middle.

```graph
alt: Two points A and B that can be moved, the segment between them, and a point on it. A slider chooses how much of the way it has gone.
title: (1 - t) of A plus t of B
size: equal
x: -1..9
y: -1..6
xstep: 1
ystep: 1
slider p = 0.25 (-0.25..1.25 step 0.05)
drag A = (1, 1) step 1
drag B = (7, 4) step 1
dashed line A B
segment A B
point ((1 - p)*A_x + p*B_x, (1 - p)*A_y + p*B_y) "mix"
show "weight of A" = 1 - p
show "weight of B" = p
```

> **Weights that add up to 1 keep you on the line through the points. If none of them is negative, you stay between the points.**

With $`t = 1.25`$, the weight of $`A`$ is $`-0.25`$, and you've gone past $`B`$.

## Three points

Mix three corners of a triangle with weights that add up to 1, and none of them negative. Then you reach exactly the points **inside** the triangle and on its edges.

- $`(1, 0, 0)`$ is the corner $`A`$.
- $`(\frac{1}{2}, \frac{1}{2}, 0)`$ is the middle of the side between $`A`$ and $`B`$.
- $`(\frac{1}{3}, \frac{1}{3}, \frac{1}{3})`$ is the balance point of the triangle.

If one weight is negative, you're outside. So a game can check with three numbers if your click has hit a triangle. And if every corner has a color, the same weights mix the color of each dot inside. All 3D pictures are painted like that.

*Which weights belong to* $`(3, 2)`$ *in the triangle with* $`A = (0, 0)`$, $`B = (6, 0)`$ *and* $`C = (0, 6)`$? The place says $`6b = 3`$ and $`6c = 2`$, so $`b = \frac{1}{2}`$ and $`c = \frac{1}{3}`$. What's left for $`A`$ is $`1 - \frac{1}{2} - \frac{1}{3} = \frac{1}{6}`$. All three are positive, so it's a hit.

## Curves out of three points

Let the weights change on the way, and the point moves along a curve. The engineers Bézier and de Casteljau used that around 1960 to design cars:

```math
(1 - t)^2 A + 2t(1 - t)B + t^2 C
```

Do the weights add up to 1? Yes: they're $`((1 - t) + t)^2`$, multiplied out. Drag the three points:

```graph
alt: A smooth curve that starts at A and ends at C. The point B pulls the curve toward itself. All three points can be moved.
title: A Bézier curve
size: equal
x: -1..9
y: -1..7
xstep: 1
ystep: 1
drag A = (0, 0) step 1
drag B = (3, 6) step 1
drag C = (8, 1) step 1
dashed segment A B
dashed segment B C
curve ((1 - t)^2*A_x + 2t*(1 - t)*B_x + t^2*C_x, (1 - t)^2*A_y + 2t*(1 - t)*B_y + t^2*C_y) for t in 0..1
```

The curve starts at $`A`$ in the direction of $`B`$ and arrives at $`C`$ from the direction of $`B`$. The letters that you're reading right now are made of such curves. That's why you can make them as large as you like, and they stay sharp.

> [!PITFALL]
> The curve doesn't go through $`B`$. In the middle, at $`t = \frac{1}{2}`$, the weights are $`\frac{1}{4}`$, $`\frac{1}{2}`$ and $`\frac{1}{4}`$, so $`B`$ has only half of the say.

## Practice

1. Go from $`(2, 3)`$ to $`(12, -2)`$, but only $`\frac{2}{5}`$ of the way. Where are you?
2. What's $`\frac{1}{4}A + \frac{3}{4}B`$ for $`A = (0, 8)`$ and $`B = (4, 0)`$?
3. In problem 2, are you closer to $`B`$ than to $`A`$?
4. Where's the balance point of the triangle with the corners $`(0, 0)`$, $`(9, 0)`$ and $`(3, 6)`$?
5. The weights of two corners are $`0.3`$ and $`0.5`$. What's the weight of the third one?
6. The weights are $`0.7`$, $`0.6`$ and $`-0.3`$. Is the point inside the triangle?
7. Find the point at $`t = \frac{1}{2}`$ on the Bézier curve for $`A = (0, 0)`$, $`B = (4, 8)`$ and $`C = (8, 0)`$.
8. A photo fades into another one. One dot changes from the brightness 40 to 200. How bright is it after a quarter of the time?
9. Which weights $`(a, b, c)`$ belong to $`(2, 1)`$ in the triangle with $`A = (0, 0)`$, $`B = (4, 0)`$ and $`C = (0, 4)`$?

:::solution Answers
1. $`(6, 1)`$
2. $`(3, 2)`$
3. Yes. $`B`$ has the larger weight.
4. $`(4, 2)`$
5. $`0.2`$
6. No. One of the weights is negative.
7. $`(4, 4)`$. It's only half as high as $`B`$.
8. $`80`$, because $`\frac{3}{4} \cdot 40 + \frac{1}{4} \cdot 200 = 80`$.
9. $`(\frac{1}{4}, \frac{1}{2}, \frac{1}{4})`$
:::

## Self-check

> [!CHECK]
> - What do weights that add up to 1 guarantee for two points?
> - How can a game see from three weights if a click has hit a triangle?
> - Which of its three points does a Bézier curve usually not go through?

## Checkpoint

One more thing, and the unit is complete: a small town, four one-way streets, and everything from this unit at once: [LA15](/tracks/linear-algebra/la15-traffic-that-adds-up).
