---
title: "GE56: Sectors and segments"
group: "Unit 7: Area and volume"
summary: A slice of a circle is its share of the whole, just like an arc.
---
## What you'll learn

- the area of a sector
- the area of a segment
- how to take apart shapes with round sides

## A slice is a share

A **sector** is the piece between two radii and an arc. A slice of 90° is a quarter of the circle, so it has a quarter of the area. In general:

> **A sector of $`n`$ degrees has the area** $`\frac{n}{360} \cdot \pi r^2`$.

*A sector has 40°, and the radius is 9:*

```math
\frac{40}{360} \cdot \pi \cdot 9^2 = 9\pi
```

It's the same share as for the length of the arc in [GE48](/tracks/geometry/ge48-pi). If you already know the arc, there's a shortcut that looks like a triangle: half of arc times radius. The arc here is $`2\pi`$ long, and $`\frac{1}{2} \cdot 2\pi \cdot 9 = 9\pi`$ again.

## A segment is a slice without its triangle

Join the ends of the arc by a chord. Between chord and arc lies a **segment**.

```graph
alt: A circle with the center O. The radii to A and B and the chord A B make a triangle with a right angle at O. The segment lies between the chord and the arc.
title: Sector minus triangle
grid: none
x: -5.4..5.4
y: -4.8..4.8
point O = (0, 0)
circle O 4
point A = (4*cos(45°), 4*sin(45°))
point B = (4*cos(135°), 4*sin(135°))
polygon O A B
angle A O B
text (-0.85, 3.2) "segment"
```

> **Segment = sector - triangle**

*The radius is 4, and the angle is 90°.* The sector is a quarter of the circle, and the triangle has two legs of 4:

```math
\frac{1}{4} \cdot \pi \cdot 4^2 - \frac{1}{2} \cdot 4 \cdot 4 = 4\pi - 8
```

That's about 4.57.

For other angles, you know the triangle from [GE53](/tracks/geometry/ge53-triangles-without-a-height): two sides, and the angle between them. *With a radius of 6 and 60°:*

```math
\frac{60}{360} \cdot \pi \cdot 6^2 - \frac{\sqrt{3}}{4} \cdot 6^2 = 6\pi - 9\sqrt{3}
```

> [!PITFALL]
> For a **major** segment, with more than 180°, the triangle is added, not subtracted. Look at the drawing before you write the sign.

## Shapes with round sides

Ask two questions: which shapes with straight sides and which pieces of circles do I see? And do they come on top, or are they cut out?

```graph
alt: A running track: a rectangle, 10 wide and 6 high, with a half circle added at its left and at its right end.
title: A rectangle and two half circles
grid: none
x: -4.4..14.4
y: -1.6..7.2
polygon (0, 0) (10, 0) (10, 6) (0, 6)
curve (10 + 3*cos(t), 3 + 3*sin(t)) for t in -pi/2..pi/2
curve (3*cos(t), 3 + 3*sin(t)) for t in pi/2..3pi/2
text (4.6, -1.05) "10"
text (-0.75, 2.8) "6"
```

The two half circles make one whole circle with a radius of 3:

```math
10 \cdot 6 + \pi \cdot 3^2 = 60 + 9\pi
```

That's about 88.3.

> [!TIP]
> Before you calculate, guess. This shape is larger than 60 and smaller than the rectangle of 16 by 6 around it, which has 96. An answer of 173 would tell you at once that you took the diameter for the radius.

## Practice

Leave $`\pi`$ in your answer in 1 to 6.

1. A sector has 90°, and the radius is 8. How large is its area?
2. A sector has 150°, and the radius is 6. How large is its area?
3. A sector has a radius of 10, and its arc is $`3\pi`$ long. How large is its area?
4. A sector has an area of $`6\pi`$, and the radius is 6. How many degrees does it have?
5. The radius is 10, and the angle is 90°. How large is the segment?
6. A square has sides of 6. A quarter circle with a radius of 6 around one corner is cut out. How much is left?
7. A windshield wiper is 60 cm long and turns by 120°. How many square centimeters does it wipe? Round to a whole number.
8. A window is a rectangle of 80 cm by 100 cm, with a half circle on the side of 80 cm. How large is it? Round to a whole number.
9. A dog on a leash of 5 m is tied to the corner of a large house. How many square meters can it reach? Round to one decimal.

:::solution Answers
1. $`16\pi`$, because $`\frac{1}{4} \cdot \pi \cdot 8^2 = 16\pi`$.
2. $`15\pi`$, because $`\frac{150}{360} \cdot \pi \cdot 6^2 = 15\pi`$.
3. $`15\pi`$, because $`\frac{1}{2} \cdot 3\pi \cdot 10 = 15\pi`$.
4. 60°. The whole circle has $`36\pi`$, so it's a sixth: $`360 \div 6 = 60`$.
5. $`25\pi - 50`$, because $`\frac{1}{4} \cdot \pi \cdot 10^2 - \frac{1}{2} \cdot 10 \cdot 10 = 25\pi - 50`$.
6. $`36 - 9\pi`$, because $`6^2 - \frac{1}{4} \cdot \pi \cdot 6^2 = 36 - 9\pi`$.
7. 3770, because $`\frac{120}{360} \cdot \pi \cdot 60^2 \approx 3770`$.
8. 10513, in square centimeters: $`80 \cdot 100 + \frac{1}{2} \cdot \pi \cdot 40^2 \approx 10513`$.
9. 58.9. The house takes a quarter of the circle: $`\frac{3}{4} \cdot \pi \cdot 5^2 \approx 58.9`$.
:::

## Self-check

> [!CHECK]
> - What do the length of an arc and the area of its sector have in common?
> - What do you subtract from a sector to get a segment?
> - How can you tell whether an answer is far too large?

## Checkpoint

That's all of flat land. Next, you leave the paper: [GE57](/tracks/geometry/ge57-prisms-and-cylinders).
