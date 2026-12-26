---
title: "GE55: The area of a circle"
group: "Unit 7: Area and volume"
summary: Cut a pizza into thin slices and lay them side by side. It turns into a rectangle.
---
## What you'll learn

- why the area of a circle is $`\pi r^2`$
- how to get the radius back from an area
- how to work with rings

## Slices again

Give a regular polygon more and more sides. Its apothem comes closer and closer to the radius $`r`$, and its perimeter comes closer and closer to the circumference, $`2\pi r`$. So $`\frac{1}{2} \cdot a \cdot p`$ comes closer and closer to

```math
\frac{1}{2} \cdot r \cdot 2\pi r = \pi r^2
```

You can see it, too. Lay the slices of a circle side by side, one pointing up, the next pointing down:

```graph
alt: Eight slices of a circle, laid side by side, alternately pointing up and down. They make a shape close to a parallelogram, as high as the radius and as long as half the circumference.
title: Eight slices, side by side
grid: none
x: -1.2..14.5
y: -1.4..5
polygon (0, 0) (3.061, 0) (1.531, 3.696)
polygon (1.53, 3.696) (4.591, 3.696) (3.061, 0)
polygon (3.061, 0) (6.122, 0) (4.592, 3.696)
polygon (4.591, 3.696) (7.652, 3.696) (6.122, 0)
polygon (6.122, 0) (9.183, 0) (7.653, 3.696)
polygon (7.652, 3.696) (10.713, 3.696) (9.184, 0)
polygon (9.183, 0) (12.244, 0) (10.714, 3.696)
polygon (10.713, 3.696) (13.774, 3.696) (12.245, 0)
text (5.2, -0.85) "half of the way around"
text (-0.9, 1.6) "r"
```

The more slices, the straighter it gets. In the end it's a rectangle: as high as the radius, and as long as half the circumference, $`\pi r`$.

> **The area of a circle is** $`A = \pi r^2`$.

*A circle has a radius of 5.* Its area is $`\pi \cdot 5^2 = 25\pi`$, about 78.5. That's a little more than three squares with the side 5.

> [!PITFALL]
> Square the radius **first**, then multiply by $`\pi`$. And look at what you were given: with a diameter of 10, the radius is 5. Also, $`2\pi r`$ is a length and $`\pi r^2`$ is an area. The square is the reminder.

## Backwards

*A round table has an area of 2 m². How wide is it?*

```math
\sqrt{\frac{2}{\pi}} \approx 0.798
```

That's the radius, so it's about 1.6 m wide.

## Twice as wide, four times as much

*One pizza of 40 cm, or two of 28 cm?* The radii are 20 and 14. The large one has $`400\pi`$, and the two small ones have $`2 \cdot \pi \cdot 14^2 = 392\pi`$. The single one is larger. Areas grow with the **square** of the radius.

## Rings

A ring is a large circle without a small one in the same place:

```graph
alt: Two circles with the same center. The large one has the radius R, and the small one has the radius r. The ring lies between them.
title: A ring
grid: none
x: -5.4..5.4
y: -4.6..4.6
point O = (0, 0)
circle O 4
circle O 2
segment (0, 0) (3.464, 2)
segment (0, 0) (-1.732, 1)
text (1.9, 1.55) "R"
text (-1.2, 0.9) "r"
```

> $`A = \pi R^2 - \pi r^2 = \pi(R^2 - r^2)`$

*A ring has radii of 9 and 7.* It has $`\pi \cdot (9^2 - 7^2) = 32\pi`$.

> [!TIP]
> Don't subtract the radii first. $`9 - 7 = 2`$ would give $`4\pi`$, a circle with the width of the ring. That's something else.

## Practice

Leave $`\pi`$ in your answer in 1 to 5.

1. A circle has a radius of 7. How large is its area?
2. A circle has a diameter of 22. How large is its area?
3. A circle has a circumference of $`18\pi`$. How large is its area?
4. A half circle has a radius of 6. How large is its area?
5. A ring has radii of 10 and 6. How large is its area?
6. A circle has an area of $`169\pi`$. How long is its radius?
7. A sprinkler reaches 8 m far, all around. How many square meters does it water? Round to a whole number.
8. A circle just fits into a square with sides of 10. How much of the square is left over? Round to one decimal.
9. A pizza of 30 cm costs 9, and one of 40 cm costs 14. Which one gives you more for your money?

:::solution Answers
1. $`49\pi`$, because $`\pi \cdot 7^2 = 49\pi`$.
2. $`121\pi`$. The radius is 11, and $`\pi \cdot 11^2 = 121\pi`$.
3. $`81\pi`$. The radius is $`18 \div 2 = 9`$, and $`\pi \cdot 9^2 = 81\pi`$.
4. $`18\pi`$, because $`\frac{1}{2} \cdot \pi \cdot 6^2 = 18\pi`$.
5. $`64\pi`$, because $`\pi \cdot (10^2 - 6^2) = 64\pi`$.
6. 13, because $`\sqrt{169} = 13`$.
7. 201, because $`\pi \cdot 8^2 \approx 201`$.
8. 21.5, because $`10^2 - \pi \cdot 5^2 \approx 21.5`$.
9. The one of 40 cm. It has $`400\pi`$ for 14 and the other $`225\pi`$ for 9, and $`400 \div 14 \approx 28.6`$ is more than $`225 \div 9 = 25`$.
:::

## Self-check

> [!CHECK]
> - What shape do the slices of a circle turn into?
> - How do you find the radius from the area?
> - Why can't you subtract the radii of a ring first?

## Checkpoint

Now take only one slice, or what's left of a slice when you cut off its triangle: [GE56](/tracks/geometry/ge56-sectors-and-segments).
