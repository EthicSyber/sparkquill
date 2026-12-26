---
title: "GE4: Where two lines cross"
group: "Unit 1: Points, lines and angles"
summary: Four angles, and only two sizes. You can prove it in three lines.
---
## What you'll learn

- what vertical angles are
- why they're always equal
- how to find all four angles from one

## Four angles at once

Two lines that cross make four angles. Turn the line and watch the numbers.

```graph
alt: Two lines that cross at the point O make four angles, numbered 1 to 4 around the point. A slider turns one of the lines. Angles 1 and 3 always have the same size, and so do angles 2 and 4.
grid: none
x: -5..5
y: -3.2..3.2
slider a = 50 (15..165 step 5)
point (0, 0)
line (-4, 0) (4, 0)
line (0, 0) (4*cos(a°), 4*sin(a°))
text (1.1*cos(a°/2), 1.1*sin(a°/2)) "1"
text (-1.1*sin(a°/2), 1.1*cos(a°/2)) "2"
text (-1.1*cos(a°/2), -1.1*sin(a°/2)) "3"
text (1.1*sin(a°/2), -1.1*cos(a°/2)) "4"
show "Angle 1" = a
show "Angle 2" = 180 - a
show "Angle 3" = a
show "Angle 4" = 180 - a
```

Angles that lie **opposite** each other, such as 1 and 3, are called **vertical angles**. The name has nothing to do with up and down. It comes from the vertex, which is all that they share.

It looks as if vertical angles are always equal. But that's only what it looks like in a few drawings. Is it true for **every** pair of lines?

## Why they're equal

Angles 1 and 2 are side by side on a straight line, so together they're 180°. Angles 2 and 3 are side by side on the **other** line, so together they're 180° too:

```math
\begin{aligned}
\angle 1 + \angle 2 &= 180^\circ \\
\angle 3 + \angle 2 &= 180^\circ
\end{aligned}
```

So $`\angle 1`$ is what's missing from 180° after angle 2, and $`\angle 3`$ is what's missing from 180° after the same angle 2. That's the same number both times.

> **Vertical angles are equal.**

You didn't measure anything, and you didn't use the size of any angle. That's why the rule is true for every two lines that cross. A rule with a reason like this is called a **theorem**, and the reason is its **proof**.

## From one angle to all four

*Two lines cross, and one angle is 48°. How large are the other three?*

- The one opposite is 48° too, because the two are vertical angles.
- The two next to it are $`180 - 48 = 132`$ degrees each, because each makes a line with it.

```graph
alt: Two crossing lines. The four angles are 48, 132, 48 and 132 degrees. The equal ones lie opposite each other.
title: Two sizes, each of them twice
grid: none
x: -5..5
y: -3..3
point (0, 0)
line (-4, 0) (4, 0)
line (0, 0) (cos(48°), sin(48°))
angle (1, 0) (0, 0) (cos(48°), sin(48°)) "48°"
angle 2 (cos(48°), sin(48°)) (0, 0) (-1, 0) "132°"
angle (-1, 0) (0, 0) (-cos(48°), -sin(48°)) "48°"
angle 2 (-cos(48°), -sin(48°)) (0, 0) (1, 0) "132°"
```

Check: $`48 + 132 + 48 + 132 = 360`$, a full turn.

## Vertical or next to each other?

With letters, the first step is to look at **where** the angles are.

*Two vertical angles are $`5x - 12`$ and $`3x + 20`$.* Vertical means equal:

```math
\begin{aligned}
5x - 12 &= 3x + 20 && \text{subtract } 3x \\
2x - 12 &= 20 && \text{add 12} \\
2x &= 32 && \text{divide by 2} \\
x &= 16
\end{aligned}
```

Both angles are $`5 \cdot 16 - 12 = 68`$ degrees.

*Two angles next to each other at a crossing are $`5x - 12`$ and $`3x + 20`$.* The same terms, but this time they add up to 180:

```math
\begin{aligned}
5x - 12 + 3x + 20 &= 180 && \text{add like terms} \\
8x + 8 &= 180 && \text{subtract 8} \\
8x &= 172 && \text{divide by 8} \\
x &= 21.5
\end{aligned}
```

> [!PITFALL]
> Opposite each other: **equal**. Next to each other: **add up to 180**. If you set neighbors equal, you say that both are 90°, and that's hardly ever true.

## Practice

Two lines cross.

1. One angle is 37°. How large is the angle opposite?
2. One angle is 37°. How large is an angle next to it?
3. One angle is 90°. How large are the other three?
4. Two vertical angles are $`2x + 15`$ and $`3x - 10`$. How large is each?
5. Two angles next to each other are $`4x`$ and $`x + 30`$. How large is the first one?
6. Two vertical angles are 124° together. How large is each?
7. Three of the four angles are 260° together. How large is the fourth?
8. Can the four angles be 60°, 110°, 60° and 130°?

:::solution Answers
1. 37°, because vertical angles are equal.
2. 143°, because $`180 - 37 = 143`$.
3. 90° each. The one opposite is equal, and $`180 - 90 = 90`$ for the others.
4. 65°. From $`2x + 15 = 3x - 10`$ comes $`x = 25`$, and $`2 \cdot 25 + 15 = 65`$.
5. 120°. From $`4x + x + 30 = 180`$ comes $`x = 30`$, and $`4 \cdot 30 = 120`$.
6. 62°, because they're equal and $`124 \div 2 = 62`$.
7. 100°, because $`360 - 260 = 100`$.
8. No. They fill a full turn, but 110° and 130° would have to be equal, and $`60 + 110 = 170`$ isn't a straight line.
:::

## Self-check

> [!CHECK]
> - Which two angles are vertical angles?
> - Can you say in your own words why they're equal?
> - Which equation belongs to angles next to each other?

## Checkpoint

When all four angles are the same, the lines are something special. [GE5](/tracks/geometry/ge05-halves-and-right-angles) is about those lines, and about cutting things in half.
