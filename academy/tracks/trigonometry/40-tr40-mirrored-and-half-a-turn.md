---
title: "TR40: Mirrored, and half a turn"
group: "Unit 4: Inverse functions and equations"
summary: The second angle of a cosine is the first one with a minus. For the tangent, one line does it all.
---
## What you'll learn

- how to find every solution of $`\cos x = c`$
- how to find every solution of $`\tan x = c`$
- how the three recipes differ

## The cosine: up and down

*Solve $`\cos x = \frac{1}{2}`$.* On the unit circle, you look for the points that are $`\frac{1}{2}`$ across. One is above the axis, and one is below it:

```graph
alt: A unit circle with an upright dashed line. It meets the circle at two points, one above and one below the axis. A slider moves the line, and both angles are shown in degrees.
title: The points with the cosine c
size: equal
x: -1.6..1.6
y: -1.3..1.3
xstep: 1
ystep: 1
slider c = 0.5 (-1..1 step 0.1)
circle (0, 0) 1
dashed line (c, 0) (c, 1)
point P = (c, sqrt(1 - c^2))
point Q = (c, -sqrt(1 - c^2))
segment (0, 0) P
segment (0, 0) Q
show "Angle of P in degrees" = acos(c)*180/pi
show "Angle of Q in degrees" = -acos(c)*180/pi
```

The two are mirror images, so their angles are $`\frac{\pi}{3}`$ and $`-\frac{\pi}{3}`$:

```math
\begin{aligned}
\cos x &= \frac{1}{2} \\
x &= \frac{\pi}{3} + 2\pi n && \text{above the axis} \\
x &= -\frac{\pi}{3} + 2\pi n && \text{below it}
\end{aligned}
```

People often write both in one line, with the sign $`\pm`$, "plus or minus": $`x = \pm\frac{\pi}{3} + 2\pi n`$.

**These are all solutions of $`\cos x = c`$:**

```math
x = \cos^{-1} c + 2\pi n \qquad x = -\cos^{-1} c + 2\pi n
```

If you'd rather have a positive angle, go a full turn further: $`-\frac{\pi}{3} + 2\pi = \frac{5\pi}{3}`$. It's the same point, so $`\frac{5\pi}{3} + 2\pi n`$ describes the same solutions.

## The tangent: one line is enough

*Solve $`\tan x = 1`$.* The tangent is the slope of the line through the origin ([TR8](/tracks/trigonometry/tr08-tangent-on-the-circle)), and that line meets the circle on both sides, half a turn apart. So half turns are enough:

```math
\begin{aligned}
\tan x &= 1 \\
x &= \frac{\pi}{4} + \pi n && \text{half turns}
\end{aligned}
```

**These are all solutions of $`\tan x = c`$:**

```math
x = \tan^{-1} c + \pi n
```

There's always a solution, whatever $`c`$ is.

## The three recipes

| Equation | First angle | Second angle | Then |
|---|---|---|---|
| $`\sin x = c`$ | $`\sin^{-1} c`$ | $`\pi`$ minus the first | full turns |
| $`\cos x = c`$ | $`\cos^{-1} c`$ | minus the first | full turns |
| $`\tan x = c`$ | $`\tan^{-1} c`$ | not needed | **half** turns |

Don't learn the table by heart. Picture the circle: the same height is to the left and right, the same "across" is above and below, and the same slope is on the opposite side.

> [!PITFALL]
> $`\cos x = 0`$ has the two angles $`\frac{\pi}{2}`$ and $`-\frac{\pi}{2}`$. They're half a turn apart, so you can write $`x = \frac{\pi}{2} + \pi n`$. That's allowed **only** because the points are opposite each other. For $`\cos x = \frac{1}{2}`$, half turns would be wrong.

## The ones upside down

For $`\sec x`$, $`\csc x`$ and $`\cot x`$, turn both sides over ([TR9](/tracks/trigonometry/tr09-three-upside-down)). $`\sec x = 2`$ says the same as $`\cos x = \frac{1}{2}`$, and you know that one already.

## Practice

Find **all** solutions, with $`n`$ for any whole number.

1. Find all solutions of $`\cos x = \frac{\sqrt{3}}{2}`$.
2. Find all solutions of $`\cos x = -\frac{\sqrt{2}}{2}`$.
3. Find all solutions of $`\cos x = 1`$.
4. Find all solutions of $`\tan x = \sqrt{3}`$.
5. Find all solutions of $`\tan x = -1`$.
6. Find all solutions of $`\tan x = 5`$.
7. Find all solutions of $`\cos x = \frac{1}{4}`$.
8. Find all solutions of $`\sec x = -2`$.
9. Find all solutions of $`\cot x = \sqrt{3}`$.

:::solution Answers
1. $`x = \frac{\pi}{6} + 2\pi n`$ or $`x = -\frac{\pi}{6} + 2\pi n`$
2. $`x = \frac{3\pi}{4} + 2\pi n`$ or $`x = -\frac{3\pi}{4} + 2\pi n`$
3. $`x = 2\pi n`$
4. $`x = \frac{\pi}{3} + \pi n`$
5. $`x = -\frac{\pi}{4} + \pi n`$
6. $`x = \tan^{-1} 5 + \pi n`$
7. $`x = \cos^{-1}\frac{1}{4} + 2\pi n`$ or $`x = -\cos^{-1}\frac{1}{4} + 2\pi n`$
8. $`x = \frac{2\pi}{3} + 2\pi n`$ or $`x = -\frac{2\pi}{3} + 2\pi n`$, from $`\cos x = -\frac{1}{2}`$.
9. $`x = \frac{\pi}{6} + \pi n`$, from $`\tan x = \frac{\sqrt{3}}{3}`$.
:::

## Self-check

> [!CHECK]
> - Where's the second angle for the cosine, and where for the sine?
> - Why do half turns fit the tangent?
> - What do you do with $`\sec x = 2`$?

## Checkpoint

Most tasks don't want all the solutions, but those in one stretch. And what if there's a $`2x`$ inside? [TR41](/tracks/trigonometry/tr41-more-turns-inside).
