---
title: "TR16: How long"
group: "Unit 2: Waves"
summary: A factor inside makes a wave shorter or longer. Divide a full turn by it, and you have the period.
---
## What you'll learn

- how to find the period from the formula
- how to choose the factor for a period you want

## A factor inside

A factor next to the $`x`$ squeezes a graph sideways ([AT6](/tracks/algebra-2/at06-flip-and-stretch)). In $`\sin 2x`$, the angle grows twice as fast as $`x`$. So the wave is done after half the way:

```graph
alt: A sine wave with the period 2 pi, and a second one whose length depends on a slider for b. A dot marks the end of its first wave.
title: y = sin(bx)
x: -0.5..13
y: -2..2
xstep: pi
ystep: 1
slider b = 2 (0.5..4 step 0.5)
y = sin(x)
y = sin(b*x)
point (2pi/b, 0)
show "Period" = 2pi/b
```

One wave is done when what's **inside** has grown by $`2\pi`$. From $`bx = 2\pi`$ you get:

> **The period of $`\sin(bx)`$ and of $`\cos(bx)`$ is $`\frac{2\pi}{b}`$, for a positive $`b`$.**

| Function | Period |
|---|---|
| $`\sin 4x`$ | $`\frac{2\pi}{4} = \frac{\pi}{2}`$ |
| $`\cos \frac{x}{3}`$ | $`2\pi \div \frac{1}{3} = 6\pi`$ |
| $`\sin \pi x`$ | $`\frac{2\pi}{\pi} = 2`$ |

The last one is worth a second look. With a $`\pi`$ inside, the period is an ordinary number. That's why you see it so often when $`x`$ is a time.

What if the number is negative? Then use a symmetry first: $`\sin(-2x) = -\sin 2x`$ and $`\cos(-2x) = \cos 2x`$.

> [!PITFALL]
> $`b`$ is not the period. A **larger** $`b`$ makes a **shorter** wave. $`b`$ counts how many waves fit into the length $`2\pi`$.

## Made to measure

*A wave should repeat every 12 hours. Which $`b`$ do you need?* Turn the formula around. The period times $`b`$ is a full turn, so:

```math
b = \frac{2\pi}{12} = \frac{\pi}{6}
```

So $`y = \sin \frac{\pi x}{6}`$ has the period 12. Check it at a quarter of the period, where the sine has to be at its top:

```math
\sin \frac{\pi \cdot 3}{6} = \sin \frac{\pi}{2} = 1
```

## All of it together

*Describe $`y = -3\cos 4x + 2`$.* The amplitude is 3, the midline is $`y = 2`$, the period is $`\frac{\pi}{2}`$. The minus flips it, so it starts at its lowest place, -1.

> [!TIP]
> The [math tools](/math#wave%28-3cos%284x%29%20%2B%202%29) take a wave apart for you: `wave(-3cos(4x) + 2)`. For one number alone, type `period(-3cos(4x) + 2)`.

## Practice

1. What's the period of $`y = \sin 5x`$?
2. What's the period of $`y = 8\cos 2x`$?
3. What's the period of $`y = \sin \frac{x}{2}`$?
4. What's the period of $`y = \cos 2\pi x`$?
5. What's the period of $`y = 3\sin \frac{\pi x}{4} - 1`$?
6. A wave $`y = \sin(bx)`$ has the period $`\frac{2\pi}{7}`$. What's the positive $`b`$?
7. A wave $`y = \cos(bx)`$ has the period 10. What's the positive $`b`$?
8. A wave $`y = \sin(bx)`$ has the period $`8\pi`$. What's the positive $`b`$?
9. How many waves does $`y = \sin 6x`$ make between $`0`$ and $`2\pi`$?
10. Where is the first highest place of $`y = \sin 3x`$ to the right of 0?

:::solution Answers
1. $`\frac{2\pi}{5}`$
2. $`\pi`$. The 8 has nothing to do with it.
3. $`4\pi`$
4. $`1`$
5. $`8`$, from $`2\pi \div \frac{\pi}{4}`$.
6. $`7`$
7. $`\frac{\pi}{5}`$, from $`\frac{2\pi}{10}`$.
8. $`\frac{1}{4}`$, from $`\frac{2\pi}{8\pi}`$.
9. $`6`$
10. $`x = \frac{\pi}{6}`$, a quarter of the period $`\frac{2\pi}{3}`$.
:::

## Self-check

> [!CHECK]
> - Why does a factor of 2 inside halve the period?
> - How do you find $`b`$ when you know the period?
> - Which numbers of $`y = a \sin(bx) + k`$ change the period?

## Checkpoint

Height, middle, length. The last thing you can change is where the wave starts: [TR17](/tracks/trigonometry/tr17-slide-a-wave).
