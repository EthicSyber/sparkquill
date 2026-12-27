---
title: "TR33: Products and beats"
group: "Unit 3: Identities"
summary: Multiply two waves, and you get the sum of two others. You can hear that when two tones are almost the same.
---
## What you'll learn

- how to turn a product of sines and cosines into a sum
- how to turn a sum into a product
- why two tones that are almost equal throb

## Add two formulas

Write the two formulas for the sine below each other and add them. The mixed terms cancel:

```math
\begin{aligned}
\sin(a + b) + \sin(a - b) &= 2\sin a \cos b && \text{sum and difference} \\
\sin a \cos b &= \frac{\sin(a + b) + \sin(a - b)}{2} && \text{divide by 2}
\end{aligned}
```

The same with the two cosines, once added and once subtracted:

| Product | Sum |
|---|---|
| $`\sin a \cos b`$ | $`\dfrac{\sin(a + b) + \sin(a - b)}{2}`$ |
| $`\cos a \cos b`$ | $`\dfrac{\cos(a - b) + \cos(a + b)}{2}`$ |
| $`\sin a \sin b`$ | $`\dfrac{\cos(a - b) - \cos(a + b)}{2}`$ |

*Write $`\sin 5x \cos 3x`$ as a sum.*

```math
\sin 5x \cos 3x = \frac{\sin 8x + \sin 2x}{2}
```

With $`a = b`$, the last two rows are the formulas for squares from [TR31](/tracks/trigonometry/tr31-squares-without-squares).

## The other way round

Now start with a sum of two sines, $`\sin p + \sin q`$. You need two angles with $`a + b = p`$ and $`a - b = q`$. That's a small system of equations ([AL18](/tracks/algebra/al18-substitution)): $`a`$ is the average of $`p`$ and $`q`$, and $`b`$ is half of their difference.

```math
\sin p + \sin q = 2\sin\frac{p + q}{2}\cos\frac{p - q}{2}
```

```math
\sin 75^\circ + \sin 15^\circ = 2\sin 45^\circ \cos 30^\circ = \frac{\sqrt{6}}{2}
```

## Two tones that throb

Two strings are tuned to 440 Hz and 444 Hz. You don't hear two tones. You hear **one** tone that gets louder and softer, four times a second. Musicians call it a beat, and they turn the peg until it disappears.

The formula says why. The sum of the two waves is a product:

```math
\sin(880\pi t) + \sin(888\pi t) = 2\sin(884\pi t)\cos(4\pi t)
```

- $`\sin(884\pi t)`$ is a tone with 442 Hz, the average of the two.
- $`2\cos(4\pi t)`$ changes so slowly that your ear takes it for the loudness. It's far from 0 twice in each of its periods, at the top **and** at the bottom. So it makes $`2 \cdot 2 = 4`$ beats per second.

> **Two tones with the frequencies $`f_1`$ and $`f_2`$ make as many beats per second as their difference.**

Here's a slow version. The dashed curve is the cosine, and the fast wave stays below it:

```graph
alt: A fast wave whose height swells and shrinks. It stays between a slow dashed wave and its mirror image. A slider changes the second frequency. The closer it is to 10, the longer the swells.
title: y = sin(10x) + sin(nx)
x: 0..6.3
y: -2.5..2.5
xstep: pi/2
ystep: 1
slider n = 12 (10..15 step 1)
y = sin(10x) + sin(n*x)
dashed curve (t, 2cos((n - 10)*t/2)) for t in 0..6.3
dashed curve (t, -2cos((n - 10)*t/2)) for t in 0..6.3
```

> [!NOTE]
> The product also explains how AM radio works. A slow wave, the sound, is multiplied with a fast one, the carrier. The formula turns that product into waves with frequencies close to that of the carrier, and those are what the station sends.

## Practice

1. Write $`\cos 4x \cos x`$ as a sum.
2. Write $`\sin 6x \sin 2x`$ as a sum.
3. Write $`2\sin 3x \cos x`$ as a sum.
4. What is $`\sin 75^\circ \cos 15^\circ`$?
5. What is $`\sin 75^\circ \sin 15^\circ`$?
6. Write $`\sin 7x + \sin 3x`$ as a product.
7. What is $`\sin 105^\circ + \sin 15^\circ`$?
8. Two tones have 300 Hz and 306 Hz. How many beats do you hear per second?
9. A tuning fork has 440 Hz. Together with a string, you hear 3 beats per second. The string is too low. How many Hz does it have?

:::solution Answers
1. $`\frac{\cos 3x + \cos 5x}{2}`$
2. $`\frac{\cos 4x - \cos 8x}{2}`$
3. $`\sin 4x + \sin 2x`$
4. $`\frac{2 + \sqrt{3}}{4}`$, from $`\frac{\sin 90^\circ + \sin 60^\circ}{2}`$.
5. $`\frac{1}{4}`$, from $`\frac{\cos 60^\circ - \cos 90^\circ}{2}`$.
6. $`2\sin 5x \cos 2x`$
7. $`\frac{\sqrt{6}}{2}`$, from $`2\sin 60^\circ \cos 45^\circ`$.
8. $`6`$
9. $`437`$
:::

## Self-check

> [!CHECK]
> - Which two formulas do you add for $`\sin a \cos b`$?
> - How do you find the two angles for a product?
> - How many beats do two tones make?

## Checkpoint

Two waves with **different** periods beat. What do two waves with the same period do? [TR34](/tracks/trigonometry/tr34-two-waves-become-one).
