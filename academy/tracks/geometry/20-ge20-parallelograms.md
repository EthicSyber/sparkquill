---
title: "GE20: Parallelograms"
group: "Unit 3: Four sides and more"
summary: Two pairs of parallel sides, that's all. Everything else follows, and you can prove it.
---
## What you'll learn

- what a parallelogram is
- what must be true for its sides, angles and diagonals
- how to use that to find lengths and angles

## Only one thing is given

A **parallelogram** is a quadrilateral in which both pairs of opposite sides are parallel. That's the whole definition.

```graph
alt: A parallelogram A B C D. The sides A B and D C have one arrow head, and the sides A D and B C have two.
title: Two pairs of parallel sides
grid: none
x: -1..9
y: -0.9..4.2
point A = (0, 0)
point B = (6, 0)
point C = (8, 3.2)
point D = (2, 3.2)
polygon A B C D
parallel A B
parallel D C
parallel 2 A D
parallel 2 B C
```

It looks as if opposite sides are equally long, and opposite angles equally large. But the definition says nothing about that. So let's prove it.

## The diagonal does it

Draw the diagonal $`AC`$. It's a transversal of both pairs of parallels at once.

```graph
alt: The parallelogram A B C D with the diagonal A C. The angles at A and C between the diagonal and the level sides are marked with one arc, and the other two with two arcs.
title: One diagonal, two triangles
grid: none
x: -1..9
y: -0.9..4.2
point A = (0, 0)
point B = (6, 0)
point C = (8, 3.2)
point D = (2, 3.2)
polygon A B C D
segment A C
angle B A C
angle D C A
angle 2 C A D
angle 2 A C B
```

| Step | Reason |
|---|---|
| 1. $`\angle BAC = \angle DCA`$ | alternate interior angles, $`AB \parallel DC`$ |
| 2. $`AC = CA`$ | it belongs to both triangles |
| 3. $`\angle ACB = \angle CAD`$ | alternate interior angles, $`BC \parallel AD`$ |
| 4. $`\triangle ABC \cong \triangle CDA`$ | ASA |

From matching parts you get two rules at once:

> **In a parallelogram, opposite sides are equal, and opposite angles are equal.**

Two angles **next** to each other are same-side interior angles between parallel lines. So they add up to 180°. One angle is enough to know all four.

## The diagonals

Draw both diagonals, and call the crossing $`M`$.

```graph
alt: The parallelogram A B C D with both diagonals, which cross at M. The halves of A C have one stroke, and the halves of B D have two.
title: The diagonals cut each other in half
grid: none
x: -1..9
y: -0.9..4.2
point A = (0, 0)
point B = (6, 0)
point C = (8, 3.2)
point D = (2, 3.2)
point M = (4, 1.6)
polygon A B C D
segment A C
segment B D
equal A M
equal M C
equal 2 B M
equal 2 M D
```

$`AB = CD`$, as you know now. $`\angle BAM = \angle DCM`$ and $`\angle ABM = \angle CDM`$, because they're alternate interior angles. By ASA, $`\triangle ABM \cong \triangle CDM`$, and so $`AM = CM`$ and $`BM = DM`$.

> **The diagonals of a parallelogram cut each other in half.**

> [!PITFALL]
> They cut **each other** in half. They aren't equally long, and they don't cut the angles in half, unless the parallelogram is a special one.

Here's one you can bend. The left corner stays, and all the rules hold, however you pull it:

```graph
alt: A parallelogram that you can change by dragging the corners B and D. Opposite sides always stay equal, and so do opposite angles.
grid: none
x: -3..9
y: -3..6
point A = (0, 0)
drag B = (5, 0) step 0.5
drag D = (1, 3) step 0.5
point C = (B_x + D_x, B_y + D_y)
polygon A B C D
show "AB" = dist(A, B)
show "DC" = dist(D, C)
show "Angle A" = angle(B, A, D)
show "Angle B" = angle(A, B, C)
show "Angle C" = angle(B, C, D)
```

## Find what's missing

*In the parallelogram $`ABCD`$, $`\angle A`$ is 68°. How large are the others?* $`\angle C`$ is 68° as well, and $`\angle B`$ and $`\angle D`$ are

```math
180 - 68 = 112
```

degrees each.

*$`\angle A`$ is $`3x + 10`$ and $`\angle B`$ is $`2x + 20`$.* These are next to each other, so they make 180° together:

```math
\begin{aligned}
3x + 10 + 2x + 20 &= 180 && \text{add like terms} \\
5x + 30 &= 180 && \text{subtract 30} \\
5x &= 150 && \text{divide by 5} \\
x &= 30
\end{aligned}
```

$`\angle A`$ is $`3 \cdot 30 + 10 = 100`$ degrees, and $`\angle B`$ is $`2 \cdot 30 + 20 = 80`$.

> [!TIP]
> Opposite: **equal**. Next to each other: **180 together**. It's the same as with two crossing lines, and for sides there's only "opposite: equal".

## Practice

$`ABCD`$ is a parallelogram, and its diagonals cross at $`M`$.

1. $`\angle B`$ is 117°. How large is $`\angle D`$?
2. $`\angle B`$ is 117°. How large is $`\angle C`$?
3. $`AB`$ is 9 long, and $`BC`$ is 5 long. How long are all four sides together?
4. $`AM`$ is 6.5 long. How long is $`AC`$?
5. $`AB`$ is $`4x - 3`$ long, and $`CD`$ is $`2x + 11`$. How long is $`AB`$?
6. $`\angle A`$ is $`5x`$, and $`\angle C`$ is $`3x + 40`$. How large is $`\angle A`$?
7. $`\angle A`$ is $`4x`$, and $`\angle D`$ is $`x + 30`$. How large is $`\angle A`$?
8. $`BM`$ is $`x + 7`$ long, and $`BD`$ is $`5x - 1`$. How long is $`BD`$?
9. One angle of a parallelogram is 90°. What about the others?

:::solution Answers
1. 117°, because opposite angles are equal.
2. 63°, because $`180 - 117 = 63`$.
3. 28, because $`2 \cdot 9 + 2 \cdot 5 = 28`$.
4. 13, because $`2 \cdot 6.5 = 13`$.
5. 25. From $`4x - 3 = 2x + 11`$ comes $`x = 7`$, and $`4 \cdot 7 - 3 = 25`$.
6. 100°. From $`5x = 3x + 40`$ comes $`x = 20`$, and $`5 \cdot 20 = 100`$.
7. 120°. From $`4x + x + 30 = 180`$ comes $`x = 30`$, and $`4 \cdot 30 = 120`$.
8. 24. $`BD`$ is twice as long as $`BM`$, so $`2(x + 7) = 5x - 1`$ and $`x = 5`$. Then $`5 \cdot 5 - 1 = 24`$.
9. They're 90°, too. The one opposite is equal, and the two next to it are $`180 - 90 = 90`$ degrees.
:::

## Self-check

> [!CHECK]
> - What does the definition of a parallelogram say, and what doesn't it say?
> - Which rule for congruent triangles does the proof use?
> - What do the diagonals do?

## Checkpoint

You know what follows from a parallelogram. But how can you tell that a shape **is** one? [GE21](/tracks/geometry/ge21-is-it-a-parallelogram).
