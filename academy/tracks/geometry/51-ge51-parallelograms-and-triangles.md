---
title: "GE51: Parallelograms and triangles"
group: "Unit 7: Area and volume"
summary: Push the top along, and the area stays. Then every triangle is half of something you know.
---
## What you'll learn

- why a parallelogram has the area of a rectangle
- why a triangle is half of it
- how to find an altitude from an area

## Push it

Move the slider. The base stays, and the top slides along a parallel line.

```graph
alt: A parallelogram with a base of 6 and a height of 4. A slider pushes the upper side along. The area stays 24, while the slanted side gets longer.
grid: none
x: -1..11
y: -1..5.4
slider k = 2 (0..4 step 0.5)
point A = (0, 0)
point B = (6, 0)
point C = (6 + k, 4)
point D = (k, 4)
point H = (k, 0)
polygon A B C D
dashed segment D H
dashed line (0, 4) (1, 4)
show "Area" = area(A, B, C, D)
show "Slanted side" = dist(A, D)
```

*Why doesn't the area change?* Cut off the triangle on the left, $`AHD`$, and put it on at the right. Now it's a rectangle with the same base and the same height. (The two triangles are congruent by HL: the slanted sides are equal, and so are the heights.)

> **The area of a parallelogram is base times height:** $`A = b \cdot h`$.

The **height** is the distance between the base and the side opposite it, so it's perpendicular to the base.

> [!PITFALL]
> Don't multiply the two sides. The slanted side is longer than the height, and it changes when you push. The area doesn't.

## Half of it

Turn a triangle around the midpoint of one side, and add it to the first one. Together they make a parallelogram ([GE21](/tracks/geometry/ge21-is-it-a-parallelogram)).

```graph
alt: The triangle A B C, and a dashed copy of it that is turned around the midpoint of the side B C. Together they make a parallelogram.
title: Two of them make a parallelogram
grid: none
x: -1..10
y: -1..5.2
point A = (0, 0)
point B = (6, 0)
point C = (2, 4)
polygon A B C
dashed segment B (8, 4)
dashed segment C (8, 4)
point H = (2, 0)
dashed segment C H
angle C H B
text (2.2, 1.6) "h"
text (3.4, -0.7) "b"
```

> **The area of a triangle is half of base times height:** $`A = \frac{1}{2} \cdot b \cdot h`$.

*A triangle has a base of 9 and a height of 6.* Its area is $`\frac{1}{2} \cdot 9 \cdot 6 = 27`$.

In a **right** triangle, the legs are base and height for each other. With legs of 6 and 8, it's $`\frac{1}{2} \cdot 6 \cdot 8 = 24`$.

The height can also lie **outside**. In an obtuse triangle, lengthen the base and measure from there. The formula stays the same.

## Three bases, one area

You can choose any side as the base, as long as you take the height that belongs to it. All three give the same area. That's a way to find heights:

*A right triangle has sides of 6, 8 and 10. How long is the altitude on the hypotenuse?* The area is 24, with the legs. With the hypotenuse as the base:

```math
\begin{aligned}
\frac{1}{2} \cdot 10 \cdot x &= 24 && \text{multiply} \\
5x &= 24 && \text{divide by 5} \\
x &= 4.8
\end{aligned}
```

## Same base, same height

Push the top of a triangle along a parallel to the base. The area stays, as it did with the parallelogram. So this is true for free:

> **A median cuts a triangle into two of equal area.** Both have half of the base, and the same height.

> [!TIP]
> When triangles have the same height, their areas are in the ratio of their bases. You don't even need to know the height.

## Practice

1. A parallelogram has a base of 11 and a height of 6. How large is its area?
2. A triangle has a base of 14 and a height of 9. How large is its area?
3. A right triangle has legs of 9 and 12. How large is its area?
4. A triangle has an area of 45 and a base of 10. How large is its height?
5. The sides of a parallelogram are 10 and 6, and the height on the side of 10 is 4.8. How large is the height on the side of 6?
6. An isosceles triangle has sides of 13, 13 and 10. How large is its area?
7. A right triangle has legs of 5 and 12. How long is the altitude on the hypotenuse? Round to two decimals.
8. $`D`$ lies on $`BC`$, with $`BD = 4`$ and $`DC = 6`$. The area of $`\triangle ABC`$ is 35. How large is the area of $`\triangle ABD`$?
9. The sides of a parallelogram are 8 and 5. How large can its area be at most?

:::solution Answers
1. 66, because $`11 \cdot 6 = 66`$.
2. 63, because $`\frac{1}{2} \cdot 14 \cdot 9 = 63`$.
3. 54, because $`\frac{1}{2} \cdot 9 \cdot 12 = 54`$.
4. 9. From $`\frac{1}{2} \cdot 10 \cdot x = 45`$ comes $`x = 9`$.
5. 8. The area is $`10 \cdot 4.8 = 48`$, and $`48 \div 6 = 8`$.
6. 60. The altitude goes to the middle of the base: $`\sqrt{13^2 - 5^2} = 12`$, and $`\frac{1}{2} \cdot 10 \cdot 12 = 60`$.
7. 4.62. The hypotenuse is 13 and the area is 30, so it's $`\frac{60}{13} \approx 4.62`$.
8. 14. The height is the same, so it's 4 of 10 shares: $`35 \cdot 4 \div 10 = 14`$.
9. 40. The height is at most as long as the slanted side, and then it's a rectangle: $`8 \cdot 5 = 40`$.
:::

## Self-check

> [!CHECK]
> - Which piece do you cut off a parallelogram, and where does it go?
> - Why is there a "half" in the formula for a triangle?
> - How do you find an altitude when you know the area?

## Checkpoint

With triangles, you can cut up everything that has straight sides: [GE52](/tracks/geometry/ge52-trapezoids-and-kites).
