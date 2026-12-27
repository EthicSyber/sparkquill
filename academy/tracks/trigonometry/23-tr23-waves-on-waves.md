---
title: "TR23: Waves on waves"
group: "Unit 2: Waves"
summary: A tone is a wave, and a chord is a sum of waves. When does a sum repeat?
---
## What you'll learn

- what frequency is, and how it's related to the period
- how loud and high show up in a formula
- how to find the period of a sum of waves

## How often per second

A string swings back and forth, and the air carries it to your ear. For fast waves, nobody wants to say "one period takes 0.00227 seconds". So you count the waves per second instead:

> **The frequency $`f`$ is one over the period.** It's measured in **hertz** (Hz), and 1 Hz is one wave per second.

A wave with the frequency $`f`$ makes $`f`$ full turns per second. In radians, that's $`2\pi f`$:

```math
y = a \sin(2\pi f t)
```

Compare that with [TR12](/tracks/trigonometry/tr12-how-fast-it-turns). The number in front of $`t`$ is an angular speed.

*The tone to which orchestras tune has 440 Hz. What's its formula?* It's $`y = a\sin(880\pi t)`$. Its period is $`\frac{1}{440}`$ of a second.

- A larger **amplitude** makes the tone louder.
- A larger **frequency** makes the tone higher. Twice the frequency is one octave.

## Two waves at once

Two tones sound together, and the air can only do one thing. It does the **sum**: at every moment, the two heights are added.

```graph
alt: Two dashed waves, sin 2x and sin 3x, and their sum. The sum has high and low hills and starts again after 2 pi, where a dot marks the end of its first period.
title: y = sin(2x) + sin(3x)
x: -0.3..13
y: -3..3
xstep: pi
ystep: 1
dashed curve (t, sin(2t)) for t in -0.3..13
dashed curve (t, sin(3t)) for t in -0.3..13
y = sin(2x) + sin(3x)
point (0, 0)
point (2pi, 0)
```

The sum isn't a sine wave anymore. But it still repeats. After how long? The first wave has the period $`\pi`$, and the second one $`\frac{2\pi}{3}`$. The sum starts again when **both** start again, so you need the shortest stretch that holds whole waves of each:

| Wave | Period | Waves in $`2\pi`$ |
|---|---|---|
| $`\sin 2x`$ | $`\pi`$ | 2 |
| $`\sin 3x`$ | $`\frac{2\pi}{3}`$ | 3 |

> **The period of a sum is the shortest stretch into which whole waves of every part fit.**

*What's the period of $`y = \sin 4x + \sin 6x`$?* The periods are $`\frac{\pi}{2}`$ and $`\frac{\pi}{3}`$. Two of the first and three of the second are both $`\pi`$ long. So it's $`\pi`$.

> [!NOTE]
> Sometimes there's no such stretch. $`\sin x + \sin \pi x`$ never repeats exactly, because $`2\pi`$ and 2 have no common multiple: $`\pi`$ is irrational. The [math tools](/math#period%28sin%28x%29%20%2B%20sin%28pi*x%29%29) say so, too.

## Any shape from sines

Add up sines in the right amounts, and you can get close to shapes that don't look like waves at all. Here, each step adds one more sine, always with an odd factor inside and one over it in front:

```math
y = \sin x + \frac{\sin 3x}{3} + \frac{\sin 5x}{5} + \dots
```

```graph
alt: A sum of sine waves with a slider for how many are added, from 1 to 5. With one it is a sine wave. With five it is almost a row of boxes, flat at the top and at the bottom with steep walls.
title: Building a box out of waves
x: -0.3..13
y: -1.6..1.6
xstep: pi
ystep: 1
slider n = 2 (1..5 step 1)
y = sin(x) + (1 + |n - 1.5|/(n - 1.5))*sin(3x)/6 + (1 + |n - 2.5|/(n - 2.5))*sin(5x)/10 + (1 + |n - 3.5|/(n - 3.5))*sin(7x)/14 + (1 + |n - 4.5|/(n - 4.5))*sin(9x)/18
```

The other way round, every sound that repeats can be taken apart into sines. Your ear does it, and so do music files and phone calls: they store how much of each frequency there is. The method is named after Joseph Fourier, and it's one of the most useful ideas in all of mathematics.

## Practice

1. A pendulum needs 4 seconds for one swing back and forth. What's its frequency, in Hz?
2. A wave has the frequency 50 Hz. What's its period, in seconds?
3. Which frequency does $`y = \sin(600\pi t)`$ have, in Hz, if $`t`$ is in seconds?
4. Which positive $`b`$ belongs to a tone with 100 Hz in $`y = \sin(bt)`$?
5. A tone has 440 Hz. How many Hz does the tone two octaves higher have?
6. What's the period of $`y = \sin x + \sin 5x`$?
7. What's the period of $`y = \sin 3x + \cos 6x`$?
8. What's the period of $`y = \sin \frac{x}{2} + \sin \frac{x}{3}`$?
9. What's the period of $`y = \cos \pi x + \sin \frac{\pi x}{2}`$?
10. What is the value of $`y = \sin 2x + \sin 3x`$ at $`x = \frac{\pi}{2}`$?

:::solution Answers
1. $`\frac{1}{4}`$, or 0.25.
2. $`\frac{1}{50}`$, or 0.02.
3. $`300`$, because $`2\pi f = 600\pi`$.
4. $`200\pi`$
5. $`1760`$, twice as many for each octave.
6. $`2\pi`$. The faster wave fits in five times.
7. $`\frac{2\pi}{3}`$. The period of the faster one, $`\frac{\pi}{3}`$, fits in twice.
8. $`12\pi`$, three waves with $`4\pi`$ and two with $`6\pi`$.
9. $`4`$, because the periods are 2 and 4.
10. $`-1`$, from $`0 + (-1)`$.
:::

## Self-check

> [!CHECK]
> - What's the difference between the period and the frequency?
> - What makes a tone louder, and what makes it higher?
> - How do you find the period of a sum?

## Checkpoint

That's unit 2. You can draw a wave, read one, and find one in the world. In [Endless waves](/decks/generate:waves), you get new ones on every run, and in [Waves](/decks/waves) you type every answer.
