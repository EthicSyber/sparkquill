---
title: "GE3: Angles that add up"
group: "Unit 1: Points, lines and angles"
summary: A right angle is 90, a line is 180, a full turn is 360. From these three numbers you can find almost any angle.
---
## What you'll learn

- why angles next to each other add up
- the three sums to remember: 90, 180 and 360
- how to find angles with an equation

## Side by side

Two angles that share a vertex and one side, and don't overlap, are **adjacent**. Turn through the first, then on through the second, and you've turned through both. So their sizes add up, like the parts of a segment.

```graph
alt: Three rays from the point O. The angle between the first two is 35 degrees, and the angle between the second and the third is 45 degrees.
title: 35° and 45° make 80°
grid: none
x: -0.5..6
y: -0.7..5.1
point O = (0, 0)
point A = (5, 0)
point B = (5*cos(35°), 5*sin(35°))
point C = (4.5*cos(80°), 4.5*sin(80°))
segment O A
segment O B
segment O C
angle A O B "35°"
angle 2 B O C "45°"
```

The whole angle $`\angle AOC`$ is $`35 + 45 = 80`$ degrees.

## Three sums to remember

| What the angles make | Sum | Name for two such angles |
|---|---|---|
| a right angle | 90° | **complementary** |
| a straight line | 180° | **supplementary** |
| a full turn around a point | 360° | |

*One angle is 34°. What's its complement?* It's what is missing from 90:

```math
90 - 34 = 56
```

*And its supplement?* That's what is missing from 180:

```math
180 - 34 = 146
```

Complementary angles don't have to touch. A 30° angle on this page and a 60° angle on the next are complementary, because their sizes add up to 90°.

> [!TIP]
> Mixing up the two words? They're in the order of the alphabet and in the order of size: **c**omplementary is 90, **s**upplementary is 180.

## Two angles on a line

Two adjacent angles whose outer sides make a straight line are a **linear pair**. Together they are half a turn, so they're always supplementary. Turn the ray, and watch one angle grow by exactly what the other one loses:

```graph
alt: A straight line with a ray that starts at the point O on it. The ray makes two angles with the line, and a slider turns it. The two angles always add up to 180 degrees.
grid: none
x: -5..5
y: -0.7..4.5
slider a = 65 (10..170 step 5)
point O = (0, 0)
point A = (4, 0)
point B = (4*cos(a°), 4*sin(a°))
point C = (-4, 0)
line C A
ray O B
angle A O B "1"
angle 2 B O C "2"
show "Angle 1" = a
show "Angle 2" = 180 - a
```

## All around a point

*Three angles meet at a point and fill the whole turn. Two of them are 110° and 135°. How large is the third?*

```math
360 - 110 - 135 = 115
```

## With a letter

*Two angles are supplementary. One is 30° larger than twice the other. How large are they?*

Call the smaller one $`x`$. Then the larger one is $`2x + 30`$. Leave the degree sign out while you calculate, and put it back at the end.

```math
\begin{aligned}
x + (2x + 30) &= 180 && \text{add like terms} \\
3x + 30 &= 180 && \text{subtract 30} \\
3x &= 150 && \text{divide by 3} \\
x &= 50
\end{aligned}
```

The angles are 50° and $`2 \cdot 50 + 30 = 130`$ degrees. Check: $`50 + 130 = 180`$.

> [!PITFALL]
> A drawing can fool your eye. Two angles that look like a right angle may be 88° together. You can only use 90 or 180 if the question says so, or if there's a small square or a straight line in the drawing.

## Practice

1. What's the complement of 71°?
2. What's the supplement of 71°?
3. Two angles make a straight line. One is 143°. How large is the other one?
4. Four angles fill a full turn. Three of them are 90°, 75° and 120°. How large is the fourth?
5. Two complementary angles are $`x`$ and $`4x`$. How large is the smaller one?
6. Two angles on a line are $`3x + 10`$ and $`2x - 5`$. How large is the first one?
7. An angle is as large as its complement. How large is it?
8. An angle is 24° larger than its supplement. How large is it?
9. Can two obtuse angles be supplementary?

:::solution Answers
1. 19°, because $`90 - 71 = 19`$.
2. 109°, because $`180 - 71 = 109`$.
3. 37°, because $`180 - 143 = 37`$.
4. 75°, because $`360 - 90 - 75 - 120 = 75`$.
5. 18°. From $`x + 4x = 90`$ comes $`x = 18`$.
6. 115°. From $`3x + 10 + 2x - 5 = 180`$ comes $`x = 35`$, and $`3 \cdot 35 + 10 = 115`$.
7. 45°. From $`x + x = 90`$ comes $`x = 45`$.
8. 102°. From $`x + 24 + x = 180`$ comes $`x = 78`$, the supplement, and $`78 + 24 = 102`$.
9. No. Each one is more than 90°, so together they're more than 180°.
:::

## Self-check

> [!CHECK]
> - Which sum belongs to complementary angles, and which to supplementary ones?
> - What is a linear pair?
> - When may you use 180 in a drawing?

## Checkpoint

One line and one ray gave you two angles. What happens when two whole lines cross? Then there are four, and one of them is enough to know them all: [GE4](/tracks/geometry/ge04-where-two-lines-cross).
