---
title: "MV65: What the edge knows"
group: "Unit 5: Flux and the big theorems"
summary: Green's theorem: the integral around a region is the curl, added up inside.
---
## What you'll learn

- why the integral around a region can be found inside of it
- what Green's theorem says
- when to use which side of it

## Small loops make a large one

The curl says how much a small wheel spins at a place ([MV62](/tracks/multivariable-calculus/mv62-the-little-wheel)). Another way to say the same: walk around a tiny box, and add up the help of the field. You get the curl times the area of the box.

Now put two boxes side by side, and walk around both, counterclockwise.

```graph
alt: Two boxes side by side, each with arrows that run counterclockwise. On the side that they share, one arrow goes up and the other one goes down.
title: In the middle, they cancel
x: -0.4..4.4
y: -0.5..2.5
size: equal
polygon (0, 0) (2, 0) (2, 2) (0, 2)
polygon (2, 0) (4, 0) (4, 2) (2, 2)
vector (0.4, 0.2) (1.6, 0.2)
vector (1.8, 0.4) (1.8, 1.6)
vector (1.6, 1.8) (0.4, 1.8)
vector (0.2, 1.6) (0.2, 0.4)
vector (2.4, 0.2) (3.6, 0.2)
vector (3.8, 0.4) (3.8, 1.6)
vector (3.6, 1.8) (2.4, 1.8)
vector (2.2, 1.6) (2.2, 0.4)
```

On the side in the middle, you walk up once and down once. That cancels! What's left is the way around both boxes together. With a million tiny boxes, it's the same: everything inside cancels, and only the outer edge is left.

> **Green's theorem: $`\oint_C P \, dx + Q \, dy = \iint_R (Q_x - P_y) \, dA`$, with the edge $`C`$ of $`R`$ counterclockwise.**

On the left, there's a walk around the edge. On the right, there are all the little wheels inside.

## Check it

$`\vec{F} = (-y, x)`$ and the disk with the radius 2. The curl is 2 everywhere, and the area is $`4\pi`$. So the integral around the edge is $`8\pi`$. On the edge itself, the wind has the length 2, along a way of $`4\pi`$. That's $`8\pi`$, too.

## Where it saves you work

$`\vec{F} = (xy, x^2)`$ around the rectangle with $`0 \le x \le 2`$ and $`0 \le y \le 1`$. The edge has four sides, so that's four integrals. Inside, it's one: the curl is $`2x - x = x`$, and

```math
\int_0^2 \int_0^1 x \, dy \, dx = 2
```

And with $`\vec{F} = (e^{x^2} - y, x + \cos y)`$ around the unit circle? Nobody can integrate $`e^{x^2}`$. But the curl is $`1 - (-1) = 2`$, and the integral is $`2\pi`$. The hard part was a gradient all along, and gradients give 0 on every loop.

> [!PITFALL]
> The theorem needs a **closed** curve, counterclockwise, and a field that has a value everywhere **inside**. Clockwise, the sign changes. And a hole inside spoils it, as you'll see in [MV68](/tracks/multivariable-calculus/mv68-loops-with-holes).

> [!TIP]
> `circulation((x*y, x^2), (y, 0, 1), (x, 0, 2))` ([try it](/math#circulation%28%28x%2Ay%2C%20x%5E2%29%2C%20%28y%2C%200%2C%201%29%2C%20%28x%2C%200%2C%202%29%29)) takes the curl and adds it up. For disks, use r and t: `circulation((-y, x), (r, 0, 2), (t, 0, 2pi))` ([try it](/math#circulation%28%28-y%2C%20x%29%2C%20%28r%2C%200%2C%202%29%2C%20%28t%2C%200%2C%202pi%29%29)).

## Practice

Always once around, counterclockwise if nothing else is said.

1. $`(-y, x)`$ around the square with the corners $`(0, 0)`$ and $`(1, 1)`$?
2. $`(3y, 5x)`$ around the unit circle?
3. $`(x^2, y^2)`$ around the unit circle?
4. $`(0, x)`$ around the triangle with the corners $`(0, 0)`$, $`(4, 0)`$ and $`(0, 3)`$?
5. $`(y^2, 3xy)`$ around the rectangle with $`0 \le x \le 2`$ and $`0 \le y \le 1`$?
6. $`(-y^3, x^3)`$ around the unit circle?
7. $`(-y, x)`$ around the unit circle, clockwise?
8. $`(e^x + y, \cos y)`$ around the unit circle?
9. Around a region with the area 3, a field gives 12. How large is its curl on average?

:::solution Answers
1. $`2`$. The curl is 2, and the area is 1.
2. $`2\pi`$. $`5 - 3 = 2`$
3. $`0`$. It's a gradient.
4. $`6`$. The curl is 1, so it's the area.
5. $`1`$. The curl is $`3y - 2y = y`$, and $`2 \cdot \frac{1}{2} = 1`$.
6. $`\frac{3\pi}{2}`$. The curl is $`3x^2 + 3y^2`$, so it's $`\int_0^{2\pi} \int_0^1 3r^3 \, dr \, dt`$.
7. $`-2\pi`$
8. $`-\pi`$. The curl is $`0 - 1`$.
9. $`4`$. $`12 \div 3`$
:::

## Self-check

> [!CHECK]
> - Why does everything inside cancel?
> - On which side do you see the region while you walk?
> - When is the inside easier than the edge, and when the edge?

## Checkpoint

Now turn the theorem around. If the edge knows the inside, it should know how large it is. [MV66](/tracks/multivariable-calculus/mv66-around-the-lake).
