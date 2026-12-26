---
title: "GE30: Parallel lines cut in the same ratio"
group: "Unit 4: Similar shapes"
summary: How to cut a stick into five equal parts without measuring it.
---
## What you'll learn

- how a parallel line cuts the sides of a triangle
- the same for three parallel lines
- how a bisector cuts the opposite side

## In a triangle

$`DE`$ is parallel to $`AB`$. You know that $`\triangle DEC \sim \triangle ABC`$. Look at the **pieces** of the two sides now:

```graph
alt: A triangle A B C with the segment D E parallel to A B. C D = 6, D A = 4, C E = 9, and E B is unknown.
title: The same ratio on both sides
grid: none
x: -1..9
y: -0.9..6
point A = (0, 0)
point B = (8, 0)
point C = (2.6, 5.4)
point D = (1.04, 2.16)
point E = (5.84, 2.16)
polygon A B C
segment D E
parallel A B
parallel D E
text (1.2, 3.9) "6"
text (0, 1.2) "4"
text (4.8, 4) "9"
text (7.4, 1.3) "?"
```

> **A line parallel to one side of a triangle cuts the other two sides in the same ratio.**

```math
\frac{CD}{DA} = \frac{CE}{EB}
```

*Why?* The large triangle is $`k`$ times as large as the small one. So $`CA = k \cdot CD`$, and the piece $`DA`$ is what's left: $`k \cdot CD - CD`$, or $`(k - 1) \cdot CD`$. On the other side, $`EB = (k - 1) \cdot CE`$, with the same $`k`$. So both sides are cut in the ratio 1 to $`k - 1`$.

*How long is $`EB`$ in the drawing?*

```math
\begin{aligned}
\frac{6}{4} &= \frac{9}{x} && \text{cross multiply} \\
6x &= 36 && \text{divide by 6} \\
x &= 6
\end{aligned}
```

> [!PITFALL]
> This works for the pieces **along the sides**. For the parallel segments themselves, you need the whole triangles: $`\frac{DE}{AB} = \frac{CD}{CA}`$, so here $`\frac{6}{10}`$, and not $`\frac{6}{4}`$.

The converse is true, too. If a line cuts two sides in the same ratio, it's parallel to the third one. That's what you proved in [GE29](/tracks/geometry/ge29-similar-by-their-sides).

## Three parallel lines

Cut two lines with three parallels. The pieces are in the same ratio again, even when the two lines never meet in the drawing. To see why, slide one of them sideways until both start at the same point. The pieces keep their lengths, and you have a triangle with a parallel in it.

```graph
alt: Three parallel level lines, cut by two slanted lines. The left one has the pieces 4 and 6, the right one has 5 and an unknown piece.
title: 4 to 6 on the left
grid: none
x: -1..9
y: -0.8..5.4
line (0, 0) (8, 0)
line (0, 2.7) (8, 2.7)
line (0, 4.5) (8, 4.5)
segment (1, 0) (3, 4.5)
segment (7, 0) (4.6, 4.5)
text (2.1, 3.7) "4"
text (1.1, 1.5) "6"
text (5.5, 3.7) "5"
text (6.8, 1.5) "?"
```

$`\frac{4}{6} = \frac{5}{x}`$ gives $`4x = 30`$, so the piece is 7.5 long.

## Five equal parts, without a ruler

*Cut the segment $`AB`$ into five equal parts.* You don't know its length, and you don't need to.

1. Draw a ray from $`A`$ in any other direction.
2. Mark five equal steps on it, of any length you like.
3. Join the last mark to $`B`$.
4. Draw parallels to that segment through the other marks.

```graph
alt: The segment A B lies level. A ray from A goes up to the right with five equal steps on it. The last mark is joined to B, and four parallel segments go from the other marks down to A B. They cut A B into five equal parts.
title: Equal steps above, equal parts below
grid: none
x: -0.8..8.4
y: -0.9..4.6
point A = (0, 0)
point B = (7.5, 0)
segment A B
ray A (6, 4)
segment (6, 4) B
segment (4.8, 3.2) (6, 0)
segment (3.6, 2.4) (4.5, 0)
segment (2.4, 1.6) (3, 0)
segment (1.2, 0.8) (1.5, 0)
```

