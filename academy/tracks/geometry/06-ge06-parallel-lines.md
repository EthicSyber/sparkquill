---
title: "GE6: Parallel lines and a line across"
group: "Unit 1: Points, lines and angles"
summary: Eight angles, and still only two sizes. Three names tell you which ones belong together.
---
## What you'll learn

- what parallel lines are
- the names for pairs of angles at two crossings
- how to find all eight angles from one

## Never meeting

Two lines on a flat surface are **parallel** when they never meet, however far you follow them. In signs, $`AB \parallel CD`$. In drawings, parallel lines get the same small arrow heads.

You can always draw one: through a point next to a line goes **exactly one** line that's parallel to it. That's a rule we start from, like the one about two points and a line.

## One line across

A line that crosses two others is a **transversal**. It makes four angles at each crossing, so eight altogether.

```graph
alt: Two parallel level lines and a third line that crosses both. At the upper crossing the angles are 1 at the top left, 2 at the top right, 3 at the bottom left and 4 at the bottom right. At the lower crossing they are 5, 6, 7 and 8 in the same order.
title: Two parallel lines and a transversal
grid: none
x: -4..7
y: -1.8..4.8
line (-3, 3) (6, 3)
line (-3, 0) (6, 0)
parallel (4, 3) (6, 3)
parallel (4, 0) (6, 0)
line (0, 0) (tan(30°)*3, 3)
text (1.1, 3.5) "1"
text (2.8, 3.5) "2"
text (0.7, 2.5) "3"
text (2.4, 2.5) "4"
text (-0.6, 0.5) "5"
text (1.1, 0.5) "6"
text (-1.1, -0.5) "7"
text (0.6, -0.5) "8"
```

At each crossing you already know everything: opposite angles are equal, and neighbors add up to 180°. What's new is how the two crossings are connected.

## The same place at both crossings

Look at angle 2 and angle 6. Both are at the **top right** of their crossing. Such angles are called **corresponding angles**.

Now slide the lower crossing up along the transversal until it lies on the upper one. The transversal slides along itself. The lower line keeps its direction, and since that's the direction of the upper line, it lands exactly on it. So angle 6 lands exactly on angle 2.

> **If the lines are parallel, corresponding angles are equal.**

This is the rule for everything else in this lesson. In the drawing, the pairs are 1 and 5, 2 and 6, 3 and 7, 4 and 8.

## Two more pairs

Angles 3, 4, 5 and 6 lie **between** the parallel lines, so they're called **interior** angles.

**Alternate interior angles** lie between the lines on **different** sides of the transversal: 3 and 6, or 4 and 5. They're equal. Why? $`\angle 3 = \angle 2`$, because they're vertical angles. And $`\angle 2 = \angle 6`$, because they're corresponding. So $`\angle 3 = \angle 6`$.

**Same-side interior angles** lie between the lines on the **same** side: 4 and 6, or 3 and 5. They add up to 180°. Why? Angles 4 and 2 make a straight line, so they add up to 180°, and angle 6 is as large as angle 2.

| Name | In the drawing | If the lines are parallel |
|---|---|---|
| corresponding | 2 and 6 | equal |
| alternate interior | 3 and 6 | equal |
| same-side interior | 4 and 6 | add up to 180° |

> [!TIP]
> With parallel lines there are only two sizes among all eight angles, one acute and one obtuse (unless they're all 90°). Two angles that **look** the same are the same, and two that look different add up to 180°. The names give you the reason.

## Find them all

*In the drawing, angle 2 is 60°. How large are the others?*

- Angle 3 is 60° (vertical to 2), angle 6 is 60° (corresponding to 2), and angle 7 is 60° (vertical to 6).
- The other four are $`180 - 60 = 120`$ degrees.

*Now the lines are parallel, angle 3 is $`4x + 5`$, and angle 6 is $`6x - 25`$.* These are alternate interior angles, so they're equal:

```math
\begin{aligned}
4x + 5 &= 6x - 25 && \text{subtract } 4x \\
5 &= 2x - 25 && \text{add 25} \\
30 &= 2x && \text{divide by 2} \\
15 &= x
\end{aligned}
```

Each of them is $`4 \cdot 15 + 5 = 65`$ degrees.

> [!PITFALL]
> The names work for any two lines, but **equal** and **180** are only true for parallel ones. If nobody says that the lines are parallel, and there are no arrow heads, you know nothing about the other crossing.

## Practice

The lines in the drawing above are parallel. The sizes are different in each question.

1. What are angles 4 and 8 called, and what do you know about them?
2. What are angles 4 and 5 called, and what do you know about them?
3. What are angles 3 and 5 called, and what do you know about them?
4. Angle 1 is 115°. How large is angle 5?
5. Angle 4 is 128°. How large is angle 6?
6. Angle 3 is 71°. How large is angle 8?
7. Angle 2 is $`5x`$, and angle 6 is $`3x + 28`$. How large is angle 2?
8. Angle 3 is $`2x + 10`$, and angle 5 is $`3x + 20`$. How large is angle 3?
9. Angle 1 is 90°. What do you know about the other seven?

:::solution Answers
1. Corresponding angles. They're equal.
2. Alternate interior angles. They're equal.
3. Same-side interior angles. They add up to 180°.
4. 115°, because the two are corresponding angles.
5. 52°, because $`180 - 128 = 52`$. They're same-side interior angles.
6. 109°. Angle 7 corresponds to angle 3, so it's 71° too, and angle 8 makes a line with it: $`180 - 71 = 109`$.
7. 70°. From $`5x = 3x + 28`$ comes $`x = 14`$, and $`5 \cdot 14 = 70`$.
8. 70°. From $`2x + 10 + 3x + 20 = 180`$ comes $`x = 30`$, and $`2 \cdot 30 + 10 = 70`$.
9. They're all 90°. The transversal is perpendicular to one line, so it's perpendicular to the other one, too.
:::

## Self-check

> [!CHECK]
> - Where do you find corresponding angles?
> - Which pairs are equal, and which pair adds up to 180°?
> - What must be true before you can use any of this?

## Checkpoint

From parallel lines you get equal angles. Does it work backwards? Can angles tell you that lines are parallel? That's [GE7](/tracks/geometry/ge07-are-they-parallel).
