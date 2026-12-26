---
title: "GE40: Find an angle"
group: "Unit 5: Right triangles"
summary: Two sides give you a ratio, and the ratio gives you the angle.
---
## What you'll learn

- how to get from a ratio back to the angle
- how to solve a whole right triangle
- how to pick the tool that fits

## Backwards

*A road climbs 9 m over 100 m on the level. How steep is it, in degrees?* You know the opposite leg and the adjacent one, so you know the tangent:

```math
\tan A = \frac{9}{100} = 0.09
```

Which angle has the tangent 0.09? A calculator has a key for that question, the **inverse tangent**, written $`\tan^{-1}`$ or arctan. It says 5.14°, and you can check it: $`\tan 5.14^\circ \approx 0.09`$.

There's one for each of the three:

| You know | You press | You get |
|---|---|---|
| $`\sin A`$ | $`\sin^{-1}`$ | $`A`$ |
| $`\cos A`$ | $`\cos^{-1}`$ | $`A`$ |
| $`\tan A`$ | $`\tan^{-1}`$ | $`A`$ |

On the [math page](/math), type `degrees(atan(0.09))`.

> [!PITFALL]
> The little -1 is **no** exponent here. $`\tan^{-1}`$ asks "which angle?" and isn't $`\frac{1}{\tan}`$.

Some angles don't need a calculator at all. $`\sin A = \frac{1}{2}`$ means 30°, and $`\tan A = 1`$ means 45°. And for $`\cos A = \frac{1}{2}`$ it's 60°.

## Two sides, any two

*A ladder of 5 m stands 1.5 m from the wall. Which angle does it make with the ground?*

```graph
alt: A right triangle made of a wall, the ground and a ladder. The ladder is 5 m long, its foot is 1.5 m from the wall, and the angle at the foot is unknown.
grid: none
x: -1.6..3.4
y: -0.6..5.3
point A = (0, 0)
point C = (1.5, 0)
point B = (1.5, sqrt(22.75))
polygon A B C
angle A C B
angle 2 C A B
text (0.75, -0.35) "1.5"
text (0.3, 2.6) "5"
```

You know the adjacent leg and the hypotenuse, so it's the cosine: $`\cos A = \frac{1.5}{5} = 0.3`$. The inverse cosine gives 72.54°, because $`\cos 72.54^\circ \approx 0.3`$. For ladders, about 75° is considered safe, so move it a little closer.

## The whole triangle

To **solve** a triangle means to find all its sides and angles.

*In a right triangle, the legs are $`a = 7`$ and $`b = 10`$.*

1. The hypotenuse: $`\sqrt{7^2 + 10^2} \approx 12.21`$
2. The angle opposite $`a`$: its tangent is $`\frac{7}{10} = 0.7`$, so it's 34.99°, because $`\tan 34.99^\circ \approx 0.7`$.
3. The other angle: $`90 - 34.99 = 55.01`$ degrees.

> [!TIP]
> Always go back to the numbers that were **given**, and not to ones you rounded. That way a mistake doesn't travel on.

## Which tool?

| You have | You want | Take |
|---|---|---|
| two sides | the third side | Pythagoras |
| a side and a sharp angle | another side | sine, cosine or tangent |
| two sides | an angle | an inverse |
| one sharp angle | the other one | 90° minus it |
| 45°, or 30° and 60° | a side | the special ratios |

All of this needs a **right** angle. For other triangles there are the law of sines and the law of cosines, and those belong to trigonometry. Until then, an altitude helps.

## Practice

Round angles to one decimal.

1. $`\sin A = \frac{1}{2}`$. How large is $`A`$?
2. $`\tan A = 1`$. How large is $`A`$?
3. The leg opposite $`A`$ is 3, and the hypotenuse is 5. How large is $`A`$?
4. The leg opposite $`A`$ is 8, and the adjacent one is 15. How large is $`A`$?
5. The leg next to $`A`$ is 6, and the hypotenuse is 11. How large is $`A`$?
6. A roof rises 2.4 m over 4 m. How steep is it?
7. The sides of a rectangle are 5 and 12. Which angle does the diagonal make with the longer side?
8. The diagonals of a rhombus are 6 and 8. How large is its smaller angle?
9. A right triangle has a hypotenuse of 10 and an angle of 20°. How large is the other sharp angle?

:::solution Answers
1. 30°. It's the triangle with the short leg opposite the 30°.
2. 45°. Both legs are equal.
3. 36.9°, because $`\sin 36.9^\circ \approx 0.6`$.
4. 28.1°, because $`\tan 28.1^\circ \approx \frac{8}{15}`$.
5. 56.9°, because $`\cos 56.9^\circ \approx \frac{6}{11}`$.
6. 31°, because $`\tan 31^\circ \approx \frac{2.4}{4}`$.
7. 22.6°, because $`\tan 22.6^\circ \approx \frac{5}{12}`$.
8. 73.7°. Half of it has the tangent $`\frac{3}{4}`$ and is about 36.87°, and $`2 \cdot 36.87 \approx 73.7`$.
9. 70°, because $`90 - 20 = 70`$.
:::

## Self-check

> [!CHECK]
> - What does $`\sin^{-1}`$ ask?
> - Which inverse do you take when you know both legs?
> - Which triangles does all of this work for?

## The whole unit on one page

| Rule | When | From |
|---|---|---|
| $`h^2 = pq`$, $`a^2 = cp`$, $`b^2 = cq`$ | altitude from the right angle | [GE33](/tracks/geometry/ge33-three-in-one) |
| $`a^2 + b^2 = c^2`$ | right triangle | [GE34](/tracks/geometry/ge34-the-theorem-of-pythagoras) |
| distance $`\sqrt{(x_2 - x_1)^2 + (y_2 - y_1)^2}`$ | two points on a grid | [GE35](/tracks/geometry/ge35-find-the-right-triangle) |
| $`c^2`$ less, equal, more than $`a^2 + b^2`$ | acute, right, obtuse | [GE36](/tracks/geometry/ge36-the-other-way-around) |
| $`1 : 1 : \sqrt{2}`$ and $`1 : \sqrt{3} : 2`$ | 45-45-90 and 30-60-90 | [GE37](/tracks/geometry/ge37-two-special-triangles) |
| SOH-CAH-TOA | an angle and its ratios | [GE38](/tracks/geometry/ge38-sine-cosine-tangent) |
| known side, wanted side, ratio with both | find a side | [GE39](/tracks/geometry/ge39-find-a-side) |
| $`\sin^{-1}`$, $`\cos^{-1}`$, $`\tan^{-1}`$ | find an angle | this lesson |

## Checkpoint

That's unit 5. Test yourself with [Right triangles](/decks/right-triangles), or practice without end with [Endless right triangles](/decks/generate:right-triangles). The next unit is about the roundest shape there is: the circle.
