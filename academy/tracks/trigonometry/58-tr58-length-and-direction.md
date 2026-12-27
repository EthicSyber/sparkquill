---
title: "TR58: Length and direction"
group: "Unit 6: Vectors and polar form"
summary: A cosine and a sine take an arrow apart. Pythagoras and a tangent put it back together.
---
## What you'll learn

- how to get the components from a length and an angle
- how to get the angle back from the components
- why the calculator is only right half of the time

## Take it apart

The **direction** of a vector is the angle from the positive x-axis, counterclockwise, as on the unit circle. There, the point at the angle $`\theta`$ is $`(\cos\theta, \sin\theta)`$ ([TR4](/tracks/trigonometry/tr04-the-unit-circle)). An arrow with the length 1 ends exactly there. If yours is longer, both parts grow with it:

```math
\vec{v} = (|\vec{v}|\cos\theta, |\vec{v}|\sin\theta)
```

```graph
alt: An arrow from the origin with a length and an angle from two sliders. Dashed lines show how far it goes across and up, and both components are shown as numbers.
title: Length r, direction w
x: -6..6
y: -5..5
xstep: 1
ystep: 1
size: equal
slider r = 5 (1..5 step 0.5)
slider w = 35 (0..360 step 5)
vector (0, 0) (r*cos(w°), r*sin(w°))
dashed segment (r*cos(w°), 0) (r*cos(w°), r*sin(w°))
dashed segment (0, 0) (r*cos(w°), 0)
show "across" = r*cos(w°)
show "up" = r*sin(w°)
```

*You kick a ball with 20 meters per second at an angle of 35°. How fast does it go forward, and how fast up?*

```math
\begin{aligned}
v_x &= 20\cos 35^\circ \approx 16.38 \\
v_y &= 20\sin 35^\circ \approx 11.47
\end{aligned}
```

The two together are more than 20, and that's fine: they aren't parts of a sum, but the sides of a right triangle.

## Put it back together

The length comes from Pythagoras. For the angle, divide up by across:

```math
\tan\theta = \frac{v_y}{v_x}
```

*Which direction has $`\vec{v} = (-3, 4)`$?* The calculator says

```math
\tan^{-1} \frac{4}{-3} \approx -53.1^\circ
```

That's an arrow down to the right. But $`(-3, 4)`$ goes **up to the left**! You know the reason from [TR36](/tracks/trigonometry/tr36-the-other-two-keys): $`\tan^{-1}`$ only gives angles between -90° and 90°. The tangent can't tell an arrow from its opposite, because $`\frac{4}{-3}`$ and $`\frac{-4}{3}`$ are the same number. The other direction is half a turn further:

```math
\theta \approx -53.1^\circ + 180^\circ = 126.9^\circ
```

> **If the first component is negative, add 180° to what $`\tan^{-1}`$ gives you.**

If the vector points to the right but down, the calculator's angle is negative. Add 360° if you want one from 0° to 360°. And if the first component is 0, you don't need any formula: the arrow points straight up or straight down.

> [!PITFALL]
> Always make a small sketch first. In which quadrant does the arrow end? Then you see at once whether the angle can be right.

> [!TIP]
> In the [math tools](/math#polar%28[-3,%204]%29), `polar([-3, 4])` gives you length and angle, with every step, and `frompolar(20, 35°)` goes the other way.

## Practice

Angles from 0° to 360°.

1. A vector has the length 10 and the direction 30°. What are its exact components?
2. A vector has the length 6 and the direction 120°. What are its exact components?
3. A vector has the length 8 and the direction 200°. What are its components, to two decimals?
4. Which direction does $`(1, 1)`$ have?
5. Which direction does $`(-2, 2\sqrt{3})`$ have?
6. Which direction does $`(5, -12)`$ have, to one decimal?
7. Which direction does $`(-4, -3)`$ have, to one decimal?
8. A kite flies on a straight string of 50 m, at an angle of 60°. How high is it above your hand, to two decimals?
9. A ball leaves your foot with 25 meters per second at 40°. How fast does it go forward, to two decimals?

:::solution Answers
1. $`(5\sqrt{3}, 5)`$
2. $`(-3, 3\sqrt{3})`$. It points to the left, so the first one is negative.
3. $`(-7.52, -2.74)`$
4. $`45^\circ`$
5. $`120^\circ`$. The calculator says -60°, but the arrow points to the left.
6. $`292.6^\circ`$. That's $`360^\circ - 67.4^\circ`$.
7. $`216.9^\circ`$. That's $`180^\circ + 36.9^\circ`$.
8. $`43.3`$, from $`50\sin 60^\circ`$.
9. $`19.15`$, from $`25\cos 40^\circ`$.
:::

## Self-check

> [!CHECK]
> - Which component goes with the cosine, and which with the sine?
> - When do you have to add 180°?
> - Why can the two components add up to more than the length?

## Checkpoint

One arrow is only the beginning. With components, you can calculate with them: [TR59](/tracks/trigonometry/tr59-add-arrows-stretch-arrows).
