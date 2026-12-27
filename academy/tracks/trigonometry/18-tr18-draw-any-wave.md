---
title: "TR18: Draw any wave"
group: "Unit 2: Waves"
summary: Four numbers and five points: that's all it takes to draw every wave there is.
---
## What you'll learn

- a plan that draws every sine and cosine wave
- how to check your drawing

## The four numbers

Every wave can be written like this:

```math
y = a \sin(b(x - h)) + k
```

| Number | What it does | How to use it |
|---|---|---|
| $`k`$ | the midline | draw the line $`y = k`$ |
| $`a`$ | the amplitude | go up and down by its size |
| $`b`$ | the length | the period is $`\frac{2\pi}{b}`$ |
| $`h`$ | the start | begin at $`x = h`$ |

The same holds with a cosine. Only the first point is different: the cosine starts at the top.

## The plan

*Draw $`y = 3\sin\left(2x - \frac{\pi}{2}\right) + 1`$.*

**1. Tidy up.** Take the 2 out of the brackets: $`y = 3\sin\left(2\left(x - \frac{\pi}{4}\right)\right) + 1`$.

**2. Heights.** The midline is $`y = 1`$, and the amplitude is 3. So the top is 4, and the bottom is -2.

**3. Length.** The period is $`\frac{2\pi}{2} = \pi`$. A quarter of it is $`\frac{\pi}{4}`$. That's the step from one point to the next.

**4. Five points.** Begin at $`\frac{\pi}{4}`$ and take four steps: middle, top, middle, bottom, middle.

| $`x`$ | $`\frac{\pi}{4}`$ | $`\frac{\pi}{2}`$ | $`\frac{3\pi}{4}`$ | $`\pi`$ | $`\frac{5\pi}{4}`$ |
|---|---|---|---|---|---|
| $`y`$ | $`1`$ | $`4`$ | $`1`$ | $`-2`$ | $`1`$ |

**5. Join them** with a smooth curve, and go on in both directions.

```graph
alt: A wave between -2 and 4 around the dashed midline y = 1. Five points are marked: the middle at pi over 4, the top at pi over 2, the middle at 3 pi over 4, the bottom at pi, and the middle at 5 pi over 4.
title: Five points carry the wave
x: -0.8..5.6
y: -3..5
xstep: pi/4
ystep: 1
y = 3sin(2x - pi/2) + 1
dashed segment (-0.8, 1) (5.6, 1)
point (pi/4, 1)
point (pi/2, 4)
point (3pi/4, 1)
point (pi, -2)
point (5pi/4, 1)
```

## When a is negative

With a minus in front, the wave goes **down** first: middle, bottom, middle, top, middle. For $`-\cos`$, it starts at the bottom.

## Check one point

Put one of the points into the formula. For the top, at $`x = \frac{\pi}{2}`$:

```math
3\sin\left(2 \cdot \frac{\pi}{2} - \frac{\pi}{2}\right) + 1 = 3\sin \frac{\pi}{2} + 1 = 4
```

It fits. If you check a top or a bottom, you've checked all four numbers at once.

> [!TIP]
> Choose the scale of the x-axis **after** you know the period. If a quarter of the period is two squares wide, all five points lie on lines of the paper.

## Try it yourself

Move the four sliders, and guess what will happen before you let go.

```graph
alt: A wave with four sliders, for the amplitude a, the factor b, the shift h and the midline k. A dashed line shows the midline, and a dot the start of the wave.
title: y = a sin(b(x - h)) + k
x: -2..12
y: -6..8
xstep: 1
ystep: 1
slider a = 3 (-4..4 step 0.5)
slider b = 1 (0.5..3 step 0.5)
slider h = 1 (-2..4 step 0.5)
slider k = 1 (-2..3 step 0.5)
y = a*sin(b(x - h)) + k
dashed segment (-2, k) (12, k)
point (h, k)
show "Period" = 2pi/b
```

## Practice

For problems 1 to 5, take the wave $`y = 4\sin\left(3x - \pi\right) - 2`$.

1. What's the period of $`y = 4\sin(3x - \pi) - 2`$?
2. Where does the first of the five points lie? Write it as $`(x, y)`$.
3. How long is the step from one of the five points to the next?
4. Where does the second point, the top, lie? Write it as $`(x, y)`$.
5. What's the lowest value of $`y = 4\sin(3x - \pi) - 2`$?
6. What's the value of $`y = 2\cos \frac{\pi x}{3} + 5`$ at $`x = 0`$?
7. Which is the first lowest place of $`y = 2\cos \frac{\pi x}{3} + 5`$ to the right of 0? Give the $`x`$.
8. A sine wave has the amplitude 5, the period $`\pi`$, the midline $`y = 3`$ and no shift. It goes up first. What's its formula?
9. A cosine wave has the amplitude 2, the period 8 and the midline $`y = 0`$. It has its top at $`x = 1`$. What's its formula?
10. Does $`y = -3\sin 2x + 4`$ go up or down first, to the right of $`x = 0`$?

:::solution Answers
1. $`\frac{2\pi}{3}`$
2. $`\left(\frac{\pi}{3}, -2\right)`$, because $`3x - \pi`$ is 0 there.
3. $`\frac{\pi}{6}`$, a quarter of the period.
4. $`\left(\frac{\pi}{2}, 2\right)`$, one step to the right and 4 up.
5. $`-6`$, from $`-2 - 4`$.
6. $`7`$, the top.
7. $`x = 3`$, half of the period 6.
8. $`y = 5\sin 2x + 3`$
9. $`y = 2\cos\left(\frac{\pi}{4}(x - 1)\right)`$
10. Down, because of the minus.
:::

## Self-check

> [!CHECK]
> - In which order do you use the four numbers?
> - How long is the step between two of the five points?
> - What changes for a cosine, and what for a minus in front?

## Checkpoint

From a formula to a picture works. Now go back: [TR19](/tracks/trigonometry/tr19-from-a-picture-to-a-formula).
