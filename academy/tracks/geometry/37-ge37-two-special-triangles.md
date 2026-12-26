---
title: "GE37: Two special right triangles"
group: "Unit 5: Right triangles"
summary: Half a square and half an equilateral triangle. Their sides are always in the same ratio.
---
## What you'll learn

- the sides of a triangle with 45°, 45° and 90°
- the sides of a triangle with 30°, 60° and 90°
- how to use them without a calculator

## Half a square

Cut a square with sides of 1 along its diagonal. Each half has the angles 45°, 45° and 90°, and the hypotenuse is $`\sqrt{1^2 + 1^2} = \sqrt{2}`$ long.

```graph
alt: A right triangle with two legs of 1. Both sharp angles are 45 degrees, and the hypotenuse is the root of 2.
title: 45°, 45°, 90°
grid: none
x: -1..5
y: -0.8..4.6
point A = (0, 0)
point C = (4, 0)
point B = (4, 4)
polygon A B C
angle A C B
angle C A B "45°"
angle A B C "45°"
text (2, -0.4) "1"
text (4.4, 2) "1"
text (1.6, 2.4) "√2"
```

All triangles with these angles are similar. So for **every** one of them:

> **45-45-90: the hypotenuse is $`\sqrt{2}`$ times as long as a leg.**

*A leg is 7 long.* The hypotenuse is $`7\sqrt{2}`$, about 9.9.

*The hypotenuse is 10 long.* Now divide:

```math
\frac{10}{\sqrt{2}} = \frac{10\sqrt{2}}{2} = 5\sqrt{2}
```

(Multiply top and bottom by $`\sqrt{2}`$, and the root leaves the bottom.) Each leg is about 7.07 long.

## Half an equilateral triangle

Cut an equilateral triangle with sides of 2 along its altitude. Each half has the angles 30°, 60° and 90°. The hypotenuse is 2, the short leg is half of the base, so 1, and the long leg is $`\sqrt{2^2 - 1^2} = \sqrt{3}`$.

```graph
alt: A right triangle with a short leg of 1, a hypotenuse of 2, and a long leg of the root of 3. The angle opposite the short leg is 30 degrees, the one opposite the long leg is 60 degrees.
title: 30°, 60°, 90°
grid: none
x: -1..4.6
y: -0.9..5.4
point A = (0, 0)
point C = (2.6, 0)
point B = (2.6, 2.6*sqrt(3))
polygon A B C
angle A C B
angle C A B "60°"
angle A B C "30°"
text (1.3, -0.5) "1"
text (3, 2.2) "√3"
text (0.8, 2.6) "2"
```

> **30-60-90: the hypotenuse is twice as long as the short leg, and the long leg is $`\sqrt{3}`$ times as long as the short leg.**

The first half of that isn't new: you proved it in [GE17](/tracks/geometry/ge17-right-triangles).

> [!PITFALL]
> The short leg lies opposite the **30°**, and the long leg opposite the **60°**. And $`\sqrt{3}`$ belongs to the leg, not to the hypotenuse, because it's less than 2.

## Always go over the short leg

*The long leg is 9 long. How long are the others?*

```math
\frac{9}{\sqrt{3}} = \frac{9\sqrt{3}}{3} = 3\sqrt{3}
```

That's the short leg, and the hypotenuse is twice as long, $`6\sqrt{3}`$.

*How high is an equilateral triangle with sides of 12?* Its altitude cuts it into two halves with a short leg of 6, so it's $`6\sqrt{3}`$, about 10.39.

> [!TIP]
> Forgot the ratio? Draw the square with sides of 1 or the equilateral triangle with sides of 2, and use Pythagoras. It takes ten seconds.

## Practice

Give roots in their simplest form.

1. A 45-45-90 triangle has a leg of 5. How long is the hypotenuse?
2. A 45-45-90 triangle has a hypotenuse of 8. How long is a leg?
3. A 30-60-90 triangle has a short leg of 4. How long is the hypotenuse?
4. A 30-60-90 triangle has a short leg of 4. How long is the long leg?
5. A 30-60-90 triangle has a hypotenuse of 14. How long is the long leg?
6. A 30-60-90 triangle has a long leg of 6. How long is the short leg?
7. How long is the diagonal of a square with sides of $`3\sqrt{2}`$?
8. How high is an equilateral triangle with sides of 10?
9. A ramp rises at 30° and is 5 m long. How many meters high does it go?

:::solution Answers
1. $`5\sqrt{2}`$
2. $`4\sqrt{2}`$, because $`\frac{8}{\sqrt{2}} = 4\sqrt{2}`$.
3. 8, because $`2 \cdot 4 = 8`$.
4. $`4\sqrt{3}`$
5. $`7\sqrt{3}`$. The short leg is 7.
6. $`2\sqrt{3}`$, because $`\frac{6}{\sqrt{3}} = 2\sqrt{3}`$.
7. 6, because $`3\sqrt{2} \cdot \sqrt{2} = 6`$.
8. $`5\sqrt{3}`$, about 8.66.
9. 2.5, because $`5 \div 2 = 2.5`$. The height lies opposite the 30°.
:::

## Self-check

> [!CHECK]
> - Which shape do you cut in half to get each triangle?
> - Which side is $`\sqrt{3}`$ times as long as which?
> - Why does the ratio hold for every size?

## Checkpoint

These two work because their angles fix the ratios of their sides. But so does **every** angle: [GE38](/tracks/geometry/ge38-sine-cosine-tangent).