The parallels cut both rays in the same ratio. The steps above are equal, so the parts below are equal as well.

## A bisector cuts in a ratio, too

Bisect the angle at $`C`$ in a triangle. The bisector meets $`AB`$ at $`D`$, but usually not in the middle:

```graph
alt: A triangle A B C. The bisector of the angle at C meets A B at D. A C = 6 and B C = 9. The parts A D and D B are in the same ratio.
grid: none
x: -1..11
y: -0.9..6.2
point A = (0, 0)
point B = (10, 0)
point C = (2.75, 5.33268)
point D = (4, 0)
polygon A B C
segment C D
angle A C D
angle D C B
text (0.8, 3) "6"
text (7, 3) "9"
```

> **The bisector cuts the opposite side in the ratio of the other two sides:** $`\frac{AD}{DB} = \frac{AC}{BC}`$.

*Why?* Draw the parallel to $`CD`$ through $`B`$, and make $`AC`$ longer until it meets that parallel at $`P`$. Because of the parallels, both angles of $`\triangle BPC`$ at $`B`$ and $`P`$ are as large as half of $`\angle C`$. So it's isosceles, and $`CP = BC`$. In $`\triangle ABP`$, the segment $`CD`$ is parallel to $`BP`$, so $`\frac{AD}{DB} = \frac{AC}{CP}`$. Now put in $`BC`$ for $`CP`$.

*$`AB`$ is 10 long in the drawing.* The parts are in the ratio 6 to 9, which is 2 to 3. That's 5 shares of 2, so $`AD`$ is 4 long, and $`DB`$ is 6.

> [!TIP]
> When both sides are equal, the ratio is 1, and the bisector goes to the middle. You know that from the isosceles triangle.

## Practice

In 1 to 4, $`DE`$ is parallel to $`AB`$, with $`D`$ on $`CA`$ and $`E`$ on $`CB`$.

1. $`CD`$ is 8, $`DA`$ is 4, and $`CE`$ is 10. How long is $`EB`$?
2. $`CD`$ is 5, $`DA`$ is 3, and $`EB`$ is 4.5. How long is $`CE`$?
3. $`CD`$ is 6, $`DA`$ is 3, and $`AB`$ is 15. How long is $`DE`$?
4. $`CD`$ is $`x`$, $`DA`$ is 6, $`CE`$ is $`x + 2`$, and $`EB`$ is 8. How long is $`CD`$?
5. Three parallels cut one line into 6 and 9, and another one into 8 and a second piece. How long is that piece?
6. In $`\triangle ABC`$, $`CA`$ is 8, $`CB`$ is 12, and $`AB`$ is 15. The bisector at $`C`$ meets $`AB`$ at $`D`$. How long is $`AD`$?
7. The bisector at $`C`$ cuts $`AB`$ into 5 and 7, and the longer of the other two sides is 21. How long is the shorter one?
8. How do you cut a segment in the ratio 2 to 3 without measuring it?

:::solution Answers
1. 5. From $`\frac{8}{4} = \frac{10}{x}`$ comes $`x = 5`$.
2. 7.5. From $`\frac{x}{4.5} = \frac{5}{3}`$ comes $`x = 7.5`$.
3. 10. The whole side is $`6 + 3 = 9`$, and from $`\frac{x}{15} = \frac{6}{9}`$ comes $`x = 10`$.
4. 6. From $`\frac{x}{6} = \frac{x + 2}{8}`$ comes $`x = 6`$.
5. 12. From $`\frac{x}{8} = \frac{9}{6}`$ comes $`x = 12`$.
6. 6. The ratio is 2 to 3, so $`15 \div 5 = 3`$ and $`2 \cdot 3 = 6`$.
7. 15. From $`\frac{x}{21} = \frac{5}{7}`$ comes $`x = 15`$.
8. Mark five equal steps on a ray from one end. Join the last mark to the other end, and draw the parallel through the second mark.
:::

## Self-check

> [!CHECK]
> - In which ratio does a parallel cut the two sides?
> - When do you need the whole side and not the pieces?
> - Where does the bisector of an angle meet the opposite side?

## Checkpoint

Now go outside and measure a tree: [GE31](/tracks/geometry/ge31-measure-from-far-away).
