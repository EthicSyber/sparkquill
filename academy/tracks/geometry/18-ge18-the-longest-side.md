---
title: "GE18: Which side is the longest?"
group: "Unit 2: Congruent triangles"
summary: The longest side lies opposite the largest angle, and no detour is ever shorter than the straight way.
---
## What you'll learn

- how angles tell you which side is longer
- which three lengths make a triangle
- why the perpendicular way to a line is the shortest

## Large opposite large

Open the scissors from [GE12](/tracks/geometry/ge12-two-sides-and-the-angle-between) wider, and the tips move apart. In a single triangle there's a rule like that too:

> **The longer side lies opposite the larger angle.**

And backwards: the larger angle lies opposite the longer side. So if you sort the sides by length, you've sorted the angles as well.

*A triangle has $`\angle A`$ of 80° and $`\angle B`$ of 40°. Which side is the longest?* The third angle is $`180 - 80 - 40 = 60`$ degrees. The largest is $`\angle A`$, so the longest side is $`BC`$. Then comes $`AB`$, opposite $`\angle C`$, and $`AC`$ is the shortest.

## Why

*Given: $`AC`$ is longer than $`AB`$. Prove: $`\angle B`$ is larger than $`\angle C`$.* Go from $`A`$ along the long side, but only as far as $`AB`$ is long. Call that point $`D`$.

```graph
alt: A triangle A B C in which A C is longer than A B. The point D on A C is as far from A as B is. The segment B D cuts the angle at B into two parts.
title: The point D is as far from A as B is
grid: none
x: -1..9
y: -0.9..4
point A = (0, 0)
point C = (8, 0)
point B = (4*cos(50°), 4*sin(50°))
point D = (4, 0)
polygon A B C
segment B D
equal A B
equal A D
angle A B D "65°"
angle B D A "65°"
```

$`\triangle ABD`$ is isosceles, so $`\angle ABD = \angle ADB`$. Now compare both with the angles you want:

- $`\angle ABD`$ is only a **part** of $`\angle B`$, so $`\angle B`$ is larger.
- $`\angle ADB`$ is an **exterior angle** of $`\triangle DBC`$. It's as large as $`\angle C`$ and $`\angle DBC`$ together, so $`\angle C`$ is smaller.

$`\angle B`$ is larger than something that is larger than $`\angle C`$. So $`\angle B`$ is larger than $`\angle C`$.

And the way back: if $`\angle B`$ is larger than $`\angle C`$, could $`AC`$ be shorter than $`AB`$, or as long? Then $`\angle B`$ would be smaller than $`\angle C`$, or equal to it, and it's neither. So $`AC`$ is longer. This kind of proof rules out everything else until only one thing is left. It's called an **indirect proof**.

## The shortest way to a line

In [GE5](/tracks/geometry/ge05-halves-and-right-angles) you saw that the perpendicular way from a point to a line is the shortest. Now you can prove it. Any other way makes a right triangle with the perpendicular one, and is its hypotenuse. A right triangle has only one right angle, and that's its largest angle. So the side opposite it, the hypotenuse, is the longest one. Every slanted way is longer.

## Can any three lengths make a triangle?

Try to build one with sides of 8, 3 and 2. Fix the long side, and let the two short ones swing from its ends:

```graph
alt: A segment A B, 8 long. A side of length p starts at A and one of length q starts at B. Two sliders change their lengths. Their circles only cross when p and q together are more than 8.
grid: none
x: -7..15
y: -6.5..6.5
slider p = 3 (1..6 step 0.5)
slider q = 2 (1..6 step 0.5)
point A = (0, 0)
point B = (8, 0)
segment A B "8"
circle A p
circle B q
show "p + q" = p + q
```

With 3 and 2 the circles don't even touch. Together the short sides are only $`3 + 2 = 5`$ long, and they'd have to bridge 8. Make them longer, and as soon as they're more than 8 together, the circles cross and there's a triangle.

> **Any two sides of a triangle are longer together than the third one.**

