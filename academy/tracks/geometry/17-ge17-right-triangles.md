---
title: "GE17: Right triangles"
group: "Unit 2: Congruent triangles"
summary: In a right triangle, two sides are always enough.
---
## What you'll learn

- why the hypotenuse and one leg fix a right triangle
- which parts of a right triangle are enough
- why a point on an angle bisector is equally far from both sides

## A ladder against a wall

A 5 m ladder leans against a wall, and it touches the wall 4 m above the ground. How far is its foot from the wall? You can't choose. If you pulled the foot out, the top would slide down.

The wall and the ground make a right angle. The ladder is the hypotenuse, and the 4 m are a leg. So here you know two sides and an angle that is **not** between them. In [GE12](/tracks/geometry/ge12-two-sides-and-the-angle-between) that wasn't enough. With a right angle, it is:

> **HL: if the hypotenuse and one leg are the same in two right triangles, the triangles are congruent.**

HL stands for **h**ypotenuse and **l**eg.

## Why

Take two such triangles and put them back to back along the equal leg.

```graph
alt: Two right triangles A D C and B D C, back to back along the shared leg C D. Both have a right angle at D. The hypotenuses A C and B C have the same stroke.
title: Back to back again
grid: none
x: -5..5
y: -0.9..5
point A = (-3, 0)
point B = (3, 0)
point C = (0, 4)
point D = (0, 0)
segment A D
segment D B
segment C D
segment A C
segment B C
equal A C
equal B C
angle A D C
angle B D C
```

| Step | Reason |
|---|---|
| 1. $`A`$, $`D`$ and $`B`$ lie on a line | the two right angles make 180° |
| 2. $`AC = BC`$ | the hypotenuses are equal |
| 3. $`\angle A = \angle B`$ | $`\triangle ABC`$ is isosceles |
| 4. $`\triangle ADC \cong \triangle BDC`$ | AAS: step 3, the right angles, and $`CD`$ |

Step 1 is where the right angle does its work. With any other angle, there would be a bend at $`D`$, and no large triangle.

## What's enough in a right triangle?

You already know one angle, the right one. So two more parts are enough, as long as one of them is a side:

| You know | Rule |
|---|---|
| both legs | SAS, because the right angle lies between them |
| the hypotenuse and a leg | HL |
| one side and one acute angle | ASA or AAS |

> [!PITFALL]
> HL needs a right angle in **both** triangles, and the hypotenuses have to match. A leg of 5 in one and a hypotenuse of 5 in the other is no match.

## Equally far from both sides

Remember that the distance from a point to a line is measured along the perpendicular segment. *$`P`$ lies on the bisector of $`\angle O`$. Prove that it's equally far from both sides.*

```graph
alt: An angle at O with its bisector. From the point P on the bisector, perpendicular segments go to both sides and meet them at A and B at right angles. They are equally long.
grid: none
x: -0.8..8
y: -0.8..5.6
point O = (0, 0)
point A = (6*cos(30°)^2, 0)
point P = (6*cos(30°)^2, 6*cos(30°)*sin(30°))
point B = (6*cos(30°)^2*cos(60°), 6*cos(30°)^2*sin(60°))
ray O A
ray O B
ray O P
segment P A
segment P B
equal P A
equal P B
angle O A P
angle O B P
```

$`\angle AOP = \angle BOP`$, because $`OP`$ is the bisector. The angles at $`A`$ and $`B`$ are both 90°. And $`OP`$ belongs to both triangles. By AAS, $`\triangle OAP \cong \triangle OBP`$, and so $`PA = PB`$.

The converse is true as well, and it's a job for HL: if $`PA = PB`$ and both stand at a right angle on the sides, then $`OP`$ is the shared hypotenuse. The triangles are congruent, and $`OP`$ bisects the angle.

| Line | Its points are equally far from |
|---|---|
| perpendicular bisector of a segment | the two **ends** |
| bisector of an angle | the two **sides** |

## The triangle with 30° and 60°

Cut an equilateral triangle in half with a bisector. Each half has angles of 30°, 60° and 90°, and the short leg is half of the base:

> **In a triangle with angles of 30°, 60° and 90°, the hypotenuse is twice as long as the short leg.**

*A ramp rises at 30° and is 12 m long. How high does it go?* The height is the leg opposite 30°, so it's half of the hypotenuse:

```math
12 \div 2 = 6
```

## Practice

Two right triangles. Are they congruent, and by which rule?

1. Both have legs of 3 and 7.
2. Both have a hypotenuse of 10 and a leg of 6.
3. Both have a hypotenuse of 10.
4. Both have a hypotenuse of 10 and an angle of 25°.
5. Both have angles of 25° and 65°.

Go on.

6. Two right triangles are congruent by HL. Their other legs are $`6x - 5`$ and $`4x + 7`$ long. How long are they?
7. $`P`$ lies on the bisector of an angle. Its distances from the sides are $`2x + 1`$ and $`x + 6`$. How far is $`P`$ from each side?
8. A triangle has angles of 30°, 60° and 90°, and its short leg is 4.5 long. How long is the hypotenuse?
9. A 6 m ladder makes an angle of 60° with the ground. How far is its foot from the wall?

:::solution Answers
1. Yes, SAS. The right angle lies between the legs.
2. Yes, HL.
3. No. One more part is missing.
4. Yes, AAS: the angle of 25°, the right angle, and the hypotenuse.
5. No. Without a side, only the shape is fixed.
6. 31. From $`6x - 5 = 4x + 7`$ comes $`x = 6`$, and $`6 \cdot 6 - 5 = 31`$.
7. 11. From $`2x + 1 = x + 6`$ comes $`x = 5`$, and $`2 \cdot 5 + 1 = 11`$.
8. 9, because $`2 \cdot 4.5 = 9`$.
9. 3 m. The angle at the top is 30°, and the ground is the leg opposite it: $`6 \div 2 = 3`$.
:::

## Self-check

> [!CHECK]
> - What do the letters HL stand for?
> - Where does the proof of HL use the right angle?
> - What's special about the points on an angle bisector?

## Checkpoint

So far everything was about **equal** sides and angles. The last lesson of the unit asks which is **larger**, and shows at last why the perpendicular way is the shortest: [GE18](/tracks/geometry/ge18-the-longest-side).
