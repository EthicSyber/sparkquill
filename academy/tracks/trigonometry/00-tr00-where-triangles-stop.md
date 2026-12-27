---
title: "TR0: Where triangles stop"
group: "Unit 1: Angles and the unit circle"
summary: Sine, cosine and tangent come from right triangles. A turning wheel needs more than that.
---
## What you'll learn

- what you bring along from geometry
- the ratios of three angles, by heart
- why a right triangle isn't enough

## What you bring along

In a right triangle, one sharp angle $`A`$ fixes the ratios of the sides ([GE38](/tracks/geometry/ge38-sine-cosine-tangent)):

| Name | Ratio |
|---|---|
| sine | $`\sin A = \frac{\text{opposite}}{\text{hypotenuse}}`$ |
| cosine | $`\cos A = \frac{\text{adjacent}}{\text{hypotenuse}}`$ |
| tangent | $`\tan A = \frac{\text{opposite}}{\text{adjacent}}`$ |

You've used them to find sides and angles of right triangles. In this track, they become **functions**: an angle goes in, a number comes out, just as in [AT0](/tracks/algebra-2/at00-what-a-function-is).

## Three angles by heart

Two triangles give you exact values ([GE37](/tracks/geometry/ge37-two-special-triangles)). Half of a square has the legs 1 and 1 and the hypotenuse $`\sqrt{2}`$. Half of an equilateral triangle has the sides 1, $`\sqrt{3}`$ and 2.

| Angle | sin | cos | tan |
|---|---|---|---|
| 30° | $`\frac{1}{2}`$ | $`\frac{\sqrt{3}}{2}`$ | $`\frac{\sqrt{3}}{3}`$ |
| 45° | $`\frac{\sqrt{2}}{2}`$ | $`\frac{\sqrt{2}}{2}`$ | $`1`$ |
| 60° | $`\frac{\sqrt{3}}{2}`$ | $`\frac{1}{2}`$ | $`\sqrt{3}`$ |

There's a pattern that makes the sines easy to remember. Write 1, 2 and 3 under a root, and divide by 2:

```math
\sin 30^\circ = \frac{\sqrt{1}}{2} \qquad \sin 45^\circ = \frac{\sqrt{2}}{2} \qquad \sin 60^\circ = \frac{\sqrt{3}}{2}
```

The cosines are the same numbers in the opposite order. And the tangent is always the sine divided by the cosine, because the hypotenuse cancels:

```math
\tan 60^\circ = \frac{\sin 60^\circ}{\cos 60^\circ} = \frac{\sqrt{3}}{2} \div \frac{1}{2} = \sqrt{3}
```

## A wheel

*A Ferris wheel has a radius of 10 m. You start level with its center and turn by 30°. How far above the center are you?*

Draw the triangle: the hypotenuse is the radius, and the height is opposite the angle.

```math
h = 10 \cdot \sin 30^\circ = 10 \cdot \frac{1}{2} = 5
```

After 60° it's $`10 \cdot \sin 60^\circ \approx 8.66`$ m. Move the slider and watch:

```graph
alt: A wheel with the radius 10. A slider turns a seat from the level start by 0 to 360 degrees. A dashed line leads from the seat straight down or up to the level of the center. The height above the center is shown.
title: Round and round
grid: none
x: -14..14
y: -12..12
slider w = 30 (0..360 step 10)
point O = (0, 0)
point P = (10*cos(w°), 10*sin(w°))
circle O 10
dashed segment (-13, 0) (13, 0)
segment O P
dashed segment P (10*cos(w°), 0)
show "Turned by" = w
show "Height above the center" = 10*sin(w°)
```

But the wheel doesn't stop at 90°. After 120° you're still above the center, and after 200° you're below it. No right triangle has an angle of 120°, so the old definition has nothing to say.

The height is there all the same. Everybody on the wheel can see it. So we need a definition of the sine that works for **every** angle, and that says the same as before for the sharp ones. That's what this unit is about.

> [!NOTE]
> Wheels are only the beginning. Whatever repeats goes in circles in this sense: tides, sound, alternating current, the length of the days.

## Practice

Give exact values, with roots and fractions.

1. What is $`\sin 60^\circ`$?
2. What is $`\cos 45^\circ`$?
3. What is $`\tan 30^\circ`$?
4. What is $`\sin 30^\circ + \cos 60^\circ`$?
5. What is $`\sin 45^\circ \cdot \cos 45^\circ`$?
6. A ladder of 6 m makes an angle of 60° with the ground. How high does it reach, in meters?
7. A Ferris wheel has a radius of 20 m. How far above its center are you after a turn of 45° from the level start?
8. The same wheel: how far above the center are you after 90°?
9. A right triangle has a leg of 5 opposite the angle of 30°. How long is the hypotenuse?
10. The wheel has turned by 150°. By its symmetry, after which sharp angle were you at the same height?

:::solution Answers
1. $`\frac{\sqrt{3}}{2}`$
2. $`\frac{\sqrt{2}}{2}`$
3. $`\frac{\sqrt{3}}{3}`$, from $`\frac{1}{2} \div \frac{\sqrt{3}}{2} = \frac{1}{\sqrt{3}}`$.
4. $`1`$, because both are $`\frac{1}{2}`$.
5. $`\frac{1}{2}`$, from $`\frac{\sqrt{2} \cdot \sqrt{2}}{4}`$.
6. $`3\sqrt{3}`$, from $`6 \cdot \sin 60^\circ`$. That's about 5.2 m.
7. $`10\sqrt{2}`$, from $`20 \cdot \sin 45^\circ`$. That's about 14.1 m.
8. $`20`$. You're at the top, a whole radius up.
9. $`10`$, because the leg opposite 30° is half the hypotenuse.
10. After $`30^\circ`$. The right half and the left half of the wheel are mirror images, and 150° is 30° before half a turn.
:::

## Self-check

> [!CHECK]
> - Which sides does the cosine compare?
> - How do you get the tangent from the sine and the cosine?
> - Why does the old definition fail for 120°?

## Checkpoint

Before the ratios can grow, the angles have to: [TR1](/tracks/trigonometry/tr01-angles-that-turn).
