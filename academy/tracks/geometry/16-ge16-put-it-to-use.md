---
title: "GE16: Put congruence to use"
group: "Unit 2: Congruent triangles"
summary: Three equal parts give you three more for free, and a compass can find exact halves.
---
## What you'll learn

- how to get equal sides and angles from congruent triangles
- why the perpendicular bisector does what it does
- how to bisect an angle with a compass and prove that it works

## Three in, three out

To show that two triangles are congruent, you need three parts. Then all **six** match, so you get three more for free. Those three are often what you wanted from the start.

> **Matching parts of congruent triangles are equal.**

So when a proof asks for two equal sides or angles, go like this:

1. Find two triangles, one with each of the parts.
2. Collect three pairs that make SSS, SAS, ASA or AAS.
3. Write that the triangles are congruent, with matching letters in order.
4. Read off the part you want.

> [!PITFALL]
> You can only use matching parts **after** step 3. If you use the equal angles you're after as one of the three parts, the proof goes in a circle.

## The perpendicular bisector

In [GE5](/tracks/geometry/ge05-halves-and-right-angles) you folded a drawing and saw that every point on the perpendicular bisector is equally far from both ends. Here's the proof.

*Given: $`PM`$ is perpendicular to $`AB`$, and $`M`$ is the midpoint of $`AB`$. Prove: $`PA = PB`$.*

```graph
alt: A segment A B with its midpoint M. The segment P M stands on it at a right angle. P A and P B make two triangles.
grid: none
x: -4.5..4.5
y: -0.9..4
point A = (-3.5, 0)
point B = (3.5, 0)
point M = (0, 0)
point P = (0, 3)
segment A B
segment P M
segment P A
segment P B
equal A M
equal M B
angle P M B
```

| Step | Reason |
|---|---|
| 1. $`AM = BM`$ | $`M`$ is the midpoint |
| 2. $`\angle AMP = \angle BMP`$ | both are 90° |
| 3. $`PM = PM`$ | it belongs to both triangles |
| 4. $`\triangle AMP \cong \triangle BMP`$ | SAS |
| 5. $`PA = PB`$ | matching sides |

Now backwards: *if $`PA = PB`$, does $`P`$ lie on the perpendicular bisector?* Let $`M`$ be the midpoint of $`AB`$. Then $`PA = PB`$, $`AM = BM`$, and $`PM`$ belongs to both, so the triangles are congruent by SSS. The two angles at $`M`$ match and make a straight line, so each is 90°. Yes: $`PM`$ is the perpendicular bisector.

## Half an angle with a compass

You have a compass and a ruler without marks. How do you cut an angle exactly in half?

1. Draw an arc around the vertex $`O`$. It crosses the sides at $`A`$ and $`B`$.
2. Draw two circles of the same size, one around $`A`$ and one around $`B`$. Take a point $`P`$ where they cross.
3. The ray $`OP`$ is the bisector.

```graph
alt: An angle at O with the points A and B on its sides, equally far from O. The point P is equally far from A and from B. The ray O P cuts the angle in half.
title: The ray OP cuts the angle in half
grid: none
x: -0.8..8
y: -0.8..5
point O = (0, 0)
point A = (4, 0)
point B = (4*cos(60°), 4*sin(60°))
point P = (6*cos(30°), 6*sin(30°))
ray O A
ray O B
ray O P
segment A P
segment B P
equal O A
equal O B
equal 2 A P
equal 2 B P
angle A O P "30°"
angle P O B "30°"
```

Why does it work? $`OA = OB`$, because both are on the same arc. $`AP = BP`$, because the circles have the same size. And $`OP`$ belongs to both. So $`\triangle OAP \cong \triangle OBP`$ by SSS, and the two angles at $`O`$ match.

You didn't measure anything, and yet the halves are exact. That's what makes these drawings, called **constructions**, so useful.

The perpendicular bisector of $`AB`$ goes the same way. Draw two circles of the same size around $`A`$ and $`B`$, large enough to cross. Both crossing points are equally far from $`A`$ and $`B`$, so both lie on the perpendicular bisector, and two points are enough for a line. It also hits $`AB`$ at its midpoint.

> [!TIP]
> And if you have no compass? A loop of string and two pencils draw a circle as well. Gardeners lay out flower beds that way.

## A number at the end

*$`\triangle OAP \cong \triangle OBP`$ as above. $`\angle AOP`$ is $`2x + 11`$ and $`\angle BOP`$ is $`5x - 25`$, in degrees. How large is $`\angle AOB`$?*

```math
\begin{aligned}
2x + 11 &= 5x - 25 && \text{subtract } 2x \\
11 &= 3x - 25 && \text{add 25} \\
36 &= 3x && \text{divide by 3} \\
12 &= x
\end{aligned}
```

Each half is $`2 \cdot 12 + 11 = 35`$ degrees, so the whole angle is 70°.

## Practice

1. How many pairs of matching parts do you get when two triangles are congruent, and how many of them did you need?
2. $`P`$ is 8 away from $`A`$ and 8 away from $`B`$. On which line does it lie?
3. $`\triangle ABC \cong \triangle ADC`$. Which side is as long as $`BC`$?
4. $`P`$ lies on the perpendicular bisector of $`AB`$. $`PA`$ is $`3x - 4`$ long, and $`PB`$ is $`x + 12`$. How long is $`PA`$?
5. The bisector of $`\angle O`$ makes two angles of $`4x`$ and $`x + 27`$ degrees. How large is $`\angle O`$?
6. $`AB = AD`$ and $`CB = CD`$. Prove that $`AC`$ bisects $`\angle A`$.
7. $`AB`$ and $`CD`$ are parallel and equally long. $`A`$ and $`D`$ lie on different sides of $`BC`$. Prove that $`AC`$ and $`BD`$ are equally long.
8. What's wrong? "$`\angle A = \angle D`$, because the triangles are congruent. And they're congruent by SAS, because $`AB = DE`$, $`\angle A = \angle D`$ and $`AC = DF`$."

:::solution Answers
1. 6 pairs, and you needed 3 of them.
2. On the perpendicular bisector of $`AB`$.
3. $`DC`$, the second and the third letter.
4. 20. From $`3x - 4 = x + 12`$ comes $`x = 8`$, and $`3 \cdot 8 - 4 = 20`$.
5. 72°. From $`4x = x + 27`$ comes $`x = 9`$. Each half is $`4 \cdot 9 = 36`$ degrees, and $`2 \cdot 36 = 72`$.
6. $`AB = AD`$ and $`CB = CD`$ are given, and $`AC`$ belongs to both $`\triangle ABC`$ and $`\triangle ADC`$. By SSS they're congruent. $`\angle BAC`$ and $`\angle DAC`$ match, so $`AC`$ bisects $`\angle A`$.
7. $`AB = DC`$ (given), $`\angle ABC = \angle DCB`$ (alternate interior angles at the transversal $`BC`$), and $`BC`$ belongs to both $`\triangle ABC`$ and $`\triangle DCB`$. By SAS they're congruent, and $`AC`$ and $`DB`$ are matching sides.
8. It's circular. The equal angles are used to prove that the angles are equal. They need a reason of their own.
:::

## Self-check

> [!CHECK]
> - What do you get for free from congruent triangles?
> - Why does the compass find the exact half of an angle?
> - How do you know that a point lies on a perpendicular bisector?

## Checkpoint

One case is still open. Two sides and an angle that isn't between them prove nothing, unless that angle is 90°: [GE17](/tracks/geometry/ge17-right-triangles).
