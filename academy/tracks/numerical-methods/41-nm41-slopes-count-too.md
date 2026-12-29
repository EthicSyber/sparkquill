---
title: "NM41: Slopes count, too"
group: "Unit 3: Curves through points"
summary: A cubic can hit two points and two slopes, so pieces meet without a corner.
---
## What you'll learn

- how a cubic fits two points and two slopes
- how pieces meet without a corner
- why buttons and cameras move along a cubic

## Four wishes, four numbers

A line fits two wishes: a value at the start and a value at the end. If you also want to choose the **slope** at both ends, you have four wishes. A cubic $`a + bx + cx^2 + dx^3`$ has four numbers. That fits.

Take a piece from $`(0, 0)`$ to $`(1, 2)`$. It should start with the slope 1 and end flat, with the slope 0. The first two wishes at 0 are easy: $`a = 0`$ and $`b = 1`$. At 1, you need

```math
\begin{aligned} 1 + c + d &= 2 \\ 1 + 2c + 3d &= 0 \end{aligned}
```

That gives $`c = 4`$ and $`d = -3`$, so the piece is $`p(x) = x + 4x^2 - 3x^3`$.

```graph
alt: Cubic pieces from (0, 0) to (1, 2). Two sliders set the slope at the start and at the end, and the curve bends to fit both.
title: Two points and two slopes
x: -0.6..1.6
y: -1..3.5
xstep: 1
ystep: 1
slider m = 1 (-5..8 step 1)
slider w = 0 (-5..8 step 1)
y = m*x + (6 - 2m - w)*x^2 + (m + w - 4)*x^3 for x in 0..1
dashed segment (-0.25, -0.25m) (0.25, 0.25m)
dashed segment (0.75, 2 - 0.25w) (1.25, 2 + 0.25w)
point (0, 0)
point (1, 2)
```

This is a **Hermite piece**, after Charles Hermite. Move the sliders. Both ends stay where they are, and the curve bends so that it leaves and arrives just as you say.

## Without a system

On a range from $`a`$ to $`b`$ with the length $`h`$, let $`d = \frac{v - u}{h}`$ be the slope of the straight way. With the slopes $`m`$ and $`w`$ at the ends, it's always

```math
p(x) = u + m(x - a) + \frac{3d - 2m - w}{h}(x - a)^2 + \frac{m + w - 2d}{h^2}(x - a)^3
```

If both slopes are the same as $`d`$, the last two terms are 0, and you're back at the line.

## Start gently, end gently

The most famous piece goes from 0 to 1 and is flat at both ends:

```math
s(t) = 3t^2 - 2t^3
```

```graph
alt: An S-shaped curve from (0, 0) to (1, 1). It starts flat, is steepest in the middle and ends flat. The dashed straight line goes from the same start to the same end.
title: Start gently, end gently
x: -0.2..1.2
y: -0.2..1.2
size: equal
xstep: 0.5
ystep: 0.5
y = 3x^2 - 2x^3 for x in 0..1
dashed segment (0, 0) (1, 1)
point (0, 0)
point (1, 1)
```

A lift that moves along the straight line would jerk at the start and at the end. With $`s(t)`$, it starts softly and stops softly. That's why it's in countless games and apps, where it's called **smoothstep**.

## Pieces that meet

If two neighbors agree on the slope at their common point, there's no corner. But where do you get the slopes? Sometimes, you know them: a car knows its place and its speed. If not, you can guess. Take the slope from the point before to the point after:

```math
m_k = \frac{y_{k + 1} - y_{k - 1}}{x_{k + 1} - x_{k - 1}}
```

Then each piece only depends on four points near it, and there's no system to solve. Many cameras in games fly along such a curve.

> [!PITFALL]
> A slope isn't free to choose if you want a natural curve. If it's far too steep, the curve makes a big loop up or down before it arrives. Try 8 with the slider.

> [!TIP]
> `hermite([0, 0], 1, [1, 2], 0)` ([try it](/math#hermite%28%5B0%2C%200%5D%2C%201%2C%20%5B1%2C%202%5D%2C%200%29)) finds the cubic: first point, its slope, second point, its slope.

## Practice

1. How many wishes can a cubic fulfill?
2. $`p(x) = x + 4x^2 - 3x^3`$. What's $`p\left(\frac{1}{2}\right)`$? Write a fraction.
3. What's its slope at $`\frac{1}{2}`$? Write a fraction.
4. $`s(t) = 3t^2 - 2t^3`$. What's $`s\left(\frac{1}{2}\right)`$?
5. And $`s\left(\frac{1}{4}\right)`$? Write a fraction.
6. What's the slope of $`s`$ at $`t = \frac{1}{2}`$?
7. Three points are $`(0, 1)`$, $`(1, 5)`$ and $`(3, 7)`$. Guess the slope at the middle one from its neighbors.
8. A piece goes from $`(0, 0)`$ to $`(1, 0)`$ with the slopes 1 and 1. What's the number in front of $`x^3`$?
9. A piece goes from $`(1, 3)`$ to $`(4, 9)`$ with the slopes 2 and 2. What is it?

:::solution Answers
1. $`4`$. One for each of its numbers
2. $`\frac{9}{8}`$. $`\frac{1}{2} + 1 - \frac{3}{8}`$
3. $`\frac{11}{4}`$. $`1 + 8x - 9x^2`$ is $`1 + 4 - \frac{9}{4}`$ there.
4. $`\frac{1}{2}`$. $`\frac{3}{4} - \frac{1}{4}`$
5. $`\frac{5}{32}`$. $`\frac{3}{16} - \frac{1}{32}`$
6. $`\frac{3}{2}`$. $`6t - 6t^2`$
7. $`2`$. $`\frac{7 - 1}{3 - 0}`$
8. $`2`$. $`1 + 1 - 2 \cdot 0`$
9. The line $`y = 2x + 1`$. The slope of the straight way is 2, too.
:::

## Self-check

> [!CHECK]
> - Why does it take a cubic for two points and two slopes?
> - When do two pieces meet without a corner?
> - Where can the slopes come from?

## Checkpoint

There are no corners anymore. But you had to guess the slopes. Is there a best choice, one that makes the whole curve as calm as it can be? Shipbuilders knew it long before there were computers. They used a strip of wood. [NM42](/tracks/numerical-methods/nm42-a-ruler-that-bends).
