---
title: "TR6: The angle to the axis"
group: "Unit 1: Angles and the unit circle"
summary: Every angle has a sharp partner in the first quadrant. It has the same sine and cosine, except for the signs.
---
## What you'll learn

- what a reference angle is, and how to find it
- how to work out any sine, cosine or tangent from a sharp angle
- three steps that always work

## Four points, one rectangle

Take the point at 30°, and mirror it across both axes. You get four points on the circle: at 30°, 150°, 210° and 330°. They're the corners of a rectangle, so their coordinates are the same numbers, except for the signs.

```graph
alt: The unit circle with a rectangle inside. Its corners are the points at an angle, and its mirror images in the other three quadrants. A slider changes the angle from 5 to 85 degrees.
title: Mirrored twice
size: equal
x: -1.6..1.6
y: -1.3..1.3
xstep: 1
ystep: 1
slider w = 30 (5..85 step 5)
circle (0, 0) 1
polygon (cos(w°), sin(w°)) (-cos(w°), sin(w°)) (-cos(w°), -sin(w°)) (cos(w°), -sin(w°))
dashed segment (cos(w°), sin(w°)) (-cos(w°), -sin(w°))
dashed segment (-cos(w°), sin(w°)) (cos(w°), -sin(w°))
show "1st quadrant" = w
show "2nd" = 180 - w
show "3rd" = 180 + w
show "4th" = 360 - w
```

The sharp angle between the terminal side and the **x-axis** is called the **reference angle**. All four corners have the same one, 30°.

| Quadrant | Reference angle, in degrees | In radians |
|---|---|---|
| first | $`\theta`$ itself | $`\theta`$ itself |
| second | $`180^\circ - \theta`$ | $`\pi - \theta`$ |
| third | $`\theta - 180^\circ`$ | $`\theta - \pi`$ |
| fourth | $`360^\circ - \theta`$ | $`2\pi - \theta`$ |

You can always see it: how far is it to the x-axis, by the shorter way?

> [!PITFALL]
> It's always the angle to the **x**-axis, never to the y-axis. For 100°, it's 80°, and not 10°.

## Three steps

> 1. **Where?** Take full turns away, and find the quadrant.
> 2. **How large?** Find the reference angle, and take its sine or cosine.
> 3. **Which sign?** The quadrant decides.

*$`\cos 210^\circ`$:* the third quadrant, $`210 - 180 = 30`$, and on the left the cosine is negative.

```math
\cos 210^\circ = -\cos 30^\circ = -\frac{\sqrt{3}}{2}
```

*$`\sin 315^\circ`$:* the fourth quadrant, $`360 - 315 = 45`$, and below the axis the sine is negative.

```math
\sin 315^\circ = -\sin 45^\circ = -\frac{\sqrt{2}}{2}
```

*$`\sin \frac{2\pi}{3}`$:* the second quadrant, $`\pi - \frac{2\pi}{3} = \frac{\pi}{3}`$, and above the axis the sine is positive.

```math
\sin \frac{2\pi}{3} = \sin \frac{\pi}{3} = \frac{\sqrt{3}}{2}
```

*$`\tan 840^\circ`$:* first $`840^\circ - 2 \cdot 360^\circ = 120^\circ`$. That's the second quadrant, with the reference angle 60° and a negative tangent.

```math
\tan 840^\circ = \tan 120^\circ = -\tan 60^\circ = -\sqrt{3}
```

> [!TIP]
> `unitcircle(210°)` in the [math tools](/math) shows all three steps, and the point.

It works for any angle, not only the nice ones. $`\sin 160^\circ`$ is $`\sin 20^\circ`$, whatever that is. So tables of sines, in the days before calculators, only had to go up to 90°.

## Practice

For 1 to 4, find the reference angle.

1. $`135^\circ`$
2. $`285^\circ`$
3. $`\frac{7\pi}{6}`$
4. $`-200^\circ`$
5. What is $`\sin 150^\circ`$?
6. What is $`\cos 225^\circ`$?
7. What is $`\tan 300^\circ`$?
8. What is $`\cos \frac{11\pi}{6}`$?
9. What is $`\sin(-120^\circ)`$?
10. $`\sin 25^\circ \approx 0.423`$. What is $`\sin 205^\circ`$, to three decimals?

:::solution Answers
1. $`45^\circ`$
2. $`75^\circ`$
3. $`\frac{\pi}{6}`$
4. $`20^\circ`$. The angle is coterminal with 160°, in the second quadrant.
5. $`\frac{1}{2}`$. The reference angle is 30°, above the axis.
6. $`-\frac{\sqrt{2}}{2}`$. The reference angle is 45°, on the left.
7. $`-\sqrt{3}`$. The reference angle is 60°, in the fourth quadrant.
8. $`\frac{\sqrt{3}}{2}`$. The reference angle is $`\frac{\pi}{6}`$, on the right.
9. $`-\frac{\sqrt{3}}{2}`$. It ends at 240°, in the third quadrant, with the reference angle 60°.
10. $`-0.423`$. The reference angle is $`205 - 180 = 25`$ degrees, below the axis.
:::

## Self-check

> [!CHECK]
> - To which axis do you measure the reference angle?
> - What do four angles with the same reference angle have in common?
> - What are the three steps?

## Checkpoint

With three sharp angles and three steps, you can fill the whole circle: [TR7](/tracks/trigonometry/tr07-the-circle-by-heart).
