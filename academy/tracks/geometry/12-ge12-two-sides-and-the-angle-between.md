---
title: "GE12: Two sides and the angle between"
group: "Unit 2: Congruent triangles"
summary: Open a pair of scissors to a fixed angle, and the distance between the tips is fixed, too.
---
## What you'll learn

- why two sides and the angle between them fix a triangle
- how to use that in a proof
- why the angle has to be between the two sides

## Scissors

Hold a pair of scissors open. The two blades have fixed lengths, and the opening is an angle. How far apart are the tips? There's nothing left to choose. To change the distance, you'd have to change the opening.

```graph
alt: Two sides that start at A, one 6 long and one 4 long. A slider changes the angle between them. The distance between their ends B and C depends on that angle alone.
grid: none
x: -4.5..7
y: -1..4.6
slider a = 50 (10..170 step 5)
point A = (0, 0)
point B = (6, 0)
point C = (4*cos(a°), 4*sin(a°))
polygon A B C
angle B A C
show "AB" = 6
show "AC" = 4
show "Angle A" = a
show "BC" = dist(B, C)
```

> **SAS: if two sides and the angle between them are the same in two triangles, the triangles are congruent.**

SAS is short for **s**ide, **a**ngle, **s**ide, and the A stands in the middle because the angle does.

## Why that's enough

Say that $`AB = DE`$, $`AC = DF`$ and $`\angle A = \angle D`$. Lay the first triangle on the second one.

- Put $`A`$ on $`D`$ and turn it until $`AB`$ runs along $`DE`$. Both are equally long, so $`B`$ lands on $`E`$.
- If $`C`$ is on the wrong side now, flip the triangle over. The angles at $`A`$ and $`D`$ are equal, so $`AC`$ runs along $`DF`$. Both are equally long, so $`C`$ lands on $`F`$.
- All three corners lie on corners now. Between two points there's only one segment, so the sides lie on each other too.

The triangles fit, so they're congruent. You never looked at $`BC`$ or at the other two angles. They had no choice.

## Use it in a proof

*Two segments $`AB`$ and $`CD`$ cross at $`M`$, and $`M`$ is the midpoint of both. Prove that $`AC = BD`$.*

```graph
alt: Two segments A B and C D that cross at their midpoint M. The segments A C and B D make two triangles with M. The halves of A B have one stroke, the halves of C D have two, and the angles at M are marked.
grid: none
x: -5..5
y: -3..3
point A = (-4, -1)
point B = (4, 1)
point C = (-2, 2)
point D = (2, -2)
point M = (0, 0)
segment A B
segment C D
segment A C
segment B D
equal A M
equal M B
equal 2 C M
equal 2 M D
angle A M C
angle B M D
```

You want two sides to be equal. So look for two triangles that have them: $`\triangle AMC`$ and $`\triangle BMD`$.

| Step | Reason |
|---|---|
| 1. $`AM = BM`$ | $`M`$ is the midpoint of $`AB`$ |
| 2. $`\angle AMC = \angle BMD`$ | vertical angles |
| 3. $`CM = DM`$ | $`M`$ is the midpoint of $`CD`$ |
| 4. $`\triangle AMC \cong \triangle BMD`$ | SAS, steps 1 to 3 |
| 5. $`AC = BD`$ | matching sides of congruent triangles |

That's the pattern of nearly every proof in this unit: three parts, then congruent, then whatever else you like.

> [!TIP]
> This helps in real life. How wide is a pond? Pick a point $`M`$ from which you can walk to both ends, walk on just as far beyond $`M`$, and measure the distance there on dry land.

## The angle has to be between

What if you know two sides and an angle that is **not** between them? Look at this drawing. The angle at $`A`$ is 35°, $`AB`$ is 6 long, and the side from $`B`$ is 4 long. It can reach the level line in **two** places.

```graph
alt: An angle of 35 degrees at A. From B on one side of the angle, two segments of the same length, 4, reach the level line at two different points, C and D. So there are two different triangles.
title: Two triangles, the same three parts
grid: none
x: -1..8.5
y: -0.9..4.4
point A = (0, 0)
point B = (6*cos(35°), 6*sin(35°))
point C = (6*cos(35°) - sqrt(16 - 36*sin(35°)^2), 0)
point D = (6*cos(35°) + sqrt(16 - 36*sin(35°)^2), 0)
segment A D
segment A B "6"
segment B C "4"
segment B D "4"
equal B C
equal B D
angle D A B "35°"
```

$`\triangle ABC`$ and $`\triangle ABD`$ share the angle and two side lengths, and they're clearly not the same. So side, side, angle proves nothing.

> [!PITFALL]
> Before you write SAS, check that the angle is made by **exactly** those two sides. If one of the sides lies opposite the angle, it's not SAS.

## Practice

Is it enough to know that $`\triangle ABC \cong \triangle DEF`$?

1. $`AB = DE`$, $`\angle B = \angle E`$, $`BC = EF`$
2. $`AB = DE`$, $`\angle A = \angle D`$, $`BC = EF`$
3. $`AC = DF`$, $`\angle C = \angle F`$, $`BC = EF`$
4. $`AB = DE`$ and $`BC = EF`$

Go on.

5. You know that $`AB = DE`$ and $`AC = DF`$. Which angles must be equal for SAS?
6. You know that $`\angle B = \angle E`$. Which two pairs of sides must be equal for SAS?
7. Two triangles are congruent by SAS. The third sides are $`3x + 5`$ and $`4x - 6`$ long. How long are they?
8. In the triangle $`ABC`$, the bisector of $`\angle A`$ hits $`BC`$ at $`D`$, and $`AB = AC`$. Prove that $`\triangle ABD \cong \triangle ACD`$.

:::solution Answers
1. Yes, SAS. $`\angle B`$ lies between $`AB`$ and $`BC`$.
2. No. $`BC`$ lies opposite $`\angle A`$, so there may be two triangles.
3. Yes, SAS. $`\angle C`$ lies between $`AC`$ and $`BC`$.
4. No. The scissors can still open and close.
5. $`\angle A = \angle D`$, the angles between those sides.
6. $`AB = DE`$ and $`BC = EF`$, the sides that meet at $`B`$ and at $`E`$.
7. 38. From $`3x + 5 = 4x - 6`$ comes $`x = 11`$, and $`3 \cdot 11 + 5 = 38`$.
8. $`AB = AC`$ (given). $`\angle BAD = \angle CAD`$ (a bisector makes two equal angles). $`AD`$ belongs to both triangles, so it's equal to itself. By SAS, $`\triangle ABD \cong \triangle ACD`$.
:::

## Self-check

> [!CHECK]
> - What do the letters SAS stand for, and why is the A in the middle?
> - Why does it fail when the angle isn't between the sides?
> - What do you look for when a proof asks for two equal sides?

## Checkpoint

Two sides and one angle work. What about one side and two angles? See [GE13](/tracks/geometry/ge13-two-angles-and-a-side).
