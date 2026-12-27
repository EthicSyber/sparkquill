---
title: "TR65: Hearts, roses and spirals"
group: "Unit 6: Vectors and polar form"
summary: Three short equations that would be a nightmare with x and y.
---
## What you'll learn

- how to draw a polar curve point by point
- where hearts, roses and spirals come from
- how to count the petals before you draw

## A heart

Take $`r = 1 + \cos\theta`$. To draw it, ask in each direction how far to go:

| Direction | 0° | 60° | 90° | 120° | 180° |
|---|---|---|---|---|---|
| Distance | 2 | 1.5 | 1 | 0.5 | 0 |

From 180° to 360°, the same distances come back in the opposite order, because the cosine is the same above and below the axis. So the lower half is the mirror image of the upper one:

```graph
alt: A grid of circles and rays with the curve r = a + cos t. At a = 1 it is a heart with its dent in the center. For smaller a it gets a small loop inside, for larger a the dent disappears.
title: r = a + cos t
grid: polar
x: -3..3
y: -3..3
xstep: 1
slider a = 1 (0..2 step 0.25)
r = a + cos(t)
```

That's a **cardioid**, which means heart-shaped. You can see one in a cup of coffee when the sun shines into it from the side. Many microphones listen with this pattern: twice as far to the front, and not at all to the back, where the singer's audience is.

With the slider, make $`a`$ smaller than 1. Then $`r`$ becomes negative for some directions, and the curve goes backwards through the center. That's where the inner loop comes from.

## A rose

Now let the distance follow a faster wave: $`r = 3\cos 2\theta`$.

```graph
alt: A grid of circles and rays with the curve r = 3 cos(n t). It is a flower with petals of the length 3. For odd n it has n petals, and for even n it has twice as many.
title: r = 3 cos(n t)
grid: polar
x: -4..4
y: -4..4
xstep: 1
slider n = 2 (1..8 step 1)
r = 3*cos(n*t)
```

Every top of the wave is a petal, and so is every bottom, because a negative distance is drawn on the other side. In one turn, $`\cos n\theta`$ has $`n`$ tops and $`n`$ bottoms. Count the petals for a few values of $`n`$:

> **$`r = a\cos n\theta`$ is a rose with petals of the length $`a`$. If $`n`$ is even, there are $`2n`$ petals. If it's odd, there are only $`n`$.**

Why that? For an odd $`n`$, each bottom lands exactly on a petal that is there already, so the flower is drawn twice. For an even $`n`$, the bottoms fall into the gaps.

> [!PITFALL]
> $`r = 3\cos 2\theta`$ has four petals, not two. And a rose with six petals doesn't exist among these: $`n = 3`$ gives three, and $`n = 6`$ gives twelve.

## A spiral

What if the distance simply grows with the angle, as in $`r = \frac{\theta}{2\pi}`$, with $`\theta`$ in radians? After each full turn, you're 1 further out. This is the **spiral of Archimedes**: the groove of a record, a rolled carpet, a garden hose on the ground.

```graph
alt: A grid of circles and rays with a spiral that starts in the center and moves out by the same distance on every turn. It makes four turns.
title: One further out on every turn
grid: polar
x: -5..5
y: -5..5
xstep: 1
slider n = 4 (1..5 step 1)
r = t/(2pi) for t in 0..2pi*n
```

The gaps between the turns are all the same. In a snail's shell, they aren't: there the distance grows by the same **factor** on each turn, as in $`r = 2^\theta`$. You know this difference from sequences ([AT52](/tracks/algebra-2/at52-the-same-factor)).

## Practice

1. How far from the center is $`r = 1 + \cos\theta`$ in the direction 90°?
2. In which direction, from 0° to 360°, does the curve $`r = 1 + \cos\theta`$ touch the center?
3. What's the greatest distance of $`r = 3 + 2\cos\theta`$ from the center?
4. What's the smallest distance of $`r = 3 + 2\cos\theta`$ from the center?
5. How many petals does $`r = 2\cos 3\theta`$ have?
6. How many petals does $`r = 2\cos 4\theta`$ have?
7. How long are the petals of $`r = 5\sin 2\theta`$?
8. At which angle does $`r = 4\cos 2\theta`$ pass through the center for the first time, from 0° on?
9. A carpet of 2 cm is rolled up tightly, so $`r = \frac{2\theta}{2\pi}`$. How far out is it after 15 turns, in centimeters?

:::solution Answers
1. $`1`$
2. $`180^\circ`$. There, the cosine is -1.
3. $`5`$, at 0°.
4. $`1`$, at 180°.
5. $`3`$, because 3 is odd.
6. $`8`$, because 4 is even.
7. $`5`$. The sine only turns the flower.
8. $`45^\circ`$, because $`\cos 90^\circ = 0`$.
9. $`30`$, 2 for each turn.
:::

## Self-check

> [!CHECK]
> - How do you draw a polar curve by hand?
> - What happens where $`r`$ is negative?
> - When does a rose have $`2n`$ petals?

## Checkpoint

There's one more plane full of points with a distance and an angle. You've been there before: the plane of the complex numbers. [TR66](/tracks/trigonometry/tr66-polar-form).
