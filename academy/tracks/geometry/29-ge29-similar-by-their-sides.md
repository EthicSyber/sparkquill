---
title: "GE29: Similar by their sides"
group: "Unit 4: Similar shapes"
summary: SAS and SSS come back, with ratios in place of equal lengths.
---
## What you'll learn

- the rules SAS and SSS for similar triangles
- how to check three ratios without mixing them up
- how the rules for congruent and similar triangles belong together

## Three ratios

> **SSS: if the sides of two triangles have the same ratio in all three pairs, the triangles are similar.**

*One triangle has the sides 6, 8 and 12, another one 9, 12 and 18.* Sort both lists, and divide the shortest by the shortest, and so on:

| | shortest | middle | longest |
|---|---|---|---|
| second | 9 | 12 | 18 |
| first | 6 | 8 | 12 |
| ratio | 1.5 | 1.5 | 1.5 |

All the same, so they're similar, and the scale factor is 1.5.

*And 4, 6, 9 with 6, 9, 13?* $`6 \div 4 = 1.5`$ and $`9 \div 6 = 1.5`$, but $`13 \div 9`$ is about 1.44. Not similar.

## Two ratios and the angle between

> **SAS: if two pairs of sides have the same ratio, and the angles between them are equal, the triangles are similar.**

```graph
alt: Two triangles with the same angle at A and at D. A B = 4 and A C = 3 in the first one, D E = 8 and D F = 6 in the second one.
title: Twice as long on both sides of the angle
grid: none
x: -0.6..14
y: -1..5.8
point A = (0, 0)
point B = (4, 0)
point C = (3*cos(50°), 3*sin(50°))
polygon A B C
point D = (5.4, 0)
point E = (13.4, 0)
point F = (5.4 + 6*cos(50°), 6*sin(50°))
polygon D E F
angle B A C "50°"
angle E D F "50°"
text (2, -0.5) "4"
text (0.5, 1.5) "3"
text (9.4, -0.5) "8"
text (6.8, 2.8) "6"
```

$`8 \div 4 = 2`$ and $`6 \div 3 = 2`$, and the angle between is 50° in both. So the third side is twice as long as well, and the other angles are equal.

> [!PITFALL]
> The angle has to be **between** the two sides, just as with congruent triangles. An equal angle somewhere else proves nothing.

## Why they're true

It's the same argument as for AA. Scale the first triangle by the common ratio. Now the copy has the **same** sides as the second triangle, or the same two sides and the angle between. By SSS or SAS for congruent triangles, copy and second triangle are congruent. So the second one is a scaled copy of the first.

Every rule for similar triangles is a rule for congruent ones plus "after scaling":

| Congruent | Similar |
|---|---|
| SSS: three equal sides | SSS: three equal ratios |
| SAS: two sides, angle between | SAS: two ratios, angle between |
| ASA, AAS: two angles and a side | AA: two angles, the side only sets the size |

## Three segments from one point

*In this drawing, $`CD`$ is 6, $`CA`$ is 9, $`CE`$ is 8 and $`CB`$ is 12 long. Show that $`DE`$ is parallel to $`AB`$.*

```graph
alt: A triangle A B C with D on the side A C and E on the side B C. The segment D E is drawn. C D = 6, C A = 9, C E = 8 and C B = 12.
grid: none
x: -1..9
y: -0.9..6
point A = (0, 0)
point B = (8, 0)
point C = (2.6, 5.4)
point D = (0.8667, 1.8)
point E = (6.2, 1.8)
polygon A B C
segment D E
angle A C B
```

| Step | Reason |
|---|---|
| 1. $`\frac{CD}{CA} = \frac{6}{9} = \frac{2}{3}`$ and $`\frac{CE}{CB} = \frac{8}{12} = \frac{2}{3}`$ | given lengths |
| 2. $`\angle DCE = \angle ACB`$ | it's the same angle |
| 3. $`\triangle DEC \sim \triangle ABC`$ | SAS |
| 4. $`\angle CDE = \angle CAB`$ | matching angles |
| 5. $`DE \parallel AB`$ | corresponding angles are equal |

With the ratio $`\frac{1}{2}`$, that's the midsegment again ([GE24](/tracks/geometry/ge24-the-midsegment)). It was one case of something larger.

> [!TIP]
> Which rule fits? Any angles you know, or parallel lines? Try AA first. Only lengths? SSS. Lengths around a shared angle? SAS.

## Practice

Are the triangles similar? If yes, by which rule?

1. Sides 5, 7, 10 and 10, 14, 20
2. Sides 4, 5, 6 and 6, 7, 8
3. Sides 12, 9, 6 and 4, 8, 6
4. Two sides of 10 and 15 with 40° between, and two sides of 6 and 9 with 40° between
5. Angles of 50° and 60°, and angles of 60° and 70°

Go on.

6. The sides of a triangle are 8, 10 and 14. The shortest side of a similar one is 12. How long is its longest side?
7. The sides of a triangle are 6, 9 and 12. The sides of a similar one are 45 long together. How long is its shortest side?
8. In the last drawing, $`AB`$ is 15. How long is $`DE`$?
9. In $`\triangle ABC`$, $`CD`$ is 4, $`CA`$ is 10, $`CE`$ is 6 and $`CB`$ is 14, with $`D`$ on $`CA`$ and $`E`$ on $`CB`$. Is $`DE`$ parallel to $`AB`$?

:::solution Answers
1. Yes, by SSS. All ratios are 2.
2. No. $`6 \div 4 = 1.5`$, but $`7 \div 5 = 1.4`$.
3. Yes, by SSS. Sorted, it's 6, 9, 12 and 4, 6, 8, and all ratios are $`\frac{2}{3}`$.
4. Yes, by SAS, because $`6 \div 10 = 0.6`$ and $`9 \div 15 = 0.6`$.
5. Yes, by AA. Both have 50°, 60° and 70°.
6. 21. From $`\frac{x}{14} = \frac{12}{8}`$ comes $`x = 21`$.
7. 10. The first one's sides are 27 long together, so the factor is $`45 \div 27`$, and $`6 \cdot 45 \div 27 = 10`$.
8. 10, because $`15 \cdot \frac{2}{3} = 10`$.
9. No. $`4 \div 10 = 0.4`$, but $`6 \div 14`$ is about 0.43. The ratios differ.
:::

## Self-check

> [!CHECK]
> - How do you know which sides to compare in SSS?
> - Where must the angle lie in SAS?
> - Why does every rule start with "scale it, then it's congruent"?

## Checkpoint

A parallel line cuts two sides of a triangle in the same ratio. That's useful enough for a lesson of its own: [GE30](/tracks/geometry/ge30-parallel-lines-cut-in-ratio).
