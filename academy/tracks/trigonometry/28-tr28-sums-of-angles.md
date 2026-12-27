---
title: "TR28: Sums of angles"
group: "Unit 3: Identities"
summary: From one formula come three more: for the cosine of a sum, and for the sine of a sum and a difference.
---
## What you'll learn

- the four formulas for sums and differences
- how each one follows from the last
- how to use them forward and backward

## The cosine of a sum

A sum is a difference with a negative number: $`a + b = a - (-b)`$. The cosine doesn't care about the minus, and the sine changes its sign:

```math
\begin{aligned}
\cos(a + b) &= \cos a \cos(-b) + \sin a \sin(-b) && \text{the formula from TR27} \\
&= \cos a \cos b - \sin a \sin b && \text{even and odd}
\end{aligned}
```

## The sine of a sum

The sine is the cosine of the complement. And $`90^\circ - (a + b)`$ is $`(90^\circ - a) - b`$:

```math
\begin{aligned}
\sin(a + b) &= \cos((90^\circ - a) - b) && \text{the complement} \\
&= \cos(90^\circ - a)\cos b + \sin(90^\circ - a)\sin b && \text{the formula from TR27} \\
&= \sin a \cos b + \cos a \sin b && \text{the complement again}
\end{aligned}
```

Put $`-b`$ in for $`b`$ once more, and you have all four:

| | Formula |
|---|---|
| $`\sin(a + b)`$ | $`\sin a \cos b + \cos a \sin b`$ |
| $`\sin(a - b)`$ | $`\sin a \cos b - \cos a \sin b`$ |
| $`\cos(a + b)`$ | $`\cos a \cos b - \sin a \sin b`$ |
| $`\cos(a - b)`$ | $`\cos a \cos b + \sin a \sin b`$ |

> [!TIP]
> The **sine mixes** and keeps the sign. The **cosine stays with its own kind** and turns the sign around.

## See it in a drawing

For sharp angles, you can see the sine of a sum as a height. The long ray has the length 1:

```graph
alt: A right triangle with the angle b sits on top of another right triangle with the angle a. The end of the long ray of length 1 is at the angle a plus b. Its height is made of two pieces, sin a cos b and cos a sin b. Sliders change the two angles.
title: One height, two pieces
grid: none
x: -0.25..1.2
y: -0.12..1.15
slider a = 35 (10..45 step 5)
slider b = 30 (10..45 step 5)
point O = (0, 0)
point C = (cos(b°)*cos(a°), cos(b°)*sin(a°))
point D = (cos((a + b)°), sin((a + b)°))
point F = (cos(b°)*cos(a°), 0)
point G = (cos(b°)*cos(a°), sin((a + b)°))
polygon O F C
polygon O C D
dashed segment C G
dashed segment G D
angle F O C "a"
angle C O D "b"
show "sin(a + b)" = sin((a + b)°)
show "sin a cos b" = sin(a°)*cos(b°)
show "cos a sin b" = cos(a°)*sin(b°)
```

The lower triangle has the hypotenuse $`\cos b`$, so it's $`\sin a \cos b`$ high. The dashed one above has the hypotenuse $`\sin b`$ and the angle $`a`$ at the top left, so it adds $`\cos a \sin b`$.

## Forward: exact values

*What is $`\sin 75^\circ`$?*

```math
\sin 75^\circ = \sin 45^\circ \cos 30^\circ + \cos 45^\circ \sin 30^\circ = \frac{\sqrt{6} + \sqrt{2}}{4}
```

That's the same as $`\cos 15^\circ`$, as it has to be: the two angles add up to 90°.

## Backward: four products become one

*What is $`\sin 50^\circ \cos 40^\circ + \cos 50^\circ \sin 40^\circ`$?* You don't know any of the four values. But the pattern is that of $`\sin(a + b)`$:

```math
\sin 50^\circ \cos 40^\circ + \cos 50^\circ \sin 40^\circ = \sin 90^\circ = 1
```

## Take a wave apart

With a letter in it, the formula splits a moved wave into a sine and a cosine:

```math
\sin\left(x + \frac{\pi}{3}\right) = \frac{1}{2}\sin x + \frac{\sqrt{3}}{2}\cos x
```

Keep that in mind. In [TR34](/tracks/trigonometry/tr34-two-waves-become-one), you'll go the other way.

## Practice

1. What is $`\sin 15^\circ`$? Use $`45^\circ - 30^\circ`$.
2. What is $`\cos 75^\circ`$? Use $`45^\circ + 30^\circ`$.
3. What is $`\sin 105^\circ`$?
4. What is $`\sin 70^\circ \cos 10^\circ - \cos 70^\circ \sin 10^\circ`$?
5. What is $`\cos 25^\circ \cos 20^\circ - \sin 25^\circ \sin 20^\circ`$?
6. Write $`\sin\left(x - \frac{\pi}{6}\right)`$ with $`\sin x`$ and $`\cos x`$.
7. Write $`\cos\left(x + \frac{\pi}{4}\right)`$ with $`\cos x`$ and $`\sin x`$.
8. $`\sin a = \frac{3}{5}`$ and $`\sin b = \frac{5}{13}`$, both in the first quadrant. What is $`\sin(a + b)`$?
9. The same angles as in problem 8. What is $`\cos(a + b)`$?
10. Write $`\sin 3x \cos x - \cos 3x \sin x`$ as one function.

:::solution Answers
1. $`\frac{\sqrt{6} - \sqrt{2}}{4}`$
2. $`\frac{\sqrt{6} - \sqrt{2}}{4}`$, the same as the sine of 15°.
3. $`\frac{\sqrt{6} + \sqrt{2}}{4}`$, for example with $`60^\circ + 45^\circ`$.
4. $`\frac{\sqrt{3}}{2}`$, because it's $`\sin 60^\circ`$.
5. $`\frac{\sqrt{2}}{2}`$, because it's $`\cos 45^\circ`$.
6. $`\frac{\sqrt{3}}{2}\sin x - \frac{1}{2}\cos x`$
7. $`\frac{\sqrt{2}}{2}\cos x - \frac{\sqrt{2}}{2}\sin x`$
8. $`\frac{56}{65}`$, from $`\frac{3}{5} \cdot \frac{12}{13} + \frac{4}{5} \cdot \frac{5}{13}`$.
9. $`\frac{33}{65}`$, from $`\frac{4}{5} \cdot \frac{12}{13} - \frac{3}{5} \cdot \frac{5}{13}`$.
10. $`\sin 2x`$, the pattern of $`\sin(a - b)`$.
:::

## Self-check

> [!CHECK]
> - Which formula mixes sine and cosine?
> - Which one turns the sign around?
> - How do you recognize the pattern when it's written out?

## Checkpoint

Sine and cosine are done. What about the tangent? [TR29](/tracks/trigonometry/tr29-the-tangent-of-a-sum).
