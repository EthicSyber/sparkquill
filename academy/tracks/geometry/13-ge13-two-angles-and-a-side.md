---
title: "GE13: Two angles and a side"
group: "Unit 2: Congruent triangles"
summary: Two directions from two known places meet in one point. That's how you find a ship at sea.
---
## What you'll learn

- why two angles and a side fix a triangle
- why it doesn't matter which side it is
- why three angles alone are not enough

## Find the ship

Two lighthouses stand 7 km apart. From each of them you measure the angle to a ship. Where is it? Draw the segment between the lighthouses, draw a ray at each end with the angle you measured, and the ship is where the rays cross. Two different lines cross at one point at most, so there's only one place.

```graph
alt: A segment A B, 7 long, with a ray at each end. Two sliders turn the rays. They cross at one point C.
grid: none
x: -1..8
y: -1..6
slider a = 50 (20..70 step 5)
slider b = 45 (20..70 step 5)
point A = (0, 0)
point B = (7, 0)
point C = (7*sin(b°)*cos(a°)/sin((a + b)°), 7*sin(b°)*sin(a°)/sin((a + b)°))
segment A B
ray A C
ray B C
angle B A C
angle 2 C B A
show "Angle A" = a
show "Angle B" = b
show "Angle C" = 180 - a - b
```

> **ASA: if two angles and the side between them are the same in two triangles, the triangles are congruent.**

The reason is the one from [GE12](/tracks/geometry/ge12-two-sides-and-the-angle-between): lay one on the other. The equal sides fit, so two corners fit. The equal angles make both rays run along each other. And where the rays cross, there's the third corner, for both of them.

## When the side is somewhere else

What if the side you know is **not** between the two angles? Then find the third angle. The angles add up to 180°, so if two pairs of angles are equal, the third pair is equal as well. And with all three angles known, your side **is** between two known angles.

> **AAS: two angles and any side are enough, as long as the side is in the matching place in both triangles.**

*In $`\triangle ABC`$, $`\angle A`$ is 50°, $`\angle B`$ is 60° and $`BC`$ is 9 long. In $`\triangle DEF`$, $`\angle D`$ is 50°, $`\angle F`$ is 70° and $`EF`$ is 9 long. Are they congruent?*

The third angles are

```math
\begin{aligned}
180 - 50 - 60 &= 70 \\
180 - 50 - 70 &= 60
\end{aligned}
```

so $`\angle C`$ is 70° and $`\angle E`$ is 60°. Now $`\angle B = \angle E`$, $`BC = EF`$ and $`\angle C = \angle F`$. Yes, they're congruent.

> [!PITFALL]
> "In the matching place" is important. A triangle with angles of 50°, 60° and 70° whose side **opposite 50°** is 9 long isn't congruent to one whose side **opposite 70°** is 9 long. Check which angle lies opposite the side.

## Three angles aren't enough

Two triangles can have the same three angles and still be different in size. Move the slider: the angles don't change at all.

```graph
alt: A triangle with angles of about 69, 49 and 62 degrees. A slider makes it larger and smaller, and the angles stay the same.
grid: none
x: -1..9
y: -1..7
slider k = 1 (0.5..1.5 step 0.1)
point A = (0, 0)
point B = (5*k, 0)
point C = (1.5*k, 4*k)
polygon A B C
show "Angle A" = angle(B, A, C)
show "Angle B" = angle(A, B, C)
show "Angle C" = angle(A, C, B)
show "AB" = dist(A, B)
```

Such triangles have the same **shape**, but not the same size. They're called similar, and they get a unit of their own later. To be congruent, a triangle needs at least one side.

## In a proof

*$`AB`$ and $`CD`$ are parallel and equally long. $`AD`$ and $`BC`$ cross at $`M`$. Prove that $`M`$ is the midpoint of $`AD`$.*

```graph
alt: Two parallel segments of the same length, A B at the top and C D at the bottom. A D and B C cross at M in the middle. The angles at A and D are marked with one arc, and those at B and C with two.
grid: none
x: -4..5
y: -0.9..4.9
point A = (-2, 4)
point B = (3, 4)
point C = (-3, 0)
point D = (2, 0)
point M = (0, 2)
segment A B
segment C D
segment A D
segment B C
parallel A B
parallel C D
angle B A M
angle C D M
angle 2 A B M
angle 2 D C M
```

| Step | Reason |
|---|---|
| 1. $`\angle A = \angle D`$ | alternate interior angles, with $`AD`$ as the transversal |
| 2. $`AB = DC`$ | given |
| 3. $`\angle B = \angle C`$ | alternate interior angles, with $`BC`$ as the transversal |
| 4. $`\triangle ABM \cong \triangle DCM`$ | ASA |
| 5. $`AM = DM`$ | matching sides |

So $`M`$ cuts $`AD`$ into two equal parts. In the same way $`BM = CM`$, so $`M`$ is the midpoint of $`BC`$, too.

## Practice

Which rule shows that $`\triangle ABC \cong \triangle DEF`$: SAS, ASA, AAS, or none?

1. $`\angle A = \angle D`$, $`AB = DE`$, $`\angle B = \angle E`$
2. $`\angle A = \angle D`$, $`\angle B = \angle E`$, $`\angle C = \angle F`$
3. $`\angle A = \angle D`$, $`\angle B = \angle E`$, $`BC = EF`$
4. $`BC = EF`$, $`\angle C = \angle F`$, $`AC = DF`$

Go on.

5. A triangle has angles of 64° and 57°. Another one has angles of 64° and 59°. Can the two have the same three angles?
6. Two triangles both have angles of 40° and 60° and a side of 10. Must they be congruent?
7. Two triangles are congruent by ASA. The matching sides opposite the 80° angles are $`7x - 4`$ and $`5x + 10`$ long. How long are they?
8. $`\angle ABD = \angle CBD`$ and $`\angle ADB = \angle CDB`$. The triangles $`ABD`$ and $`CBD`$ share the side $`BD`$. Prove that $`AB = CB`$.

:::solution Answers
1. ASA. The side lies between the two angles.
2. None. Three angles give the shape, but not the size.
3. AAS. The side lies opposite $`\angle A`$ in one and opposite $`\angle D`$ in the other.
4. SAS. $`\angle C`$ lies between $`BC`$ and $`AC`$.
5. Yes. The third angle of the first one is $`180 - 64 - 57 = 59`$ degrees, and of the second one $`180 - 64 - 59 = 57`$.
6. No. In one the side may lie opposite 40° and in the other opposite 60°.
7. 45. From $`7x - 4 = 5x + 10`$ comes $`x = 7`$, and $`7 \cdot 7 - 4 = 45`$.
8. Two pairs of angles are given, and $`BD`$, which lies between them, belongs to both triangles. By ASA, $`\triangle ABD \cong \triangle CBD`$, and $`AB`$ and $`CB`$ are matching sides.
:::

## Self-check

> [!CHECK]
> - What's the difference between ASA and AAS?
> - Why do two pairs of equal angles give you the third pair for free?
> - What do three equal angles tell you, and what don't they?

## Checkpoint

You have two tools now, and with SAS alone you can prove something about every triangle with two equal sides: [GE14](/tracks/geometry/ge14-isosceles-triangles).
