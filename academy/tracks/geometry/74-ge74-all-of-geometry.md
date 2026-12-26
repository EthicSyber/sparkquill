---
title: "GE74: All of geometry in one lesson"
group: "Unit 8: Coordinates and moving shapes"
summary: Eight units, a handful of ideas. See how they hang together, and try yourself on all of them.
---
## What you'll learn

- how the eight units belong together
- which few ideas everything rests on
- which tool fits which question

## Six ideas

You started with a point and a line. Since then, nothing was ever simply claimed. It all grew out of these:

1. **The parts make the whole.** That goes for lengths, angles, areas and volumes.
2. **Parallel lines keep angles.** From that alone comes the 180° in a triangle.
3. **Three fitting parts are enough.** Congruent triangles prove almost everything about shapes with straight sides and about circles.
4. **The same shape, another size.** Similar triangles give you Pythagoras, sine and cosine, and $`\pi`$.
5. **Cut thin slices.** That's where the area of a circle and the volume of a sphere come from.
6. **Move it.** Slides, turns and reflections say what congruent means, and a mirror finds the shortest way.

> [!TIP]
> Stuck? Draw one more line: a radius, a height, a diagonal, a parallel. Most problems in this track were solved by one line that wasn't there before.

## Which tool for which question?

| You want | and you have | Take |
|---|---|---|
| an angle | parallel lines or a triangle | sums of 180°, [GE9](/tracks/geometry/ge09-the-angles-of-a-triangle) |
| an angle | a circle | half of the arc, [GE43](/tracks/geometry/ge43-inscribed-angles) |
| an angle | two sides of a right triangle | sine, cosine, tangent, [GE40](/tracks/geometry/ge40-find-an-angle) |
| a length | a right angle and two sides | Pythagoras, [GE34](/tracks/geometry/ge34-the-theorem-of-pythagoras) |
| a length | two shapes that look alike | a proportion, [GE28](/tracks/geometry/ge28-two-angles-are-enough) |
| a length | two points on a grid | the distance, [GE62](/tracks/geometry/ge62-shapes-on-a-grid) |
| "are they equal?" | two triangles | SAS, ASA, SSS, HL, [GE16](/tracks/geometry/ge16-put-it-to-use) |
| an area | a crooked shape | triangles, [GE52](/tracks/geometry/ge52-trapezoids-and-kites) |
| a volume | a solid with a point | a third, [GE59](/tracks/geometry/ge59-pyramids-and-cones) |
| the shortest way | a detour over a line | a reflection, [GE73](/tracks/geometry/ge73-the-shortest-way) |

## One problem, many tools

*A right triangle has legs of 6 and 8. How large are the circle through its corners and the one that touches its sides?*

```graph
alt: A right triangle with legs of 8 and 6 on a grid, with its circumscribed circle around the center (4, 3) and its inscribed circle around (2, 2).
title: Two circles
size: equal
x: -2..10
y: -3..9
xstep: 1
ystep: 1
polygon (0, 0) (8, 0) (0, 6)
circle (4, 3) 5
circle (2, 2) 2
point (4, 3)
point (2, 2)
```

- **Pythagoras** gives the hypotenuse: $`\sqrt{6^2 + 8^2} = 10`$.
- **Thales** says that it's a diameter, so the outer radius is 5. On the grid, the center is the midpoint, $`(4, 3)`$.
- The **area** is $`\frac{1}{2} \cdot 6 \cdot 8 = 24`$, and half the perimeter is 12. So the inner radius is $`24 \div 12 = 2`$.
- The areas of the circles are $`25\pi`$ and $`4\pi`$.

Units 5, 6, 7 and 8 are all in there, and nobody had to measure anything.

> [!PITFALL]
> The three most common mistakes are the same from the first lesson to the last: reading an answer off the drawing, using a rule without checking what it needs, such as the right angle for Pythagoras, and mixing up the radius and the diameter.

## Practice

