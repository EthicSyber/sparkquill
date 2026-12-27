---
title: "TR66: Polar form"
group: "Unit 6: Vectors and polar form"
summary: A complex number is a point in a plane. So it has a second address, too.
---
## What you'll learn

- how to write a complex number with its size and its angle
- how to change between the two forms
- what each form is good for

## A number with a direction

In [AT19](/tracks/algebra-2/at19-a-plane-of-numbers), you put the number $`a + bi`$ at the point $`(a, b)`$. Its distance from 0 was the absolute value, $`|a + bi| = \sqrt{a^2 + b^2}`$. Now you also know what to do with the angle.

Call the distance $`r`$ and the angle $`\theta`$. Then the point is $`r\cos\theta`$ across and $`r\sin\theta`$ up. As a number:

```math
z = r(\cos\theta + i\sin\theta)
```

That's the **polar form**. The size $`r = |z|`$ is never negative here, and $`\theta`$ is called the **argument** of $`z`$, or simply its angle.

```graph
alt: The complex plane with an arrow from 0 to the point z. Sliders change its size r and its angle w. The real part and the imaginary part are shown.
title: Size r, angle w
x: -6..6
y: -5..5
xstep: 1
ystep: 1
size: equal
slider r = 4 (0.5..5 step 0.5)
slider w = 60 (0..360 step 15)
vector (0, 0) (r*cos(w°), r*sin(w°)) "z"
dashed segment (r*cos(w°), 0) (r*cos(w°), r*sin(w°))
show "real part" = r*cos(w°)
show "imaginary part" = r*sin(w°)
```

## Into polar form

*Write $`-2 + 2\sqrt{3}i`$ in polar form.* First the size:

```math
r = \sqrt{(-2)^2 + (2\sqrt{3})^2} = \sqrt{4 + 12} = 4
```

Then the angle. The point is to the left and up, so it's in the second quadrant:

```math
\tan^{-1} \frac{2\sqrt{3}}{-2} = -60^\circ
```

The calculator is in the wrong half again, so $`\theta = -60^\circ + 180^\circ = 120^\circ`$. The polar form is $`4(\cos 120^\circ + i\sin 120^\circ)`$.

Some numbers don't need any formula. Where do they lie?

| Number | Size | Angle |
|---|---|---|
| $`5`$ | 5 | 0° |
| $`3i`$ | 3 | 90° |
| $`-2`$ | 2 | 180° |
| $`-i`$ | 1 | 270° |

> [!PITFALL]
> $`-2`$ has the size 2 and the angle 180°. A minus in front isn't allowed in polar form. It goes into the angle.

## And back

Work out the cosine and the sine, and multiply:

```math
6(\cos 150^\circ + i\sin 150^\circ) = 6 \cdot \left(-\frac{\sqrt{3}}{2} + \frac{1}{2}i\right) = -3\sqrt{3} + 3i
```

## Which one when?

- To **add**, you want $`a + bi`$. Real parts together, imaginary parts together.
- To **multiply**, you want the polar form. The next lesson shows why.

> [!TIP]
> [`polar(-2 + 2sqrt(3)i)`](/math#polar%28-2%20+%202sqrt%283%29i%29) works it out with steps. The angle comes in radians, and the note says it in degrees.

## Practice

Give angles from 0° to 360°.

1. What's the size of $`1 - \sqrt{3}i`$?
2. What's the angle of $`1 - \sqrt{3}i`$?
3. What's the angle of $`-3 + 4i`$, to one decimal?
4. What's the angle of $`-7`$?
5. Write $`4(\cos 90^\circ + i\sin 90^\circ)`$ as $`a + bi`$.
6. Write $`2(\cos 225^\circ + i\sin 225^\circ)`$ as $`a + bi`$.
7. Write $`2 + 2i`$ in polar form.
8. Write $`-3i`$ in polar form.
9. What's the size of $`\cos 77^\circ + i\sin 77^\circ`$?

:::solution Answers
1. $`2`$, from $`\sqrt{1 + 3}`$.
2. $`300^\circ`$. It's in the fourth quadrant.
3. $`126.9^\circ`$, as for the arrow $`(-3, 4)`$.
4. $`180^\circ`$
5. $`4i`$
6. $`-\sqrt{2} - \sqrt{2}i`$
7. $`2\sqrt{2}(\cos 45^\circ + i\sin 45^\circ)`$
8. $`3(\cos 270^\circ + i\sin 270^\circ)`$
9. $`1`$. Sine and cosine of the same angle are a point on the unit circle.
:::

## Self-check

> [!CHECK]
> - What do $`r`$ and $`\theta`$ mean in the plane?
> - Why can't you write $`-2(\cos 0^\circ + i\sin 0^\circ)`$ and call it a polar form?
> - Which form do you want for adding?

## Checkpoint

You learned in algebra 2 that multiplying turns and stretches. Now you can see exactly by how much: [TR67](/tracks/trigonometry/tr67-angles-add).
