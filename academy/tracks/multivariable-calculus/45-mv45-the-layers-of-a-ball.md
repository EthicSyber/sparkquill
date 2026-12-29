---
title: "MV45: The layers of a ball"
group: "Unit 3: Double and triple integrals"
summary: Distance and two angles: coordinates that turn a ball into a box.
---
## What you'll learn

- how to say where a point is with a distance and two angles
- why the factor is $`r^2 \sin p`$
- how to integrate over balls, shells and ice cream cones

## Like on a globe

Every place on Earth has two angles. **Spherical coordinates** do the same, and add the distance from the middle:

- $`r`$ is the distance from the **origin**.
- $`p`$ is the angle from the **z-axis**, from 0 at the north pole to $`\pi`$ at the south pole.
- $`t`$ is the angle **around** the axis, from 0 to $`2\pi`$, as before.

```graph
alt: A sphere with a point on it. The angle p goes from the z-axis down to the point, and a slider changes it. The angle t turns around the axis.
slider a = 35 (0..360 step 5)
view: a, 25
x: -3.2..3.2
y: -2.4..2.9
slider p = 50 (10..90 step 5)
surface (2cos(u)*sin(v), 2sin(u)*sin(v), 2cos(v)) for u in 0..2pi, v in 0..pi
segment (0, 0, 0) (2sin(p*pi/180)*cos(0.7), 2sin(p*pi/180)*sin(0.7), 2cos(p*pi/180))
curve (2sin(t*p*pi/180)*cos(0.7), 2sin(t*p*pi/180)*sin(0.7), 2cos(t*p*pi/180)) for t in 0..1
curve (2sin(p*pi/180)*cos(t), 2sin(p*pi/180)*sin(t), 2cos(p*pi/180)) for t in 0..2pi
point P = (2sin(p*pi/180)*cos(0.7), 2sin(p*pi/180)*sin(0.7), 2cos(p*pi/180)) "P"
axes 2.8
```

The distance from the axis is $`r\sin p`$, and the height is $`r\cos p`$. So

```math
x = r\sin p\cos t \qquad y = r\sin p\sin t \qquad z = r\cos p \qquad x^2 + y^2 + z^2 = r^2
```

## The factor

A small piece is almost a box again. Its three sides are:

- $`dr`$, toward the outside,
- $`r \, dp`$, along a circle through the poles,
- $`r\sin p \, dt`$, around the axis. Close to a pole, this circle is tiny.

> $`dV = r^2 \sin p \, dr \, dp \, dt`$

## The volume of a ball

```math
\int_0^{2\pi} \int_0^{\pi} \int_0^R r^2 \sin p \, dr \, dp \, dt = \frac{R^3}{3} \cdot 2 \cdot 2\pi = \frac{4\pi R^3}{3}
```

All the limits are numbers and the function is a product, so three small integrals are enough. There's the formula from geometry ([GE60](/tracks/geometry/ge60-spheres)), in one line.

## Peeling layers

If the density only depends on $`r`$, the two angles always give $`2 \cdot 2\pi = 4\pi`$, and one integral is left:

```math
M = \int_0^R \rho(r) \cdot 4\pi r^2 \, dr
```

That's a ball made of layers, like an onion. Each layer has the area $`4\pi r^2`$ and the thickness $`dr`$. Planets and stars are calculated like this.

## An ice cream cone

What's inside the cone $`p \le \frac{\pi}{4}`$ and inside the ball $`r \le 2`$? In these coordinates, it's a box again:

```math
\int_0^{2\pi} \int_0^{\pi/4} \int_0^2 r^2 \sin p \, dr \, dp \, dt = 2\pi \cdot \left( 1 - \frac{\sqrt{2}}{2} \right) \cdot \frac{8}{3} \approx 4.91
```

> [!NOTE]
> Books don't agree on the letters. Many write $`\rho`$ for the distance, $`\varphi`$ for the angle from the axis and $`\theta`$ for the one around it. In physics, $`\theta`$ and $`\varphi`$ often trade places. Look for the picture first. On maps, the latitude is measured from the equator, so it's $`90° - p`$.

> [!PITFALL]
> $`p`$ only goes to $`\pi`$, not to $`2\pi`$. Half a turn from pole to pole, and a full turn around the axis: that's every point once. With two full turns, everything counts twice, and $`\sin p`$ gets negative.

> [!TIP]
> `insphere(1, (r, 0, 2), (p, 0, pi/4), (t, 0, 2pi))` ([try it](/math#insphere%281%2C%20%28r%2C%200%2C%202%29%2C%20%28p%2C%200%2C%20pi%2F4%29%2C%20%28t%2C%200%2C%202pi%29%29)) knows the factor. The function may use $`x`$, $`y`$ and $`z`$.

## Practice

1. How large is $`r`$ for the point $`(1, 2, 2)`$?
2. A point has $`r = 4`$ and $`p = 60°`$. How high is it?
3. How large is the volume of a ball with the radius 3?
4. Integrate $`x^2 + y^2 + z^2`$ over the ball with the radius 1.
5. How large is the volume of a half ball with the radius 2?
6. How large is the ice cream cone with $`p \le \frac{\pi}{3}`$ and $`r \le 3`$?
7. How far are the points of a ball with the radius 4 from its middle, on average?
8. A ball of gas has the radius 2 and the density $`\frac{1}{r^2}`$. How large is its mass?
9. Which surface is $`p = \frac{\pi}{2}`$?

:::solution Answers
1. $`3`$. $`\sqrt{1 + 4 + 4}`$
2. $`2`$. $`4\cos 60°`$
3. $`36\pi`$. $`\frac{4\pi}{3} \cdot 27`$
4. $`\frac{4\pi}{5}`$. $`4\pi \int_0^1 r^2 \cdot r^2 \, dr`$
5. $`\frac{16\pi}{3}`$. $`p`$ goes from 0 to $`\frac{\pi}{2}`$: $`2\pi \cdot 1 \cdot \frac{8}{3}`$
6. $`9\pi`$. $`2\pi \cdot \left(1 - \frac{1}{2}\right) \cdot 9`$
7. $`3`$. $`4\pi \int_0^4 r^3 \, dr = 256\pi`$, divided by the volume $`\frac{256\pi}{3}`$
8. $`8\pi`$. $`4\pi \int_0^2 \frac{1}{r^2} \cdot r^2 \, dr`$. In the middle, the density is endless, but the mass isn't.
9. The plane $`z = 0`$. It's the plane of the equator.
:::

## Self-check

> [!CHECK]
> - From where is each of the two angles measured?
> - Why is there a sine in the factor?
> - Which integral is left if everything only depends on $`r`$?

## Checkpoint

$`r`$ for polar, $`r^2 \sin p`$ for spherical: these factors look like tricks for special cases. They're not. One rule makes all of them, and any others you'll ever need: [MV46](/tracks/multivariable-calculus/mv46-the-stretching-factor).
