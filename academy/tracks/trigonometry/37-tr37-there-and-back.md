---
title: "TR37: There and back"
group: "Unit 4: Inverse functions and equations"
summary: The inverse sine of a sine is often the angle you started with, but not always.
---
## What you'll learn

- which of the two orders always brings you back
- how to find $`\sin^{-1}(\sin x)`$ for any angle

## First the inverse, then the function

$`\sin^{-1} 0.4`$ is an angle whose sine is 0.4. So what's its sine? 0.4, of course:

```math
\sin(\sin^{-1} x) = x \qquad \cos(\cos^{-1} x) = x \qquad \tan(\tan^{-1} x) = x
```

That's true for every $`x`$ that the inverse takes in. It's the plain meaning of the word.

## First the function, then the inverse

Now turn the order around. Start with $`\frac{\pi}{5}`$:

```math
\sin^{-1}\left(\sin\frac{\pi}{5}\right) = \frac{\pi}{5}
```

And now with $`\frac{5\pi}{6}`$:

```math
\sin^{-1}\left(\sin\frac{5\pi}{6}\right) = \sin^{-1}\frac{1}{2} = \frac{\pi}{6}
```

You didn't come back. The sine forgot which of the two angles you had, and the inverse chose the one on **its** piece.

> **$`\sin^{-1}(\sin x) = x`$ only if $`x`$ is from $`-\frac{\pi}{2}`$ to $`\frac{\pi}{2}`$.** For the cosine, $`x`$ must be from 0 to $`\pi`$, and for the tangent, between $`-\frac{\pi}{2}`$ and $`\frac{\pi}{2}`$.

The graph shows it. Along the middle, it's the line $`y = x`$. Everywhere else, it folds back, and it never leaves the band between $`-\frac{\pi}{2}`$ and $`\frac{\pi}{2}`$:

```graph
alt: A zigzag line between the heights minus pi over 2 and pi over 2. In the middle it lies on the dashed line y = x. At pi over 2 it turns down, and at 3 pi over 2 it turns up again. A slider moves a point along it.
title: There and back with the sine
x: -5..8
y: -3..3
xstep: pi/2
ystep: 1
slider a = 2.5 (-4.5..7.5 step 0.1)
y = asin(sin(x))
dashed line (0, 0) (1, 1)
point (a, asin(sin(a)))
show "Angle that goes in" = a
show "Angle that comes back" = asin(sin(a))
```

## How to find it

Look for the angle on the piece with the same value. You've done that since [TR6](/tracks/trigonometry/tr06-the-angle-to-the-axis).

*What is $`\cos^{-1}\left(\cos\frac{7\pi}{4}\right)`$?* The angle isn't between 0 and $`\pi`$. The cosine doesn't change if you go the other way around, and $`2\pi - \frac{7\pi}{4} = \frac{\pi}{4}`$ is on the piece:

```math
\cos^{-1}\left(\cos\frac{7\pi}{4}\right) = \frac{\pi}{4}
```

*What is $`\tan^{-1}\left(\tan\frac{3\pi}{4}\right)`$?* The tangent repeats after half a turn, so subtract $`\pi`$:

```math
\tan^{-1}\left(\tan\frac{3\pi}{4}\right) = \frac{3\pi}{4} - \pi = -\frac{\pi}{4}
```

| | the same value at |
|---|---|
| sine | $`\pi - x`$, and full turns more or less |
| cosine | $`-x`$, and full turns more or less |
| tangent | half turns more or less |

> [!TIP]
> It's the same with squares: $`\sqrt{(-3)^2} = 3`$, and not -3. The square forgets the sign, and the root chooses the positive number.

## Practice

1. What is $`\sin\left(\sin^{-1}\frac{2}{7}\right)`$?
2. What is $`\tan(\tan^{-1} 50)`$?
3. What is $`\sin^{-1}\left(\sin\frac{\pi}{7}\right)`$?
4. What is $`\sin^{-1}\left(\sin\frac{2\pi}{3}\right)`$?
5. What is $`\cos^{-1}\left(\cos\frac{2\pi}{3}\right)`$?
6. What is $`\cos^{-1}\left(\cos\left(-\frac{\pi}{5}\right)\right)`$?
7. What is $`\tan^{-1}\left(\tan\frac{5\pi}{4}\right)`$?
8. What is $`\sin^{-1}\left(\sin\frac{7\pi}{6}\right)`$?
9. What is $`\sin^{-1}(\sin 3)`$? The 3 is in radians.

:::solution Answers
1. $`\frac{2}{7}`$
2. $`50`$
3. $`\frac{\pi}{7}`$, because it's on the piece.
4. $`\frac{\pi}{3}`$, from $`\pi - \frac{2\pi}{3}`$.
5. $`\frac{2\pi}{3}`$. For the cosine, this one is on the piece.
6. $`\frac{\pi}{5}`$
7. $`\frac{\pi}{4}`$
8. $`-\frac{\pi}{6}`$, from $`\pi - \frac{7\pi}{6}`$.
9. $`\pi - 3`$, because 3 is more than $`\frac{\pi}{2}`$.
:::

## Self-check

> [!CHECK]
> - Which order always brings you back?
> - Why does the other one sometimes give a different angle?
> - How do you find it?

## Checkpoint

You've had a sine of an inverse sine. What's the **cosine** of an inverse sine? A triangle knows: [TR38](/tracks/trigonometry/tr38-draw-the-triangle).
