---
title: "TR19: From a picture to a formula"
group: "Unit 2: Waves"
summary: Somebody shows you a wave. Measure four things, and you can write down its formula.
---
## What you'll learn

- how to read the four numbers off a graph
- why the cosine is often the easier choice
- how one wave gets several right formulas

## Measure it

*Which formula belongs to this wave?*

```graph
alt: A wave between 3 and 7. It has a highest place at (1, 7), the next lowest place at (4, 3), and the next highest place at (7, 7).
title: A wave without a name
x: -3..12
y: 0..9
xstep: 1
ystep: 1
y = 2cos(pi/3*(x - 1)) + 5
point (1, 7)
point (4, 3)
point (7, 7)
```

**Heights.** The top is at 7, and the bottom is at 3.

```math
k = \frac{7 + 3}{2} = 5 \qquad a = \frac{7 - 3}{2} = 2
```

**Length.** From one top to the next, it's $`7 - 1 = 6`$. So the period is 6:

```math
b = \frac{2\pi}{6} = \frac{\pi}{3}
```

**Start.** The cosine starts at a top, and there's a top at $`x = 1`$. So $`h = 1`$, and the formula is done:

```math
y = 2\cos\left(\frac{\pi}{3}(x - 1)\right) + 5
```

> [!TIP]
> Tops and bottoms are easy to see, because the curve turns around there. So choose a **cosine** and start it at a top. With a sine, you'd have to find the place where the curve crosses its midline.

## Check it

The bottom has to be at $`x = 4`$, with the height 3:

```math
2\cos\left(\frac{\pi}{3} \cdot 3\right) + 5 = 2\cos \pi + 5 = 3
```

## Only half a wave

Often you see a top and the bottom that comes after it, and nothing more. That's **half** a period. *A wave has a top at $`x = 2`$ and the next bottom at $`x = 7`$. How long is it?* Half of it is 5, so the period is 10.

From a top to the next crossing of the midline, it's a **quarter** of a period.

## Other names for the same wave

Your neighbor starts with a sine. This wave crosses its midline on the way up a quarter of a period before the top. A quarter of 6 is 1.5, so that's at $`1 - 1.5 = -0.5`$:

```math
y = 2\sin\left(\frac{\pi}{3}(x + 0.5)\right) + 5
```

And somebody else starts with a bottom, at $`x = 4`$, and a minus:

```math
y = -2\cos\left(\frac{\pi}{3}(x - 4)\right) + 5
```

All three are right. They're the same curve. To compare two formulas, put in a few values of $`x`$, or draw both.

## Practice

A wave has a top at $`(2, 9)`$ and the next bottom at $`(6, 1)`$. Problems 1 to 5 are about it.

1. What's its midline?
2. What's its amplitude?
3. What's its period?
4. Which positive $`b`$ belongs to that period?
5. Write it as a cosine with a plus in front.
6. A wave has two tops next to each other at $`x = 3`$ and $`x = 3 + \pi`$. Which positive $`b`$ belongs to it?
7. A wave has a top at $`x = 5`$, and it crosses its midline at $`x = 6`$ for the first time after that. What's its period?
8. A wave starts at its lowest place, $`(0, 2)`$, and reaches its top at $`(4, 10)`$. Write it as a cosine without a shift.
9. A wave has the midline $`y = 0`$. It crosses it at $`x = 0`$ on the way up and has its first top at $`(\pi, 3)`$. Write it as a sine.
10. What's the value of the wave from problem 5 at $`x = 4`$?

:::solution Answers
1. $`y = 5`$, from $`\frac{9 + 1}{2}`$.
2. $`4`$, from $`\frac{9 - 1}{2}`$.
3. $`8`$, because 4 is only half of it.
4. $`\frac{\pi}{4}`$, from $`\frac{2\pi}{8}`$.
5. $`y = 4\cos\left(\frac{\pi}{4}(x - 2)\right) + 5`$
6. $`2`$, from $`\frac{2\pi}{\pi}`$.
7. $`4`$, because 1 is a quarter of it.
8. $`y = -4\cos \frac{\pi x}{4} + 6`$. The minus makes it start at the bottom.
9. $`y = 3\sin \frac{x}{2}`$, because $`\pi`$ is a quarter of the period $`4\pi`$.
10. $`5`$, the midline. That's a quarter of a period after the top.
:::

## Self-check

> [!CHECK]
> - Which two points of the graph do you look for first?
> - What part of the period lies between a top and the next bottom?
> - Why can two different formulas both be right?

## Checkpoint

There's one function whose graph you haven't seen yet, and it's no wave: [TR20](/tracks/trigonometry/tr20-the-graph-of-the-tangent).
