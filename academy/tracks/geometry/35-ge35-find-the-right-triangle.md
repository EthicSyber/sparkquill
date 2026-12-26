---
title: "GE35: Find the right triangle"
group: "Unit 5: Right triangles"
summary: Ladders, screens, boxes and points on a grid. The triangle is there, you only have to draw it.
---
## What you'll learn

- how to find distances by drawing a right triangle
- the distance between two points on a grid
- the diagonal of a box

## Draw it first

*A ladder of 6.5 m leans against a wall. Its foot is 2.5 m from the wall. How high does it reach?* The wall and the ground make a right angle, and the ladder is the hypotenuse:

```math
\begin{aligned}
h^2 + 2.5^2 &= 6.5^2 && \text{subtract } 2.5^2 \\
h^2 &= 36
\end{aligned}
```

It reaches 6 m high.

*A screen is 80 cm wide and 60 cm high. How long is its diagonal?* That's $`\sqrt{80^2 + 60^2} = 100`$, so 100 cm. When a shop says "a 55-inch TV", it means the diagonal.

> [!TIP]
> No right angle in sight? Drop a perpendicular. An isosceles triangle has an altitude that cuts its base in half, and there are two right triangles.

*An isosceles triangle has two sides of 13 and a base of 10. How high is it?*

```graph
alt: An isosceles triangle A B C with two sides of 13. The altitude from C meets the base at M and cuts it into two halves of 5.
title: Two right triangles
grid: none
x: -1..11
y: -1.2..13.2
point A = (0, 0)
point B = (10, 0)
point C = (5, 12)
point M = (5, 0)
polygon A B C
segment C M
equal A M
equal M B
angle C M B
text (1.6, 6.4) "13"
text (8.4, 6.4) "13"
text (2.5, -0.8) "5"
text (7.5, -0.8) "5"
```

Half the base is 5, so the altitude is $`\sqrt{13^2 - 5^2} = 12`$ long.

## Between two points

How far is it from $`A(1, 2)`$ to $`B(7, 5)`$? Go to the right first and then up. That makes a right angle at the corner:

```graph
alt: The points A at 1, 2 and B at 7, 5 on a grid. A level segment and an upright one make a right triangle with the segment A B.
title: 6 to the right, 3 up
x: 0..8
y: 0..6
point A = (1, 2)
point B = (7, 5)
segment A B
segment A (7, 2)
segment (7, 2) B
text (4, 1.5) "6"
text (7.4, 3.5) "3"
```

The legs are $`7 - 1 = 6`$ and $`5 - 2 = 3`$, so the distance is $`\sqrt{6^2 + 3^2} = \sqrt{45} = 3\sqrt{5}`$, about 6.71.

> **The distance between $`(x_1, y_1)`$ and $`(x_2, y_2)`$ is $`\sqrt{(x_2 - x_1)^2 + (y_2 - y_1)^2}`$.**

The little numbers only tell the two points apart. Whether you subtract one way or the other doesn't matter, because a square is never negative.

> [!PITFALL]
> Watch the signs. From -3 to 4 it's $`4 - (-3) = 7`$ and not 1.

## Twice in a row: a box

*How long a stick fits into a box that's 4 wide, 12 long and 3 high?* The longest place goes from one corner to the one that's farthest away. Do it in two steps.

First the diagonal of the bottom: $`d^2 = 4^2 + 12^2 = 160`$. This diagonal lies flat, and the edge going up makes a right angle with it. So there's a second right triangle:

```math
\begin{aligned}
s^2 &= 160 + 3^2 && \text{compute the square} \\
s^2 &= 169
\end{aligned}
```

The stick may be 13 long. In one line, that's

> **The diagonal of a box is $`\sqrt{a^2 + b^2 + c^2}`$.**

The same rule gives the distance between two points in space, and with it every 3D game knows how far away an enemy is.

## Practice

1. A ladder of 5 m stands 1.4 m from a wall. How many meters high does it reach?
2. A field is 90 m by 120 m. How much shorter is the diagonal than the way along two sides?
3. An isosceles triangle has sides of 17, 17 and 16. How long is the altitude to the base?
4. How far is it from $`(2, 1)`$ to $`(10, 7)`$?
5. How far is it from $`(-3, 4)`$ to $`(2, -8)`$?
6. A rhombus has diagonals of 10 and 24. How long are its sides?
7. How long is the diagonal of a box of 2 by 3 by 6?
8. A square has a diagonal of 10. How long is its side?
9. Is $`(1, 1)`$ or $`(6, 0)`$ closer to $`(3, 4)`$?

:::solution Answers
1. 4.8, because $`\sqrt{5^2 - 1.4^2} = 4.8`$.
2. 60. The diagonal is $`\sqrt{90^2 + 120^2} = 150`$ long, and $`90 + 120 - 150 = 60`$.
3. 15, because half the base is 8, and $`\sqrt{17^2 - 8^2} = 15`$.
4. 10, because $`\sqrt{8^2 + 6^2} = 10`$.
5. 13, because $`\sqrt{5^2 + 12^2} = 13`$.
6. 13. The halves of the diagonals are the legs, and $`\sqrt{5^2 + 12^2} = 13`$.
7. 7, because $`\sqrt{2^2 + 3^2 + 6^2} = 7`$.
8. $`5\sqrt{2}`$, about 7.07. Two equal squares make 100, so it's $`\sqrt{100 \div 2} = 5\sqrt{2}`$.
9. $`(1, 1)`$. It's $`\sqrt{4 + 9} = \sqrt{13}`$ away, and the other one is $`\sqrt{9 + 16} = \sqrt{25}`$ away.
:::

## Self-check

> [!CHECK]
> - Where does the right angle come from when you measure between two points?
> - What do you do with an isosceles triangle?
> - Why does the box need the theorem twice?

## Checkpoint

Until now the right angle was given. Can three lengths tell you that there is one? [GE36](/tracks/geometry/ge36-the-other-way-around).
