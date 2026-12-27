---
title: "PC16: Lines with a clock"
group: "Unit 2: Curves that move, points in space"
summary: Start here, go that way. That's all a line needs.
---
## What you'll learn

- how to write a line as a start and a direction
- how fast a point moves along it
- why two paths can cross without a crash

## A start and an arrow

*You walk from $`A = (1, 2)`$ to $`B = (7, 5)`$ in one hour.* The way is the arrow $`B - A = (6, 3)`$ ([TR57](/tracks/trigonometry/tr57-arrows)). After $`t`$ hours, you've done $`t`$ times this arrow:

```math
x = 1 + 6t \qquad y = 2 + 3t
```

At $`t = 0`$, you're at $`A`$, and at $`t = 1`$, you're at $`B`$. Halfway, it's $`t = \frac{1}{2}`$ and $`(4, 3.5)`$.

> **A line is a start and t times an arrow.**

| Time | Where |
|---|---|
| $`0 \le t \le 1`$ | the segment from A to B |
| $`t \ge 0`$ | the ray from A through B |
| all $`t`$ | the whole line |

This form has no problem with an upright line. $`x = 3`$ and $`y = t`$ is one, and nobody has to divide by 0 for a slope.

## How fast?

In one unit of time, the point goes once along the arrow. So **the length of the arrow is the speed**. For the walk from above, in kilometers, it's

```math
\sqrt{6^2 + 3^2} \approx 6.7
```

kilometers per hour. The slope is there, too: 3 up for 6 to the right, so $`\frac{3}{6} = \frac{1}{2}`$.

## Do they crash?

Two ships sail straight ahead. The numbers are kilometers, and the time is in hours:

- Ship 1: $`x = 2t`$ and $`y = t + 1`$
- Ship 2: $`x = 10 - 2t`$ and $`y = t + 2`$

*Where do their paths cross?* The ships can be there at different times, so give the second one its own letter $`s`$:

```math
2t = 10 - 2s \qquad t + 1 = s + 2
```

The second equation says $`t = s + 1`$. Put it into the first one: $`2s + 2 = 10 - 2s`$, so $`s = 2`$ and $`t = 3`$. The paths cross at $`(6, 4)`$. But ship 2 is there after 2 hours, and ship 1 only after 3. No crash.

> [!PITFALL]
> Use **two** letters to find out where paths cross. Use **one** letter to find out if the ships meet, because then the time has to be the same.

## The closest moment

How near do they get? At the time $`t`$, the arrow from ship 1 to ship 2 is $`(10 - 4t, 1)`$. The square of its length is

```math
(10 - 4t)^2 + 1^2
```

A square is never negative, so this is smallest if $`10 - 4t = 0`$. That's after 2.5 hours, and then the ships are 1 km apart. Try it:

```graph
alt: Two ships on two straight paths that cross at (6, 4). A slider for the time moves both ships. They are closest after 2.5 hours, when they are 1 apart.
title: Two ships
size: equal
x: -1..11
y: 0..8
xstep: 1
ystep: 1
slider s = 1 (0..5 step 0.25)
dashed segment (0, 1) (10, 6)
dashed segment (10, 2) (0, 7)
point A = (2s, s + 1)
point B = (10 - 2s, s + 2)
segment A B
show "hours" = s
show "km apart" = dist(A, B)
```

Ships and planes do exactly this. Their computers know every start and every arrow, and they warn the captain long before the closest moment.

## Practice

1. You go from $`(2, 1)`$ to $`(5, -3)`$ in one second. What are $`x`$ and $`y`$ at the time $`t`$?
2. Where are you in problem 1 at $`t = 2`$?
3. And how fast are you, in units per second?
4. What's the point three quarters of the way from $`(0, 4)`$ to $`(8, 0)`$?
5. What's the slope of the line $`x = 1 + 2t`$, $`y = 4 - t`$?
6. At which time does it cross the x-axis?
7. Where do the paths $`x = 3t`$, $`y = t + 1`$ and $`x = 7 - t`$, $`y = t + 2`$ cross?
8. Do the two points of problem 7 meet?
9. Boat 1 is at $`(3t, 0)`$, and boat 2 at $`(10, 4t - 5)`$. At which time are they closest?
10. How far apart are they then?

:::solution Answers
1. $`x = 2 + 3t, y = 1 - 4t`$
2. $`(8, -7)`$
3. $`5`$, from $`\sqrt{3^2 + 4^2}`$.
4. $`(6, 1)`$
5. $`-\frac{1}{2}`$
6. $`t = 4`$
7. $`(6, 3)`$
8. No. The first one is there at $`t = 2`$, and the second one at $`t = 1`$.
9. $`t = 2`$. The square of the distance is $`(10 - 3t)^2 + (4t - 5)^2 = 25t^2 - 100t + 125`$.
10. $`5`$
:::

## Self-check

> [!CHECK]
> - What do the numbers in front of $`t`$ tell you?
> - When do you need two different letters for the time?
> - How do you get only the segment, and not the whole line?

## Checkpoint

Next, the point goes around in circles: [PC17](/tracks/precalculus/pc17-around-and-around).
