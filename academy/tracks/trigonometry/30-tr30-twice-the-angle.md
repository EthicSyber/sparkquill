---
title: "TR30: Twice the angle"
group: "Unit 3: Identities"
summary: Put the same angle in twice, and the formulas for sums become the most useful ones of all.
---
## What you'll learn

- the formulas for $`\sin 2x`$, $`\cos 2x`$ and $`\tan 2x`$
- why the cosine has three of them
- at which angle a ball flies farthest

## The same angle twice

$`2x`$ is $`x + x`$. So put $`x`$ in for both angles:

```math
\begin{aligned}
\sin 2x &= \sin x \cos x + \cos x \sin x = 2\sin x \cos x && \text{the sine} \\
\cos 2x &= \cos x \cos x - \sin x \sin x = \cos^2 x - \sin^2 x && \text{the cosine} \\
\tan 2x &= \frac{\tan x + \tan x}{1 - \tan x \tan x} = \frac{2\tan x}{1 - \tan^2 x} && \text{the tangent}
\end{aligned}
```

## Three for the cosine

With Pythagoras, you can get rid of one of the two squares:

```math
\begin{aligned}
\cos 2x &= \cos^2 x - \sin^2 x && \text{both} \\
\cos 2x &= 2\cos^2 x - 1 && \text{only the cosine} \\
\cos 2x &= 1 - 2\sin^2 x && \text{only the sine}
\end{aligned}
```

Take the one that fits what you know. The last one is the curve you found in [TR24](/tracks/trigonometry/tr24-always-true) with the slider.

*$`\sin x = \frac{1}{3}`$. What is $`\cos 2x`$?* You don't need to know $`x`$ or its quadrant:

```math
\cos 2x = 1 - 2 \cdot \frac{1}{9} = \frac{7}{9}
```

*$`\sin x = \frac{3}{5}`$, and $`x`$ is in the second quadrant. What is $`\sin 2x`$?* Here, you need the cosine, and it's negative: $`\cos x = -\frac{4}{5}`$.

```math
\sin 2x = 2 \cdot \frac{3}{5} \cdot \left(-\frac{4}{5}\right) = -\frac{24}{25}
```

> [!PITFALL]
> $`\sin 2x`$ isn't $`2\sin x`$. The sine can't be larger than 1, but $`2\sin x`$ can.

## How far does it fly?

Throw a ball with the speed $`v`$ at the angle $`x`$ over flat ground. The higher you aim, the longer it's in the air. The lower you aim, the faster it moves forward. Both together give the distance, with $`g \approx 9.8`$ for the pull of the Earth and without the drag of the air:

```math
d = \frac{2 v^2 \sin x \cos x}{g} = \frac{v^2 \sin 2x}{g}
```

The short form shows the answer at once: it's largest where $`\sin 2x`$ is 1. That's at $`2x = 90^\circ`$, so **at 45°**. And two angles that make 90° together, such as 30° and 60°, reach equally far.

```graph
alt: The path of a ball, thrown from the origin at an angle from 10 to 80 degrees that a slider sets. The distance is shown. It is largest at 45 degrees, and the same for 30 and 60 degrees.
title: One throw
x: 0..45
y: 0..22
xstep: 5
ystep: 5
slider w = 30 (10..80 step 5)
curve (40sin(2w°)*t, 40sin(2w°)*t*tan(w°)*(1 - t)) for t in 0..1
point (40sin(2w°), 0)
show "Angle in degrees" = w
show "Distance" = 40sin(2w°)
```

## Further

$`3x`$ is $`2x + x`$, so you can go on as long as you like:

```math
\begin{aligned}
\sin 3x &= \sin 2x \cos x + \cos 2x \sin x && \text{the sum} \\
&= 2\sin x \cos^2 x + (1 - 2\sin^2 x)\sin x && \text{the double angles} \\
&= 3\sin x - 4\sin^3 x && \text{only sines}
\end{aligned}
```

> [!TIP]
> The [math tools](/math#expandtrig%28sin%283x%29%29) take multiples of angles apart: `expandtrig(sin(3x))`.

## Practice

1. $`\cos \theta = \frac{1}{4}`$, fourth quadrant. What is $`\cos 2\theta`$?
2. $`\sin \theta = \frac{4}{5}`$, first quadrant. What is $`\sin 2\theta`$?
3. $`\cos \theta = -\frac{5}{13}`$, third quadrant. What is $`\sin 2\theta`$?
4. $`\tan \theta = 3`$, first quadrant. What is $`\tan 2\theta`$?
5. What is $`2\sin 15^\circ \cos 15^\circ`$?
6. What is $`1 - 2\sin^2 22.5^\circ`$?
7. Write $`2\sin 5x \cos 5x`$ as one function.
8. Write $`\cos^2 3x - \sin^2 3x`$ as one function.
9. Prove $`(\sin x + \cos x)^2 = 1 + \sin 2x`$.
10. Prove $`\frac{\sin 2x}{1 + \cos 2x} = \tan x`$.

:::solution Answers
1. $`-\frac{7}{8}`$, from $`2 \cdot \frac{1}{16} - 1`$.
2. $`\frac{24}{25}`$, from $`2 \cdot \frac{4}{5} \cdot \frac{3}{5}`$.
3. $`\frac{120}{169}`$, because sine and cosine are both negative there.
4. $`-\frac{3}{4}`$, from $`\frac{6}{1 - 9}`$.
5. $`\frac{1}{2}`$, because it's $`\sin 30^\circ`$.
6. $`\frac{\sqrt{2}}{2}`$, because it's $`\cos 45^\circ`$.
7. $`\sin 10x`$
8. $`\cos 6x`$
9. $`(\sin x + \cos x)^2 = \sin^2 x + \cos^2 x + 2\sin x \cos x = 1 + \sin 2x`$
10. $`\frac{\sin 2x}{1 + \cos 2x} = \frac{2\sin x \cos x}{2\cos^2 x} = \tan x`$, with the form that makes the 1 disappear.
:::

## Self-check

> [!CHECK]
> - How do you get the double angles from the sums?
> - Which three formulas are there for $`\cos 2x`$, and when do you take which?
> - Why is 45° the best angle for a throw?

## Checkpoint

Read one of these formulas backward, and squares disappear: [TR31](/tracks/trigonometry/tr31-squares-without-squares).
