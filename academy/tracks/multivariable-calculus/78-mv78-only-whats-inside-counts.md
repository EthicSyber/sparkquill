---
title: "MV78: Only what's inside counts"
group: "Unit 5: Flux and the big theorems"
summary: Charges and planets: why a whole ball pulls like a single point.
---
## What you'll learn

- why the flux of a charge is the same through every balloon around it
- where the square in the law of gravity comes from
- what happens inside of a planet

## The field of a point

A lamp shines in all directions. At twice the distance, the light is spread over four times the area. So it's only a quarter as bright. Gravity and electric charges work the same way. Their field points away from the middle, or to it, with the strength $`\frac{1}{r^2}`$:

```math
\vec{E} = \frac{1}{r^3}(x, y, z), \qquad r = \sqrt{x^2 + y^2 + z^2}
```

Its divergence is 0 everywhere, except at the origin. There, it has a hole.

On a sphere around the origin, the field points straight out, with the strength $`\frac{1}{r^2}`$. The area is $`4\pi r^2`$. So the flux is $`4\pi`$, for **every** radius.

## Any balloon

Now take a closed surface that's all bent. If the origin is inside, put a small sphere around it. Between the two, the divergence is 0. So what leaves the small sphere also leaves the large surface:

> **The flux of $`\vec{E}`$ out of a closed surface is $`4\pi`$ if the origin is inside, and $`0`$ if it's outside.**

```graph
alt: Arrows that point away from the origin and get shorter very quickly. One closed line runs around the origin, another one next to it.
title: Seen from the side: around the charge, and next to it
x: -3.6..3.6
y: -2.6..2.6
size: equal
arrows (x/(x^2 + y^2 + 0.1)^(3/2), y/(x^2 + y^2 + 0.1)^(3/2))
curve ((1.5 + 0.3cos(3t))*cos(t), (1.5 + 0.3cos(3t))*sin(t)) for t in 0..2pi "4π"
curve (2.7 + 0.6cos(t), 1.4 + 0.6sin(t)) for t in 0..2pi "0"
hollow point (0, 0)
```

It's the trick with the hole from [MV68](/tracks/multivariable-calculus/mv68-loops-with-holes), one dimension higher. With several charges, each one inside counts, with its size. The ones outside don't count at all. What comes in from them goes out again. Physicists call this **Gauss's law**.

## A planet is a point

The Earth isn't a point. Do we have to add up the pull of every stone? Newton needed a long proof to show what comes out. With Gauss, it's short.

Put a sphere with the radius $`r`$ around the planet. Because the planet is round, its pull $`g`$ is the same everywhere on this sphere, straight in. So the flux is $`g \cdot 4\pi r^2`$. But the flux only depends on the mass inside. So it's the same as if the whole mass were in the middle.

**And inside?** Dig a tunnel to half the radius. The shell above you doesn't count any more! Only the ball below you pulls, and it has an eighth of the mass, if the planet is equally dense everywhere. You're twice as close, which makes it four times stronger. Together, that's half of the pull at the surface. In the middle, you'd float.

> [!PITFALL]
> $`4\pi`$ or $`0`$ needs a **closed** surface. Through one side of a cube around the charge goes only a part of it. If the charge is in the middle, that's a sixth.

> [!TIP]
> `divergence((x/(x^2+y^2+z^2)^(3/2), y/(x^2+y^2+z^2)^(3/2), z/(x^2+y^2+z^2)^(3/2)))` ([try it](/math#divergence%28%28x%2F%28x%5E2%2By%5E2%2Bz%5E2%29%5E%283%2F2%29%2C%20y%2F%28x%5E2%2By%5E2%2Bz%5E2%29%5E%283%2F2%29%2C%20z%2F%28x%5E2%2By%5E2%2Bz%5E2%29%5E%283%2F2%29%29%29)) gives 0, wherever the field has a value.

## Practice

$`\vec{E}`$ is the field of the point above. How much flows out?

1. $`\vec{E}`$ and the sphere around the origin with the radius 3?
2. $`\vec{E}`$ and a cube with the origin inside?
3. $`\vec{E}`$ and a sphere with the radius 1 around $`(5, 0, 0)`$?
4. $`5\vec{E} + (x, y, z)`$ and the unit sphere?
5. A charge 3 sits at the origin, and a charge $`-1`$ at $`(1, 0, 0)`$. Out of the sphere around the origin with the radius 2?
6. The same two charges, and the sphere around the origin with the radius $`\frac{1}{2}`$?
7. You go twice as close to a charge. How many times stronger is its field?
8. $`\vec{E}`$ through the upper half of a sphere around the origin?
9. In a planet that's equally dense everywhere, you're at a third of the radius. Which part of the pull at the surface do you feel?

:::solution Answers
1. $`4\pi`$
2. $`4\pi`$. The shape doesn't matter.
3. $`0`$. The origin is outside.
4. $`24\pi`$. $`5 \cdot 4\pi + 3 \cdot \frac{4\pi}{3}`$
5. $`8\pi`$. $`(3 - 1) \cdot 4\pi`$
6. $`12\pi`$. Only the 3 is inside.
7. $`4`$
8. $`2\pi`$. Half of the sphere
9. $`\frac{1}{3}`$. A 27th of the mass, but 9 times stronger
:::

## Self-check

> [!CHECK]
> - Why is the flux the same for every sphere around the charge?
> - What do charges outside of the surface contribute?
> - Why don't you feel the shell above you in a tunnel?

## Checkpoint

Green, Stokes, Gauss, and the main theorem of calculus. Did you notice that they all say the same? [MV79](/tracks/multivariable-calculus/mv79-one-theorem-for-all).
