---
title: "TR11: Mirrors and turns"
group: "Unit 1: Angles and the unit circle"
summary: Mirror the point or turn it, and look what its coordinates do. That's a dozen formulas in one picture.
---
## What you'll learn

- what a minus in front of the angle does
- how angles on both sides of the circle belong together
- why sine and cosine trade places at 90°

## Turn the other way

Turn by $`\theta`$, or by $`-\theta`$: the two points are mirror images in the x-axis. They're equally far across, and one is as far up as the other is down.

```graph
alt: The unit circle with the points at an angle, at its opposite, at 180 degrees minus it, and at 180 degrees plus it. A slider changes the angle.
title: One angle and its mirror images
size: equal
x: -1.6..1.6
y: -1.3..1.3
xstep: 1
ystep: 1
slider w = 35 (5..85 step 5)
circle (0, 0) 1
segment (0, 0) (cos(w°), sin(w°))
dashed segment (0, 0) (cos(w°), -sin(w°))
dashed segment (0, 0) (-cos(w°), sin(w°))
dashed segment (0, 0) (-cos(w°), -sin(w°))
point (cos(w°), sin(w°)) "w"
point (cos(w°), -sin(w°)) "-w"
point (-cos(w°), sin(w°)) "180° - w"
point (-cos(w°), -sin(w°)) "180° + w"
```

```math
\cos(-\theta) = \cos \theta \qquad \sin(-\theta) = -\sin \theta
```

So the cosine is an **even** function and the sine an **odd** one ([AT7](/tracks/algebra-2/at07-even-and-odd)). The tangent is odd over even, so it's odd: $`\tan(-\theta) = -\tan \theta`$.

## Mirror left and right

$`\pi - \theta`$ is the mirror image in the y-axis. The height stays, and the side changes:

```math
\sin(\pi - \theta) = \sin \theta \qquad \cos(\pi - \theta) = -\cos \theta
```

In degrees: **angles that add up to 180° have the same sine.** $`\sin 130^\circ = \sin 50^\circ`$. Remember this one. It'll come back when we get to triangles without a right angle.

## Half a turn

$`\theta + \pi`$ is the point on the opposite side. Both coordinates change their sign:

```math
\sin(\theta + \pi) = -\sin \theta \qquad \cos(\theta + \pi) = -\cos \theta
```

## Trade places

In a right triangle, the two sharp angles add up to 90°, and what's opposite for one is adjacent for the other. On the circle, that's the mirror $`y = x`$, which swaps the coordinates:

```math
\sin\left(\frac{\pi}{2} - \theta\right) = \cos \theta \qquad \cos\left(\frac{\pi}{2} - \theta\right) = \sin \theta
```

That's where the "co" comes from: the sine of the **co**mplement. The same goes for the other pairs: $`\tan\left(\frac{\pi}{2} - \theta\right) = \cot \theta`$.

And a quarter turn further, $`(x, y)`$ becomes $`(-y, x)`$ ([GE69](/tracks/geometry/ge69-turns)):

```math
\sin\left(\theta + \frac{\pi}{2}\right) = \cos \theta \qquad \cos\left(\theta + \frac{\pi}{2}\right) = -\sin \theta
```

So the cosine is nothing but the sine, a quarter turn ahead.

> [!TIP]
> Don't learn this list. Draw a small circle, put a point at about 20°, and look where the new point is. 20° is good because across is clearly longer than up.

## Use them

*Simplify $`\sin(\pi - x) \cdot \cos(-x)`$:* both come back to the plain angle, so it's $`\sin x \cos x`$.

*$`\sin \theta = 0.6`$. What is $`\sin(\theta + \pi)`$? And $`\sin(-\theta)`$?* Both are -0.6. And $`\sin(\pi - \theta)`$ is 0.6 again.

*Which sharp angle has $`\cos x = \sin 20^\circ`$?* Its complement: 70°.

The [math tools](/math) know the mirrors, too: `simplify(cos(x + pi))` gives $`-\cos x`$.

## Practice

Write 1 to 5 with $`\sin x`$, $`\cos x`$ or $`\tan x`$ only.

1. $`\sin(-x)`$
2. $`\cos(\pi - x)`$
3. $`\sin(x + 2\pi)`$
4. $`\cos(\frac{\pi}{2} - x)`$
5. $`\tan(x + \pi)`$
6. $`\cos \theta = 0.8`$. What is $`\cos(-\theta)`$?
7. $`\cos \theta = 0.8`$. What is $`\cos(\theta + \pi)`$?
8. Which sharp angle has the same sine as $`115^\circ`$?
9. Which sharp angle has the same cosine as the sine of $`32^\circ`$?
10. Simplify $`\sin(x + \pi) + \sin(\pi - x)`$.

:::solution Answers
1. $`-\sin x`$
2. $`-\cos x`$
3. $`\sin x`$
4. $`\sin x`$
5. $`\tan x`$
6. $`0.8`$. The cosine is even.
7. $`-0.8`$
8. $`65^\circ`$, from $`180 - 115 = 65`$.
9. $`58^\circ`$, from $`90 - 32 = 58`$.
10. $`0`$, from $`-\sin x + \sin x`$.
:::

## Self-check

> [!CHECK]
> - Which of the three functions is even?
> - Which two angles between 0° and 180° have the same sine?
> - How do you find such a formula when you've forgotten it?

## Checkpoint

So far the angle stood still while you looked at it. Let it run: [TR12](/tracks/trigonometry/tr12-how-fast-it-turns).
