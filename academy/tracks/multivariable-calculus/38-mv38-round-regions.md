---
title: "MV38: Round regions"
group: "Unit 3: Double and triple integrals"
summary: For everything round, use the distance and the angle, and don't forget the r.
---
## What you'll learn

- how to integrate over a disk or a ring
- where the famous extra $`r`$ comes from
- how to translate a function into polar coordinates

## The wrong tool

How much space is under the round hill $`z = 4 - x^2 - y^2`$, above the disk with the radius 2? With upright strokes:

```math
\int_{-2}^{2} \int_{-\sqrt{4 - x^2}}^{\sqrt{4 - x^2}} (4 - x^2 - y^2) \, dy \, dx
```

It works, but it's ugly. The region is round, and the strokes are straight.

## A second address

Every point also has a distance $`r`$ from the origin and an angle $`t`$ ([TR63](/tracks/trigonometry/tr63-a-second-address)):

```math
x = r\cos t \qquad y = r\sin t \qquad x^2 + y^2 = r^2
```

In these coordinates, the disk is a rectangle: $`0 \le r \le 2`$ and $`0 \le t \le 2\pi`$. All four limits are numbers.

## The extra r

Now cut the disk with circles and rays. A small piece is almost a rectangle. One side is $`dr`$. The other one is a piece of a circle, and its length depends on how far out you are ([TR3](/tracks/trigonometry/tr03-arcs-and-sectors)): $`r \, dt`$.

```graph
alt: A small piece of a ring between two circles and two rays. It's nearly a rectangle. One side is dr, and the other one is r times dt.
x: -0.3..3.3
y: -0.3..2.6
size: equal
slider b = 1.8 (0.4..2.4 step 0.1)
segment (0, 0) (3.2cos(0.4), 3.2sin(0.4))
segment (0, 0) (3.2cos(0.75), 3.2sin(0.75))
curve (b*cos(t), b*sin(t)) for t in 0..pi/2
curve ((b + 0.5)*cos(t), (b + 0.5)*sin(t)) for t in 0..pi/2
polygon (b*cos(0.4), b*sin(0.4)) ((b + 0.5)*cos(0.4), (b + 0.5)*sin(0.4)) ((b + 0.5)*cos(0.575), (b + 0.5)*sin(0.575)) ((b + 0.5)*cos(0.75), (b + 0.5)*sin(0.75)) (b*cos(0.75), b*sin(0.75)) (b*cos(0.575), b*sin(0.575))
text ((b + 0.25)*cos(0.25), (b + 0.25)*sin(0.25)) "dr"
text ((b + 0.8)*cos(0.575), (b + 0.8)*sin(0.575)) "r dt"
show "width r dt, with dt = 0.35" = 0.35b
```

Move the slider: with the same angle, the pieces further out are wider. So the area of a piece is

```math
dA = r \, dr \, dt
```

> **In polar coordinates: write $`x = r\cos t`$ and $`y = r\sin t`$, take the limits for $`r`$ and $`t`$, and multiply by $`r`$.**

## The hill again

```math
\int_0^{2\pi} \int_0^2 (4 - r^2) \, r \, dr \, dt
```

- **Inside:** $`\int_0^2 (4r - r^3) \, dr = 8 - 4 = 4`$.
- **Outside:** $`\int_0^{2\pi} 4 \, dt = 8\pi`$.

That took two lines, without a single root.

## Signs that you should use it

- The region is a disk, a ring, a half disk or a slice of a pie.
- The function has $`x^2 + y^2`$ in it.

Both at the same time is a gift.

> [!PITFALL]
> Forgetting the $`r`$ is the most common mistake of all. Test it with the area of a disk: $`\int_0^{2\pi}\int_0^R r \, dr \, dt = \pi R^2`$ is right. Without the $`r`$, you'd get $`2\pi R`$, and that's not even an area.

> [!TIP]
> `inpolar(4 - x^2 - y^2, (r, 0, 2), (t, 0, 2pi))` ([try it](/math#inpolar%284%20-%20x%5E2%20-%20y%5E2%2C%20%28r%2C%200%2C%202%29%2C%20%28t%2C%200%2C%202pi%29%29)) translates the function, adds the $`r`$ and integrates.

## Practice

1. $`\int_0^{2\pi} \int_0^3 r \, dr \, dt`$. How large is it?
2. $`\int_0^{\pi} \int_0^1 r^2 \, dr \, dt`$
3. What's $`3x^2 + 3y^2`$ in polar coordinates?
4. Integrate $`x^2 + y^2`$ over the disk with the radius 2.
5. Integrate $`x^2 + y^2`$ over the ring between the radius 1 and the radius 2.
6. Integrate $`\sqrt{x^2 + y^2}`$ over the disk with the radius 3.
7. Integrate $`xy`$ over the quarter of the unit disk where $`x \ge 0`$ and $`y \ge 0`$.
8. How much space is under $`z = 9 - x^2 - y^2`$, above the ground?
9. What's the average distance from the middle, for all points of a disk with the radius 3?

:::solution Answers
1. $`9\pi`$. It's the area of the disk.
2. $`\frac{\pi}{3}`$. $`\frac{1}{3} \cdot \pi`$. This is $`\int\int r \cdot r \, dr \, dt`$, so the function was the distance from the origin, on a half disk.
3. $`3r^2`$. $`x^2 + y^2 = r^2`$
4. $`8\pi`$. $`2\pi \cdot \int_0^2 r^3 \, dr = 2\pi \cdot 4`$
5. $`\frac{15\pi}{2}`$. $`2\pi \cdot \frac{16 - 1}{4}`$
6. $`18\pi`$. $`2\pi \cdot \int_0^3 r^2 \, dr = 2\pi \cdot 9`$
7. $`\frac{1}{8}`$. $`\int_0^{\pi/2} \cos t \sin t \, dt \cdot \int_0^1 r^3 \, dr = \frac{1}{2} \cdot \frac{1}{4}`$
8. $`\frac{81\pi}{2}`$. The hill ends at $`r = 3`$: $`2\pi \int_0^3 (9r - r^3) \, dr = 2\pi \cdot \frac{81}{4}`$
9. $`2`$. $`\frac{18\pi}{9\pi}`$, more than half of the radius, because there's more room further out
:::

## Self-check

> [!CHECK]
> - Which three things change when you go to polar coordinates?
> - Why is a piece further out larger?
> - When is it worth it?

## Checkpoint

Disks and rings have fixed limits for $`r`$. But flowers, hearts and circles next to the origin don't: [MV39](/tracks/multivariable-calculus/mv39-petals-and-rings).