1. Two angles make a straight line. One is $`3x`$, and the other one is $`x + 40`$. How large is the first one?
2. How large is each angle of a regular 10-gon?
3. An isosceles triangle has legs of 17 and a base of 16. How large is its area?
4. A stick of 1.5 m has a shadow of 2 m, and a tree has a shadow of 12 m. How many meters high is the tree?
5. A ladder of 5 m makes an angle of 70° with the ground. How many meters high does it reach? Round to two decimals.
6. An arc has 130°. How large is an inscribed angle over it?
7. A circle has a radius of 8, and a point is 17 away from its center. How long is a tangent from the point?
8. A cone has a radius of 6 and a slant height of 10. How large is its volume? Leave $`\pi`$ in your answer.
9. The point $`(3, 8)`$ is turned by 90° counterclockwise around the origin. Where does it land?
10. You join the midpoints of the sides of a crooked quadrilateral. Which shape do you get?
11. A model is made 3 times as large. How many times as heavy does it get, from the same material?
12. A circle goes through $`(0, 0)`$, $`(6, 0)`$ and $`(0, 8)`$. What's its equation?

:::solution Answers
1. 105°. From $`3x + x + 40 = 180`$ comes $`x = 35`$, and $`3 \cdot 35 = 105`$.
2. 144°. The exterior angles are $`360 \div 10 = 36`$, and $`180 - 36 = 144`$.
3. 120. The height is $`\sqrt{17^2 - 8^2} = 15`$, and $`\frac{1}{2} \cdot 16 \cdot 15 = 120`$.
4. 9, because $`12 \cdot 1.5 \div 2 = 9`$.
5. 4.70, because $`5 \cdot \sin 70^\circ \approx 4.70`$.
6. 65°, because $`130 \div 2 = 65`$.
7. 15, because $`\sqrt{17^2 - 8^2} = 15`$.
8. $`96\pi`$. The height is $`\sqrt{10^2 - 6^2} = 8`$, and $`\frac{1}{3} \cdot \pi \cdot 6^2 \cdot 8 = 96\pi`$.
9. $`(-8, 3)`$
10. A parallelogram.
11. 27, because volumes grow with the cube: $`3^3 = 27`$.
12. $`(x - 3)^2 + (y - 4)^2 = 25`$. There's a right angle at the origin, so the center is the midpoint of the hypotenuse.
:::

## Self-check

> [!CHECK]
> - Which of the six ideas do you use most?
> - Which rule could you prove right now, without looking it up?
> - Which unit do you want to repeat?

## The last unit on one page

| Rule | From |
|---|---|
| midpoint: add and halve | [GE62](/tracks/geometry/ge62-shapes-on-a-grid) |
| parallel: equal slopes, perpendicular: product -1 | [GE63](/tracks/geometry/ge63-slope) |
| a line is $`y = mx + b`$ | [GE64](/tracks/geometry/ge64-lines-as-equations) |
| a proof needs letters, not numbers | [GE65](/tracks/geometry/ge65-proofs-with-coordinates) |
| a circle is $`(x - h)^2 + (y - k)^2 = r^2`$ | [GE66](/tracks/geometry/ge66-the-equation-of-a-circle) |
| slide: $`(x + a, y + b)`$ | [GE67](/tracks/geometry/ge67-slides) |
| mirror: $`(x, -y)`$, $`(-x, y)`$, $`(y, x)`$ | [GE68](/tracks/geometry/ge68-reflections) |
| turn by 90°: $`(-y, x)`$, by 180°: $`(-x, -y)`$ | [GE69](/tracks/geometry/ge69-turns) |
| two mirrors make a slide or a turn | [GE70](/tracks/geometry/ge70-one-move-after-another) |
| scale: $`(kx, ky)`$ | [GE71](/tracks/geometry/ge71-scaling) |
| a regular polygon has as many axes as sides | [GE72](/tracks/geometry/ge72-symmetry) |
| reflect, then go straight | [GE73](/tracks/geometry/ge73-the-shortest-way) |

## Checkpoint

That's all of it, from a single point to a proof of your own. Test yourself with [Coordinates and moves](/decks/coordinates-and-moves), or practice without end with [Endless coordinates](/decks/generate:coordinates). And if you haven't done [Algebra from the ground up](/tracks/algebra) yet, it's the other half of what comes next.
