---
title: "TR8: The tangent on the circle"
group: "Unit 1: Angles and the unit circle"
summary: The tangent is the slope of the terminal side. Where the side is upright, there is none.
---
## What you'll learn

- two pictures of the tangent on the circle
- where the tangent has no value
- why it repeats after half a turn already

## A slope

For every angle, the tangent is the sine divided by the cosine:

```math
\tan \theta = \frac{\sin \theta}{\cos \theta} = \frac{y}{x}
```

That's up over right, from the origin to the point. So the tangent is the **slope** of the terminal side ([AL12](/tracks/algebra/al12-slope)).

- 45° rises 1 for every 1 to the right, so $`\tan 45^\circ = 1`$.
- 0° is level, so $`\tan 0^\circ = 0`$.
- 135° falls, so the tangent is negative: $`\tan 135^\circ = -1`$.

## A length

There's a second picture, and it explains the name. Draw the upright line at $`x = 1`$. It touches the circle at $`(1, 0)`$, so it's a **tangent** ([GE45](/tracks/geometry/ge45-tangents)). Extend the terminal side until it meets this line. Going 1 to the right, a line with the slope $`m`$ rises by $`m`$. So they meet at the height $`\tan \theta`$.

```graph
alt: The unit circle and the upright line that touches it on the right. The line through the origin and the point on the circle meets the upright line at the height of the tangent. A slider changes the angle.
title: Where they meet
size: equal
x: -2.6..2.6
y: -3..3
xstep: 1
ystep: 1
slider w = 50 (-70..250 step 5)
circle (0, 0) 1
x = 1
dashed line (0, 0) (cos(w°), sin(w°))
vector (0, 0) (cos(w°), sin(w°))
segment (1, 0) (1, tan(w°))
point (1, tan(w°)) "tan"
show "Angle" = w
show "tan" = tan(w°)
```

Move toward 90°. The meeting point shoots up without end. At 90° itself, the side is parallel to the upright line, and they never meet.

> **The tangent has no value where the cosine is 0:** at $`\frac{\pi}{2}`$, at $`\frac{3\pi}{2}`$, and half a turn further each time.

So the domain of the tangent is all numbers except $`\frac{\pi}{2} + n\pi`$, with a whole number $`n`$. And its range is **all** real numbers, because the meeting point can be at any height. The tangent isn't held between -1 and 1.

## Half a turn is enough

Turn the terminal side by 180°. It points the opposite way, but it lies on the same line, with the same slope. Both coordinates change their sign, and in the fraction that cancels:

```math
\tan(\theta + \pi) = \frac{-\sin \theta}{-\cos \theta} = \tan \theta
```

So the tangent repeats after $`\pi`$ already, and not only after $`2\pi`$.

*What is $`\tan \frac{7\pi}{6}`$?* Half a turn less is $`\frac{\pi}{6}`$, with the same tangent:

```math
\tan \frac{7\pi}{6} = \tan \frac{\pi}{6} = \frac{\sqrt{3}}{3}
```

*For which angles from 0 up to $`2\pi`$ is $`\tan \theta = -1`$?* The size belongs to $`\frac{\pi}{4}`$. The slope is negative in the second and fourth quadrant: $`\frac{3\pi}{4}`$, and half a turn later $`\frac{7\pi}{4}`$.

> [!NOTE]
> A road sign with "12%" gives a tangent: 12 m up for 100 m on the level. A slope of 100% is 45°, and not a wall.

## Practice

1. What is $`\tan 225^\circ`$?
2. What is $`\tan \frac{2\pi}{3}`$?
3. What is $`\tan \pi`$?
4. What is $`\tan \frac{11\pi}{6}`$?
5. At which angle from 0 up to $`\pi`$ has the tangent no value?
6. The terminal side of $`\theta`$ goes through $`(-2, 6)`$. What is $`\tan \theta`$?
7. For which $`\theta`$ from 0 up to $`2\pi`$ is $`\tan \theta = \sqrt{3}`$?
8. For which $`\theta`$ from 0 up to $`2\pi`$ is $`\tan \theta = 0`$?
9. $`\sin \theta = -\frac{3}{5}`$ and $`\cos \theta = \frac{4}{5}`$. What is $`\tan \theta`$?
10. Can $`\tan \theta`$ be 1000?

:::solution Answers
1. $`1`$. It's 45° and half a turn.
2. $`-\sqrt{3}`$
3. $`0`$. The side is level.
4. $`-\frac{\sqrt{3}}{3}`$
5. $`\frac{\pi}{2}`$. There the cosine is 0.
6. $`-3`$, from $`\frac{6}{-2}`$.
7. $`\theta = \frac{\pi}{3} \text{ or } \theta = \frac{4\pi}{3}`$. They're half a turn apart.
8. $`\theta = 0 \text{ or } \theta = \pi`$
9. $`-\frac{3}{4}`$. The 5 cancels.
10. Yes, close to 90°. The slope can be as large as you like.
:::

## Self-check

> [!CHECK]
> - What does the tangent say about the terminal side?
> - Why is there no $`\tan 90^\circ`$?
> - After which turn does the tangent repeat, and why?

## Checkpoint

Three ratios have names so far. A triangle has six: [TR9](/tracks/trigonometry/tr09-three-upside-down).
