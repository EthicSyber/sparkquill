---
title: "GE23: Trapezoids and kites"
group: "Unit 3: Four sides and more"
summary: One has only one pair of parallel sides, the other has equal sides next to each other.
---
## What you'll learn

- what a trapezoid is, and what its angles do
- what's special when its legs are equal
- why the diagonals of a kite are perpendicular

## Trapezoids

A **trapezoid** is a quadrilateral with exactly one pair of parallel sides. Those are its **bases**, and the other two sides are its **legs**.

```graph
alt: A trapezoid A B C D. The bases A B and D C are parallel, and the legs A D and B C aren't.
title: One pair of parallel sides
grid: none
x: -1..9
y: -0.9..4
point A = (0, 0)
point B = (8, 0)
point C = (6.5, 3)
point D = (1.2, 3)
polygon A B C D
parallel A B
parallel D C
angle B A D
angle 2 A D C
```

Each leg is a transversal between parallel lines. So the two angles **along a leg** are same-side interior angles, and add up to 180°:

> $`\angle A`$ and $`\angle D`$ are 180° together, and so are $`\angle B`$ and $`\angle C`$.

*$`\angle A`$ is 68°. How large is $`\angle D`$?* It's $`180 - 68 = 112`$ degrees. About $`\angle B`$ you know nothing, because the other leg can lean any way it likes.

> [!NOTE]
> Some books call a parallelogram a trapezoid too, because they ask for *at least* one pair of parallel sides. This track says *exactly* one. Look it up when you use another book.

## Isosceles trapezoids

When both legs are equally long, the trapezoid is **isosceles**. Then you can fold it in the middle, and

- the two angles at each base are equal,
- the diagonals are equally long.

*Why are the base angles equal?* Drop a perpendicular from $`C`$ and one from $`D`$ to $`AB`$. Both are as long as the distance between the parallels.

```graph
alt: An isosceles trapezoid A B C D with perpendicular segments from C and D to the base A B. They cut off two right triangles, one on each side, that are congruent.
title: Two congruent right triangles
grid: none
x: -1..9
y: -0.9..4
point A = (0, 0)
point B = (8, 0)
point C = (6.4, 3)
point D = (1.6, 3)
point E = (1.6, 0)
point F = (6.4, 0)
polygon A B C D
segment D E
segment C F
equal A D
equal B C
equal 2 D E
equal 2 C F
angle D E A
angle C F B
```

The two triangles at the sides are right triangles with equal hypotenuses (the legs of the trapezoid) and one equal leg. By HL they're congruent, so $`\angle A = \angle B`$. And if the lower two are equal, so are the upper two, because each is what's missing from 180°.

## Kites

A **kite** has two pairs of equal sides, and the equal ones lie **next to** each other.

```graph
alt: A kite A B C D. A B and A D have one stroke, C B and C D have two. The diagonals A C and B D cross at M at a right angle, and A C cuts B D in half.
grid: none
x: -1..7
y: -2.9..2.9
point A = (0, 0)
point B = (2, -2.1)
point C = (6, 0)
point D = (2, 2.1)
point M = (2, 0)
polygon A B C D
segment A C
segment B D
equal A B
equal D A
equal 2 B C
equal 2 C D
angle C M D
```

$`A`$ is equally far from $`B`$ and $`D`$, and so is $`C`$. So $`AC`$ is the perpendicular bisector of $`BD`$. That's the argument from the rhombus again, and it gives you:

- The diagonals are perpendicular.
- $`AC`$ cuts $`BD`$ in half. (But $`BD`$ usually doesn't cut $`AC`$ in half.)
- $`\triangle ABC \cong \triangle ADC`$ by SSS, so $`\angle B = \angle D`$, and $`AC`$ bisects $`\angle A`$ and $`\angle C`$.

*In a kite, $`\angle A`$ is 100° and $`\angle C`$ is 50°. How large is $`\angle B`$?* The four angles make 360°, and $`\angle B`$ and $`\angle D`$ are equal:

```math
(360 - 100 - 50) \div 2 = 105
```

> [!PITFALL]
> A kite promises only **one** pair of equal angles, the one between the sides of different length. The angles at the two tips are usually different.

## Sort them all

| Shape | What it takes |
|---|---|
| trapezoid | exactly one pair of parallel sides |
| kite | two pairs of equal sides next to each other |
| parallelogram | two pairs of parallel sides |
| rectangle | four right angles |
| rhombus | four equal sides |
| square | four right angles and four equal sides |

> [!TIP]
> Not sure what a shape is? Ask in this order: how many pairs of sides are parallel? Are there right angles? Which sides are equal?

## Practice

1. The trapezoid $`ABCD`$ has the bases $`AB`$ and $`CD`$. $`\angle B`$ is 57°. How large is $`\angle C`$?
2. In an isosceles trapezoid, one base angle is 74°. How large are the other three angles?
3. In an isosceles trapezoid, one angle is $`3x`$, and the angle at the other end of the same leg is $`2x + 40`$. How large is the first one?
4. The diagonals of an isosceles trapezoid are $`4x - 1`$ and $`3x + 6`$ long. How long are they?
5. In a kite, the angles at the tips are 90° and 40°. How large are the other two?
6. In a kite $`ABCD`$ with $`AB = AD`$, the diagonals cross at $`M`$. $`BD`$ is 12 long. How long is $`BM`$?
7. In a kite $`ABCD`$ with $`AB = AD`$, $`\angle A`$ is 80°. How large is $`\angle ABD`$?
8. Can a trapezoid have exactly two right angles? Exactly three?

:::solution Answers
1. 123°, because $`180 - 57 = 123`$.
2. One is 74° too, and the other two are $`180 - 74 = 106`$ degrees each.
3. 84°. From $`3x + 2x + 40 = 180`$ comes $`x = 28`$, and $`3 \cdot 28 = 84`$.
4. 27. From $`4x - 1 = 3x + 6`$ comes $`x = 7`$, and $`4 \cdot 7 - 1 = 27`$.
5. 115° each, because $`360 - 90 - 40 = 230`$ and $`230 \div 2 = 115`$.
6. 6, because $`12 \div 2 = 6`$. $`AC`$ is the perpendicular bisector of $`BD`$.
7. 50°. $`\triangle ABD`$ is isosceles, so $`180 - 80 = 100`$ and $`100 \div 2 = 50`$.
8. Two, yes, if one leg is perpendicular to both bases. Three, no: then the fourth would be 90° as well, and it would be a rectangle.
:::

## Self-check

> [!CHECK]
> - Which angles of a trapezoid add up to 180°?
> - What do you gain when a trapezoid is isosceles?
> - Which diagonal of a kite is cut in half?

## Checkpoint

Parallelograms help with triangles, too. Join two midpoints and see what happens: [GE24](/tracks/geometry/ge24-the-midsegment).
