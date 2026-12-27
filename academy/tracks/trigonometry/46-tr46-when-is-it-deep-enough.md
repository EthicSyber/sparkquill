---
title: "TR46: When is it deep enough?"
group: "Unit 4: Inverse functions and equations"
summary: A wave tells you how high the water is at three o'clock. An equation tells you when you can leave.
---
## What you'll learn

- how to turn "when" into an equation with a wave
- how to find out for how long something stays above a limit

## The harbor

In a harbor, the depth of the water in meters, $`t`$ hours after midnight, is

```math
d = 2\cos\left(\frac{\pi}{6}t\right) + 5
```

You know this kind of wave from [TR22](/tracks/trigonometry/tr22-tides-wheels-and-long-days). It's between 3 and 7 meters deep, and the period is 12 hours. A ship needs 6 meters. **When can it leave?**

```graph
alt: The depth of the water over 24 hours, a wave between 3 and 7 meters. A level dashed line shows the depth that the ship needs, and a slider changes it. At 6 meters, the wave meets the line at 2, 10, 14 and 22 hours.
title: Depth of the water over a day
x: -1..25
y: 0..8
xstep: 2
ystep: 1
slider s = 6 (3..7 step 0.5)
y = 2cos(pi/6*x) + 5 for 0..24
dashed line (0, s) (1, s)
point (6/pi*acos((s - 5)/2), s)
point (12 - 6/pi*acos((s - 5)/2), s)
show "Hours in a row below the limit" = 12 - 12/pi*acos((s - 5)/2)
```

Put 6 in for the depth and unwrap the cosine:

```math
\begin{aligned}
2\cos\left(\frac{\pi}{6}t\right) + 5 &= 6 \\
\cos\left(\frac{\pi}{6}t\right) &= \frac{1}{2} && \text{unwrap it} \\
\frac{\pi}{6}t &= \frac{\pi}{3} + 2\pi n && \text{the first angle} \\
\frac{\pi}{6}t &= -\frac{\pi}{3} + 2\pi n && \text{the second one} \\
t &= 2 + 12n && \text{times } \frac{6}{\pi} \\
t &= -2 + 12n
\end{aligned}
```

In one day, that's 2, 10, 14 and 22 o'clock.

> **"When" asks for all solutions in a stretch of time. The period tells you when they come back.**

## For how long?

At midnight, the water is 7 meters deep. It falls to 6 meters at 2 o'clock, and is back at 6 meters at 10 o'clock. So the ship can leave from midnight to 2, from 10 to 14, and from 22 on. In the middle of the day, that's a window of **4 hours**.

As an inequality, it's $`2\cos\left(\frac{\pi}{6}t\right) + 5 \ge 6`$. The math tools solve it for you:

`solve(2cos(pi/6*t) + 5 >= 6, 0 <= t <= 24)`

## When the numbers aren't nice

The ship is loaded, and now it needs 6.5 meters. Then $`\cos\left(\frac{\pi}{6}t\right) = 0.75`$. No special angle has this cosine, so use the inverse:

```math
\frac{6}{\pi}\cos^{-1} 0.75 \approx 1.38
```

So 1.38 hours after high water, it's too late. That's about 1 hour and 23 minutes, and the window is twice as long, because the wave falls as fast as it climbs.

> [!PITFALL]
> The $`\frac{\pi}{6}t`$ in the brackets is in **radians**. If your calculator is set to degrees, $`\cos^{-1} 0.75`$ gives 41.4, and the ship leaves on the wrong day.

## The plan

1. Write the wave, or take the one you're given.
2. Put the wanted height in for the wave.
3. Unwrap the sine or cosine.
4. Find both angles, with $`+ 2\pi n`$.
5. Solve for the time, and keep what fits the question.
6. Ask yourself whether the answer makes sense in the story.

## Practice

For problems 1 to 4, the depth of a harbor is $`d = 3\cos\left(\frac{\pi}{6}t\right) + 8`$, in meters and in hours after midnight.

1. How deep is the water at $`t = 4`$?
2. When is it 8 meters deep for the first time after midnight?
3. Solve $`3\cos\left(\frac{\pi}{6}t\right) + 8 = 9.5`$ for $`0 \le t < 24`$.
4. A ship needs 9.5 meters. For how many hours in a row is the water deep enough, around noon?

A seat on a Ferris wheel is $`h = 12 - 10\cos\left(\frac{\pi}{15}t\right)`$ meters high, $`t`$ seconds after the start.

5. When is the seat 17 meters high for the first time?
6. For how many seconds of each turn is it higher than 17 meters?
7. When is it at the top for the first time?

And two more:

8. A swing is $`x = 40\sin(2t)`$ centimeters from the middle after $`t`$ seconds. When is it 20 centimeters from the middle for the first time? Give the exact value.
9. The voltage of a socket is $`v = 325\sin(100\pi t)`$. After how many seconds does it reach 325 volts for the first time?

:::solution Answers
1. $`6.5`$ meters, from $`3 \cdot \left(-\frac{1}{2}\right) + 8`$.
2. $`3`$, when the cosine is 0 for the first time.
3. $`t = 2`$ or $`t = 10`$ or $`t = 14`$ or $`t = 22`$
4. $`4`$ hours, from 10 to 14.
5. $`10`$ seconds, because $`\cos\left(\frac{\pi}{15}t\right) = -\frac{1}{2}`$.
6. $`10`$ seconds, from 10 to 20.
7. $`15`$ seconds, half of the period of 30.
8. $`\frac{\pi}{12}`$ seconds, about 0.26, from $`2t = \frac{\pi}{6}`$.
9. $`0.005`$ seconds, because $`100\pi t = \frac{\pi}{2}`$.
:::

## Self-check

> [!CHECK]
> - What does "when" ask for?
> - How do you find out for how long the water is deep enough?
> - Why must the calculator be set to radians here?

## Checkpoint

That's unit 4. Test yourself with [Trigonometric equations](/decks/trigonometric-equations), where you type the answers, or practice without end with [Endless trigonometric equations](/decks/generate:trig-equations).
