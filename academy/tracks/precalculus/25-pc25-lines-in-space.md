---
title: "PC25: Lines in space"
group: "Unit 2: Curves that move, points in space"
summary: There's no slope in space. But a start and an arrow still work.
---
## What you'll learn

- how to write a line in space
- where a line goes through a plane
- how two lines can miss each other without being parallel

## A start and an arrow, again

In space, a line has no slope and no single equation. An equation such as $`x + y + z = 1`$ is a plane. But the idea from [PC16](/tracks/precalculus/pc16-lines-with-a-clock) works without any change. *The line through $`A = (1, 2, 3)`$ and $`B = (3, 2, 7)`$:* the arrow is $`B - A = (2, 0, 4)`$, so

```math
x = 1 + 2t \qquad y = 2 \qquad z = 3 + 4t
```

> **One start, one arrow, and one equation for each direction.**

The same line has many such forms. You can start at $`B`$, or take $`(1, 0, 2)`$, half of the arrow.

## Through a plane

*A laser starts at $`(1, 0, 3)`$ and shines along $`(1, 2, -1)`$. Where does it hit the plane $`x + y + z = 8`$?* Every point of the ray is $`(1 + t, 2t, 3 - t)`$. Put it into the plane:

```math
\begin{aligned}
(1 + t) + 2t + (3 - t) &= 8 \\
4 + 2t &= 8 \\
t &= 2
\end{aligned}
```

At $`t = 2`$, the ray is at $`(3, 4, 1)`$. That's the point, and $`3 + 4 + 1 = 8`$ is right.

Computer games do this millions of times in a second. For every dot on the screen, they send a ray into the scene and ask which surface it hits first.

> [!PITFALL]
> If $`t`$ cancels out, the line is parallel to the plane. Then it never hits it, or it lies in it completely. You see it before, too: the dot product of the arrow and the normal is 0.

## Two lines

On paper, two lines cross or they're parallel. In space, there's a third way. Think of a road, and of a bridge over it: they don't meet, and they aren't parallel either. Such lines are called **skew**.

```graph
alt: Two skew lines in space. One runs along the floor parallel to the x-axis, the other one 2 above it, parallel to the y-axis. From above they seem to cross, but a dashed upright segment of length 2 is between them. A slider turns the view.
title: A road and a bridge
grid: none
x: -5..5
y: -3..4.5
slider w = 35 (0..90 step 5)
dashed segment (0, 0) (-3.5*sin(w°), -1.365*cos(w°)) "x"
dashed segment (0, 0) (3.5*cos(w°), -1.365*sin(w°)) "y"
dashed segment (0, 0) (0, 2.76) "z"
dashed segment (-1.5*sin(w°) + 1.5*cos(w°), -0.585*cos(w°) - 0.585*sin(w°)) (-1.5*sin(w°) + 1.5*cos(w°), 1.84 - 0.585*cos(w°) - 0.585*sin(w°))
segment (2*sin(w°) + 1.5*cos(w°), 0.78*cos(w°) - 0.585*sin(w°)) (-5*sin(w°) + 1.5*cos(w°), -1.95*cos(w°) - 0.585*sin(w°)) "road"
segment (-1.5*sin(w°) - 0.6*cos(w°), 1.84 - 0.585*cos(w°) + 0.234*sin(w°)) (-1.5*sin(w°) + 5*cos(w°), 1.84 - 0.585*cos(w°) - 1.95*sin(w°)) "bridge"
```

How to find out which case it is:

1. **Compare the arrows.** If one is a multiple of the other, the lines are parallel.
2. If not, **set the two lines equal**, with two different letters for the time. That gives three equations for two unknown numbers.
3. Solve two of them, and **check the third one**. If it's right, they cross. If not, they're skew.

*Do these two cross?*

- Line 1: $`x = 1 + t`$, $`y = 2 - t`$, $`z = t`$
- Line 2: $`x = 5 - s`$, $`y = s - 2`$, $`z = s`$

From $`z`$, $`t = s`$. Then $`1 + t = 5 - t`$, so $`t = 2`$. Check $`y`$: $`2 - 2 = 0`$, and $`2 - 2 = 0`$. They cross at $`(3, 0, 2)`$. With $`y = s - 1`$ in the second line, the check fails, and they'd be skew.

> [!TIP]
> The math tools solve all three at once: [`solve(1 + t = 5 - s, 2 - t = s - 2, t = s)`](/math#solve%281%20+%20t%20=%205%20-%20s,%202%20-%20t%20=%20s%20-%202,%20t%20=%20s%29). And `line((1, 2, 3), (3, 2, 7))` finds the line through two points.

## Practice

1. What's the line from $`(2, 0, 1)`$ to $`(5, 4, 1)`$, if you're there at $`t = 1`$?
2. Where are you on it at $`t = 3`$?
3. Where does $`x = t`$, $`y = 1 + t`$, $`z = 2 - t`$ hit the floor?
4. Where does $`x = 2t`$, $`y = 1 + t`$, $`z = 3`$ hit the plane $`x + y - z = 4`$?
5. In how many points does $`x = 1 + 2t`$, $`y = t`$, $`z = 3`$ hit the plane $`x - 2y + z = 1`$?
6. Where do $`x = t`$, $`y = 2t`$, $`z = 1 + t`$ and $`x = 3 - s`$, $`y = s`$, $`z = 2s - 2`$ cross?
7. Line 1 is $`x = t`$, $`y = 0`$, $`z = 0`$, and line 2 is $`x = 0`$, $`y = s`$, $`z = 1`$. How do they lie to each other?
8. Two lines have the arrows $`(4, -2, 6)`$ and $`(-2, 1, -3)`$, and no point in common. How do they lie to each other?
9. A drone starts at $`(0, 0, 10)`$ and flies straight toward $`(30, 40, 60)`$. Where is it at the height 35?

:::solution Answers
1. $`x = 2 + 3t, y = 4t, z = 1`$
2. $`(11, 12, 1)`$
3. $`(2, 3, 0)`$, at $`t = 2`$.
4. $`(4, 3, 3)`$, from $`3t - 2 = 4`$.
5. $`0`$. $`t`$ cancels out, and $`4 = 1`$ is wrong.
6. $`(1, 2, 2)`$, at $`t = 1`$ and $`s = 2`$.
7. They're skew. The arrows aren't multiples, and $`z`$ is 0 on one line and 1 on the other.
8. They're parallel, because the first arrow is -2 times the second one.
9. $`(15, 20, 35)`$, halfway.
:::

## Self-check

> [!CHECK]
> - Why does a line in space need three equations?
> - What does it mean if $`t`$ cancels out?
> - How do you tell skew lines from lines that cross?

## Checkpoint

One question is left, and it's the most useful one: [PC26](/tracks/precalculus/pc26-how-far-is-it).
