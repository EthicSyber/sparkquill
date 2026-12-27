---
title: "TR31: Squares without squares"
group: "Unit 3: Identities"
summary: The square of a sine is a wave, too. It's smaller, twice as fast, and never below zero.
---
## What you'll learn

- how to write $`\sin^2 x`$ and $`\cos^2 x`$ without a square
- what the graph of a squared wave looks like

## Turn the formula around

In [TR30](/tracks/trigonometry/tr30-twice-the-angle), $`\cos 2x`$ came from a square. Solve for the square, and you can get rid of it:

```math
\begin{aligned}
\cos 2x &= 1 - 2\sin^2 x && \text{from TR30} \\
2\sin^2 x &= 1 - \cos 2x && \text{swap the two} \\
\sin^2 x &= \frac{1 - \cos 2x}{2} && \text{divide by 2}
\end{aligned}
```

The other form, $`\cos 2x = 2\cos^2 x - 1`$, gives you the cosine:

```math
\sin^2 x = \frac{1 - \cos 2x}{2} \qquad \cos^2 x = \frac{1 + \cos 2x}{2}
```

Add the two, and you get 1, as Pythagoras wants it.

## What it looks like

Read the formula as a wave, with what you know from [TR18](/tracks/trigonometry/tr18-draw-any-wave). $`\sin^2 x`$ has the midline $`\frac{1}{2}`$, the amplitude $`\frac{1}{2}`$ and the period $`\frac{2\pi}{2} = \pi`$. The minus makes it start at the bottom.

```graph
alt: Two curves. The sine goes between -1 and 1. Its square goes between 0 and 1, around the dashed line at one half, with twice as many hills.
title: y = sin(x) and its square
x: -0.5..10
y: -1.5..1.5
xstep: pi/2
ystep: 0.5
y = sin(x)
y = sin(x)^2
dashed segment (-0.5, 0.5) (10, 0.5)
```

It fits what you'd expect: a square is never negative, and both a hill and a valley of the sine become a hill.

> [!NOTE]
> The voltage from a wall socket is a sine wave, and the power of a heater goes with its **square**. So the power pulses, twice as fast as the voltage. On average it's half of the peak, because the midline is $`\frac{1}{2}`$. That's where the "RMS" voltage of 120 V or 230 V on the label comes from: the peak is higher, by the factor $`\sqrt{2}`$.

## Higher powers

A fourth power is a square of a square. Use the formula twice:

```math
\begin{aligned}
\cos^4 x &= \left(\frac{1 + \cos 2x}{2}\right)^2 = \frac{1 + 2\cos 2x + \cos^2 2x}{4} && \text{the first time} \\
&= \frac{1}{4} + \frac{\cos 2x}{2} + \frac{1 + \cos 4x}{8} && \text{the second time} \\
&= \frac{3 + 4\cos 2x + \cos 4x}{8} && \text{one denominator}
\end{aligned}
```

It looks longer. But a sum of plain waves is much easier to work with than a power, above all in calculus, where you'll want to find the area below such a curve.

> [!TIP]
> `jointrig(cos(x)^4)` does this in the [math tools](/math#jointrig%28cos%28x%29^4%29).

## Practice

1. $`\cos 2\theta = \frac{1}{8}`$. What is $`\sin^2 \theta`$?
2. $`\cos 2\theta = -\frac{1}{5}`$. What is $`\cos^2 \theta`$?
3. Write $`\sin^2 3x`$ without a square.
4. Write $`\cos^2 \frac{x}{2}`$ without a square.
5. Write $`4\cos^2 x`$ without a square.
6. What's the period of $`y = \cos^2 x`$?
7. What's the amplitude of $`y = 6\sin^2 x`$?
8. What's the midline of $`y = 6\sin^2 x`$?
9. Write $`\sin^2 x \cos^2 x`$ without a square. Start with $`\sin x \cos x = \frac{1}{2}\sin 2x`$.

:::solution Answers
1. $`\frac{7}{16}`$, from $`\frac{1}{2} \cdot \frac{7}{8}`$.
2. $`\frac{2}{5}`$, from $`\frac{1}{2} \cdot \frac{4}{5}`$.
3. $`\frac{1 - \cos 6x}{2}`$. The angle doubles.
4. $`\frac{1 + \cos x}{2}`$
5. $`2 + 2\cos 2x`$
6. $`\pi`$
7. $`3`$, because it goes from 0 up to 6.
8. $`y = 3`$
9. $`\frac{1 - \cos 4x}{8}`$, from $`\frac{1}{4}\sin^2 2x`$.
:::

## Self-check

> [!CHECK]
> - From which formula do these two come?
> - Why does the square of a wave have half the period?
> - Which of the two has the minus?

## Checkpoint

Give the angle in this formula another name, and it does something new: [TR32](/tracks/trigonometry/tr32-half-the-angle).