Why? Drop the perpendicular from the third corner to the longest side. It cuts that side into two pieces, and each of the short sides is the hypotenuse over one of them. A hypotenuse is longer than a leg, so together they're longer than both pieces, and those make the whole side.

The rule says that a detour is always longer than the straight way. You only have to test the **longest** side against the other two, because the other pairs pass anyway.

*Which lengths can the third side have, if two sides are 5 and 9 long?* Call it $`x`$. If 9 is the longest, then $`x + 5`$ must be more than 9, so $`x`$ is more than 4. If $`x`$ is the longest, it must be less than $`5 + 9 = 14`$. Both together:

```math
4 < x < 14
```

> [!TIP]
> The third side always lies between the **difference** and the **sum** of the other two.

> [!PITFALL]
> 5, 9 and 14 don't make a triangle. The two short sides are exactly as long as the third one, so they lie flat on it. It has to be **more**, not the same.

## Practice

1. A triangle has $`\angle P`$ of 35° and $`\angle Q`$ of 100°. Which side is the longest, and which is the shortest?
2. A triangle has sides of $`AB = 7`$, $`BC = 9`$ and $`AC = 5`$. Which angle is the largest?
3. Which side of a right triangle is always the longest?

Is there a triangle with these sides?

4. 4, 5 and 8
5. 3, 6 and 10
6. 7, 7 and 14

Go on.

7. Two sides are 6 and 11 long. Between which numbers does the third side lie?
8. An isosceles triangle has sides of 4 and 9. How long is the third side?
9. From home to school it's 3 km, and from school to the gym 5 km. What are the shortest and the longest distance there can be from home to the gym?

:::solution Answers
1. The third angle is $`180 - 35 - 100 = 45`$ degrees. The longest side is $`PR`$, opposite $`\angle Q`$, and the shortest is $`QR`$, opposite $`\angle P`$.
2. $`\angle A`$, because $`BC`$ is the longest side and lies opposite it.
3. The hypotenuse, because it lies opposite the right angle, the largest one.
4. Yes, because $`4 + 5 = 9`$, and that's more than 8.
5. No, because $`3 + 6 = 9`$, and that's less than 10.
6. No, because $`7 + 7 = 14`$. The sides would lie flat on each other.
7. Between 5 and 17, because $`11 - 6 = 5`$ and $`11 + 6 = 17`$.
8. The third side is 9 long. With 4 there would be $`4 + 4 = 8`$ on one side, and that's less than 9.
9. 2 km and 8 km, when all three lie on one line: $`5 - 3 = 2`$ and $`5 + 3 = 8`$. Otherwise it's something in between.
:::

## Self-check

> [!CHECK]
> - Where do you find the longest side of a triangle?
> - How do you test whether three lengths make a triangle?
> - What does an indirect proof do?

## The whole unit on one page

| When you know | Then | From |
|---|---|---|
| two sides and the angle between them | congruent, by SAS | [GE12](/tracks/geometry/ge12-two-sides-and-the-angle-between) |
| two angles and a side | congruent, by ASA or AAS | [GE13](/tracks/geometry/ge13-two-angles-and-a-side) |
| three sides | congruent, by SSS | [GE15](/tracks/geometry/ge15-three-sides) |
| right angles, the hypotenuse and a leg | congruent, by HL | [GE17](/tracks/geometry/ge17-right-triangles) |
| congruent triangles | all six pairs of parts are equal | [GE16](/tracks/geometry/ge16-put-it-to-use) |
| two equal sides | the angles opposite are equal, and backwards | [GE14](/tracks/geometry/ge14-isosceles-triangles) |
| a point on a perpendicular bisector | equally far from both ends | [GE16](/tracks/geometry/ge16-put-it-to-use) |
| a point on an angle bisector | equally far from both sides | [GE17](/tracks/geometry/ge17-right-triangles) |
| a larger angle | a longer side opposite it | this lesson |
| two sides | the third lies between their difference and their sum | this lesson |

## Checkpoint

That's unit 2. Test yourself with [Congruent triangles](/decks/congruent-triangles), or practice in [Endless angles](/decks/generate:angles), where isosceles triangles turn up now. The next unit adds a fourth side.
