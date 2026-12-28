---
title: "LA61: A sound in pieces"
group: "Unit 4: Lengths and right angles"
summary: Every sound is a mix of pure waves, and since waves are perpendicular, you can find each one alone.
---
## What you'll learn

- why sine waves are perpendicular to each other
- how to find how much of a wave is in a function
- what your ear and a music file have in common

## Pure tones

A violin and a flute play the same note, and you hear the difference at once. Both sounds repeat 440 times a second. But the violin's wave has corners and wiggles, because faster waves are mixed in: twice as fast, three times as fast, and so on. The sound of an instrument is a **recipe**. How do you find it?

In a basis of perpendicular vectors, each coordinate is one shadow. And here's the good news:

```math
\int_{-\pi}^{\pi} \sin(2x) \sin(3x) \, dx = 0
```

The waves $`\sin x`$, $`\sin 2x`$, $`\sin 3x, \ldots`$ are all perpendicular to each other, and so are the cosines. The square of the length of each of them is $`\pi`$:

```math
\int_{-\pi}^{\pi} \sin(3x)^2 \, dx = \pi
```

So the amount of $`\sin nx`$ in a function $`f`$ is

```math
b_n = \dfrac{1}{\pi} \int_{-\pi}^{\pi} f(x) \sin(nx) \, dx
```

It's nothing but $`\frac{\vec{w} \cdot \vec{u}}{\vec{u} \cdot \vec{u}}`$. For the cosines, it's the same with $`\cos nx`$. These numbers are the **Fourier coefficients**.

## A square from waves

Old video games made their music with a wave that only knows "on" and "off": it's 1 for $`x`$ from 0 to $`\pi`$, and $`-1`$ from $`-\pi`$ to 0. How much of $`\sin nx`$ is in it? Both halves give the same, so

```math
b_n = \frac{2}{\pi} \int_{0}^{\pi} \sin(nx) \, dx
```

For $`n = 1`$, the integral is 2. For $`n = 2`$, it's 0, because a full wave cancels itself. For $`n = 3`$, one third of a wave is left over, and you get $`\frac{2}{3}`$. So the recipe is

```math
\frac{4}{\pi} \left( \sin x + \frac{\sin 3x}{3} + \frac{\sin 5x}{5} + \ldots \right)
```

Smooth waves make a wave with corners! Add them one after the other:

```graph
alt: The square wave, which is 1 from 0 to pi and -1 from -pi to 0, and the sum of its first waves. Sliders turn the waves with the speeds 3, 5 and 7 on and off.
title: Mix a square from waves
x: -3.6..3.6
y: -1.6..1.6
ystep: 0.5
slider a = 1 (0..1 step 1)
slider b = 0 (0..1 step 1)
slider c = 0 (0..1 step 1)
y = 4/pi*(sin(x) + a*sin(3x)/3 + b*sin(5x)/5 + c*sin(7x)/7)
dashed segment (0, 1) (pi, 1)
dashed segment (-pi, -1) (0, -1)
```

Each sum is the **nearest** one that you can reach with these waves, because it's a projection. And adding a further wave doesn't change the numbers of the ones before it. That's what right angles do for you.

## What your ear does

In your inner ear, there's a small coiled tube. Fast waves shake its beginning, and slow ones shake its end. So your ear doesn't send the brain a wave, but a list: this much of this tone, that much of that one. It measures the coordinates.

A music file does the same. It cuts the song into short pieces, finds the coordinates of each, and then leaves out what you wouldn't hear anyway, for example a quiet tone next to a loud one. About a tenth of the numbers is enough.

And if somebody's recording hums at 50 Hz, find the coordinate for 50 Hz, set it to 0, and mix the rest again.

> [!NOTE]
> A computer has only a list of measured heights, for example 1024 of them. Then the integral is a sum, and the change of basis is a matrix with orthogonal columns. A clever way to split it into small steps, the **fast Fourier transform**, needs about 10,000 multiplications instead of a million. Your phone does that all the time.

> [!PITFALL]
> The waves have to fit into the range a whole number of times. $`\sin x`$ and $`\sin(1.5x)`$ aren't perpendicular from $`-\pi`$ to $`\pi`$.

> [!TIP]
> `integrate(sin(2x)*sin(3x), -pi, pi)` ([try it](/math#integrate%28sin%282x%29%2Asin%283x%29%2C%20-pi%2C%20pi%29)) tests two waves.

## Practice

All from $`-\pi`$ to $`\pi`$.

1. What's the dot product of $`\sin x`$ and $`\sin 4x`$?
2. What's the dot product of $`\cos 2x`$ with itself?
3. What's the dot product of $`\sin x`$ and $`\cos x`$?
4. How much of $`\sin 5x`$ is in $`3 \sin x - 2 \sin 5x`$?
5. How much of $`\sin 2x`$ is in $`3 \sin x - 2 \sin 5x`$?

And the square wave:

6. How much of $`\sin 4x`$ is in it?
7. How much of $`\sin 5x`$ is in it?
8. At $`x = \frac{\pi}{2}`$, the square wave is 1. What does $`1 - \frac{1}{3} + \frac{1}{5} - \frac{1}{7} + \ldots`$ add up to?
9. What's the square of the length of $`3 \sin x - 2 \sin 5x`$?

:::solution Answers
1. $`0`$
2. $`\pi`$
3. $`0`$
4. $`-2`$
5. $`0`$
6. $`0`$
7. $`\frac{4}{5\pi}`$
8. $`\frac{\pi}{4}`$, because $`\frac{4}{\pi}`$ times the sum is 1.
9. $`13\pi`$, by Pythagoras: $`9\pi + 4\pi`$.
:::

## Self-check

> [!CHECK]
> - Why can you find the amount of each wave alone?
> - Why does a further wave leave the other numbers as they are?
> - What do an ear and a music file do with a sound?

## Checkpoint

What works for sounds works for pictures, too. And there, you can do it with whole numbers: [LA62](/tracks/linear-algebra/la62-a-picture-in-blocks).
