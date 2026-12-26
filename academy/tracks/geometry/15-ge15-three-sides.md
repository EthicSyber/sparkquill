---
title: "GE15: Three sides"
group: "Unit 2: Congruent triangles"
summary: Three sticks make only one triangle. That's why roofs, cranes and bridges are full of them.
---
## What you'll learn

- how to draw a triangle from three sides
- why three sides fix a triangle
- how to choose between SSS, SAS, ASA and AAS

## Draw it with a compass

*Draw a triangle with sides of 7, 5 and 4.*

Draw the side of 7 first, from $`A`$ to $`B`$. The third corner has to be 5 away from $`A`$ and 4 away from $`B`$. All points that are 5 away from $`A`$ make a **circle** around $`A`$. So draw both circles, and take the point where they cross.

```graph
alt: A segment A B, 7 long. A circle around A with the radius 5 and a circle around B with the radius 4 cross at two points, one above and one below the segment. The upper one is C.
title: Two circles find the third corner
grid: none
x: -5.5..11.5
y: -5.3..5.3
point A = (0, 0)
point B = (7, 0)
point C = (29/7, sqrt(25 - (29/7)^2))
circle A 5
circle B 4
segment A B "7"
segment A C "5"
segment B C "4"
```

The circles cross twice, above and below. But the two triangles are mirror images. Flip one over, and it lies on the other. So up to flipping there's only **one** triangle with these sides.

> **SSS: if all three sides are the same in two triangles, the triangles are congruent.**

## Why a triangle can't wobble

Nail four sticks together at their ends, and you can push the square over into a slanted shape. The corners move, although every side keeps its length. Try the same with three sticks. Nothing moves, because the three lengths leave no choice for the angles.

That's why you find triangles in roofs, cranes and bridges. And if a shelf wobbles, one slanted strip across the back turns it into two triangles, and it stands still.

## The proof

*Given: $`AC = DC`$ and $`AB = DB`$. The two triangles share the side $`BC`$. Prove: $`\triangle ABC \cong \triangle DBC`$.* You can always put two triangles with three equal sides together like this: lay them along the longest side, one on each side of it. (Flip one over if you have to.)

```graph
alt: Two triangles A B C and D B C on both sides of the segment B C. A C and D C have one stroke, and A B and D B have two. The segment A D joins the two outer corners.
title: Back to back
grid: none
x: -1..8
y: -4..4
point B = (0, 0)
point C = (7, 0)
point A = (2.5, 3)
point D = (2.5, -3)
segment B C
segment A B
segment A C
segment D B
segment D C
segment A D
equal A C
equal D C
equal 2 A B
equal 2 D B
angle D A B
angle A D B
angle 2 C A D
angle 2 C D A
```

Now draw the segment $`AD`$. It makes two isosceles triangles.

| Step | Reason |
|---|---|
| 1. $`\angle BAD = \angle BDA`$ | $`AB = DB`$, so $`\triangle ABD`$ is isosceles |
| 2. $`\angle CAD = \angle CDA`$ | $`AC = DC`$, so $`\triangle ACD`$ is isosceles |
| 3. $`\angle BAC = \angle BDC`$ | add steps 1 and 2 |
| 4. $`\triangle ABC \cong \triangle DBC`$ | SAS: $`AB = DB`$, step 3, and $`AC = DC`$ |

So SSS isn't a new rule that you have to believe. It rests on the base angles, and those rest on SAS.

## Which rule do you take?

| You know | Rule | Enough? |
|---|---|---|
| three sides | SSS | yes |
| two sides and the angle between | SAS | yes |
| two angles and the side between | ASA | yes |
| two angles and another side | AAS | yes |
| two sides and an angle that's not between | | no, there can be two triangles |
| three angles | | no, only the shape is fixed |

> [!TIP]
> Mark what you know in the drawing with strokes and arcs, and then count. If only one angle is involved, it must lie between the sides. If two are involved, any side in the matching place will do.

## In a proof

*In the four-sided figure $`ABCD`$, $`AB = CD`$ and $`BC = DA`$. Prove that $`\angle B = \angle D`$.*

There are no triangles yet, so make some: draw the segment $`AC`$. In $`\triangle ABC`$ and $`\triangle CDA`$, $`AB = CD`$ and $`BC = DA`$ are given, and $`AC`$ belongs to both. By SSS they're congruent, and $`\angle B`$ and $`\angle D`$ are matching angles.

> [!PITFALL]
> Watch the order. $`A`$ of the first triangle matches $`C`$ of the second one, because $`AB`$ matches $`CD`$. So it's $`\triangle ABC \cong \triangle CDA`$, and not $`\triangle ABC \cong \triangle ACD`$.

## Practice

Which rule shows that the two triangles are congruent, if any?

1. Both have sides of 6, 8 and 11.
2. Both have sides of 6 and 8 with an angle of 50° between them.
3. Both have angles of 50°, 60° and 70°.
4. Both have angles of 50° and 60° with a side of 7 between them.
5. Both have sides of 6 and 8, and an angle of 40° opposite the side of 6.

Go on.

6. Two triangles have sides of 5, 7, 9 and of 9, 5, $`x`$, and they're congruent. How large is $`x`$?
7. A triangle has sides of $`x`$, $`x + 2`$ and $`x + 4`$, 36 altogether. Another one has sides of 10, 12 and 14. Are they congruent?
8. $`M`$ is the midpoint of $`BC`$, and $`AB = AC`$. Prove with SSS that $`\triangle ABM \cong \triangle ACM`$.

:::solution Answers
1. SSS.
2. SAS.
3. None. They have the same shape, but the size can be different.
4. ASA.
5. None. The angle isn't between the two sides, so there can be two triangles.
6. $`x = 7`$. It's the length that's left.
7. Yes, SSS. From $`x + x + 2 + x + 4 = 36`$ comes $`x = 10`$, so the sides are 10, 12 and 14.
8. $`AB = AC`$ (given), $`BM = CM`$ (midpoint), and $`AM`$ belongs to both triangles. By SSS, $`\triangle ABM \cong \triangle ACM`$.
:::

## Self-check

> [!CHECK]
> - How do two circles help you to draw a triangle?
> - Why can a frame of three sticks not be pushed over?
> - Which two sets of three parts are not enough?

## Checkpoint

That's the whole set of rules. In [GE16](/tracks/geometry/ge16-put-it-to-use) you use them to prove things that you've only seen in drawings so far, and to cut angles in half without a protractor.
