---
title: "GE25: Which shapes fill a floor?"
group: "Unit 3: Four sides and more"
summary: Squares do it, hexagons do it, pentagons don't. One number decides.
---
## What you'll learn

- when tiles fit around a point
- why only three regular polygons can cover a floor alone
- why every triangle and every quadrilateral can

## Around a corner

A **tiling** covers a surface with shapes, without gaps and without overlaps. Look at a point where the corners of several tiles meet. The angles there fill a full turn, so they add up to exactly 360°. That's all you need.

Take regular polygons of one kind. How many fit around a point?

| Tile | Each angle | How many fit |
|---|---|---|
| triangle | 60° | $`360 \div 60 = 6`$ |
| square | 90° | $`360 \div 90 = 4`$ |
| pentagon | 108° | $`360 \div 108 \approx 3.33`$, that's no whole number |
| hexagon | 120° | $`360 \div 120 = 3`$ |

```graph
alt: Three regular hexagons that meet at one point. Each has an angle of 120 degrees there, and together they fill the full turn.
title: Three hexagons fill the turn
grid: none
x: -3.4..3.4
y: -2.9..2.9
polygon (0, 0) (cos(90°)*1.4, sin(90°)*1.4) (1.4*sqrt(3)/2, 2.1) (1.4*sqrt(3), 1.4) (1.4*sqrt(3), 0) (1.4*sqrt(3)/2, -0.7)
polygon (0, 0) (0, 1.4) (-1.4*sqrt(3)/2, 2.1) (-1.4*sqrt(3), 1.4) (-1.4*sqrt(3), 0) (-1.4*sqrt(3)/2, -0.7)
polygon (0, 0) (1.4*sqrt(3)/2, -0.7) (1.4*sqrt(3)/2, -2.1) (0, -2.8) (-1.4*sqrt(3)/2, -2.1) (-1.4*sqrt(3)/2, -0.7)
angle (1.4*sqrt(3)/2, -0.7) (0, 0) (0, 1.4) "120°"
angle (0, 1.4) (0, 0) (-1.4*sqrt(3)/2, -0.7) "120°"
angle (-1.4*sqrt(3)/2, -0.7) (0, 0) (1.4*sqrt(3)/2, -0.7) "120°"
```

With three pentagons, a gap remains:

```math
360 - 3 \cdot 108 = 36
```

That's too small for a fourth one.

And beyond the hexagon? From seven sides on, each angle is larger than 120°, so three don't fit anymore, and two can't fill the turn, because each angle is less than 180°. So there are only **three** regular tilings with one kind of tile: triangles, squares and hexagons.

Can you cheat by moving the rows, as in a brick wall? Then a corner touches the middle of a side, and only 180° is left to fill. Again, only 60° and 90° go into that without a remainder.

That's a complete proof, and all it took was division. Bees chose the hexagon.

## Mix them

With different tiles there are more ways, as long as the angles at each point make 360°. *Two octagons and a square?* Each angle of a regular octagon is $`180 - 360 \div 8 = 135`$ degrees:

```math
135 + 135 + 90 = 360
```

It fits, and you've probably walked on it: it's a common pattern for bathroom floors.

> [!PITFALL]
> 360° at one point is necessary, but it doesn't promise a whole floor. Two pentagons and a decagon make $`108 + 108 + 144 = 360`$, and yet the pattern gets stuck after a few tiles. So 360° tells you what's impossible for sure, and what's worth a try.

## Every triangle works

What about a crooked triangle, with three different angles? Turn a copy by half a turn and put it against one side. The two make a **parallelogram**, because opposite sides are equal. And parallelograms fill strips, and strips fill the floor.

```graph
alt: Two rows of the same crooked triangle. Every second one is turned by half a turn, so two of them always make a parallelogram, and the rows have no gaps.
title: Any triangle fills the floor
grid: none
x: -0.6..11
y: -0.5..5.3
polygon (0, 0) (3, 0) (1, 2.4)
polygon (3, 0) (4, 2.4) (1, 2.4)
polygon (3, 0) (6, 0) (4, 2.4)
polygon (6, 0) (7, 2.4) (4, 2.4)
polygon (6, 0) (9, 0) (7, 2.4)
polygon (1, 2.4) (4, 2.4) (2, 4.8)
polygon (4, 2.4) (5, 4.8) (2, 4.8)
polygon (4, 2.4) (7, 2.4) (5, 4.8)
polygon (7, 2.4) (8, 4.8) (5, 4.8)
polygon (7, 2.4) (10, 2.4) (8, 4.8)
```

At each point inside, six corners meet: every angle of the triangle twice. That's $`2 \cdot 180 = 360`$.

And quadrilaterals? Their four angles are 360° together, so put one of each at every point. It works for **every** quadrilateral, however crooked, if you turn every second one by half a turn.

> [!TIP]
> Cut ten copies of any quadrilateral out of cardboard and try. It feels like magic, and you know the reason.

## Practice

1. How many equilateral triangles fit around a point?
2. Why can't regular octagons cover a floor alone?
3. Around a point lie a square, a regular hexagon and a regular polygon with 12 sides. Do they fit?
4. Around a point lie three equilateral triangles and some squares. How many squares?
5. Around a point lie two regular polygons with 12 sides and one other regular polygon. Which one?
6. Around a point lie a square, a pentagon and another regular polygon. How large must its angle be?
7. How many times does each angle of a crooked quadrilateral come at each point of its tiling?
8. Regular polygons of one kind should fit around a point 5 at a time. How large would each angle be? Is there such a polygon?

:::solution Answers
1. 6, because $`360 \div 60 = 6`$.
2. Each angle is 135°. Two make 270°, and the gap of 90° is too small for a third.
3. Yes. $`180 - 360 \div 12 = 150`$, and $`90 + 120 + 150 = 360`$.
4. 2. The triangles take $`3 \cdot 60 = 180`$, and $`180 \div 90 = 2`$.
5. An equilateral triangle: $`360 - 2 \cdot 150 = 60`$.
6. 162°, because $`360 - 90 - 108 = 162`$. That's a regular polygon with 20 sides.
7. Once. All four angles together are 360°.
8. 72°, because $`360 \div 5 = 72`$. There's none: a regular triangle has 60°, a square has 90°, and there's nothing between 3 and 4 sides.
:::

## Self-check

> [!CHECK]
> - Which number decides whether tiles fit around a point?
> - Which three regular polygons can cover a floor alone?
> - Why does every triangle do it?

## The whole unit on one page

| Shape | What you know | From |
|---|---|---|
| polygon with $`n`$ sides | angles together $`(n - 2) \cdot 180^\circ`$, exterior angles 360° | [GE19](/tracks/geometry/ge19-the-angles-of-a-polygon) |
| parallelogram | opposite sides and angles equal, diagonals cut each other in half | [GE20](/tracks/geometry/ge20-parallelograms) |
| four tests | sides, angles, diagonals, or one pair equal and parallel | [GE21](/tracks/geometry/ge21-is-it-a-parallelogram) |
| rectangle | equal diagonals | [GE22](/tracks/geometry/ge22-rectangles-rhombuses-squares) |
| rhombus | perpendicular diagonals that bisect the angles | [GE22](/tracks/geometry/ge22-rectangles-rhombuses-squares) |
| trapezoid | angles along a leg make 180° | [GE23](/tracks/geometry/ge23-trapezoids-and-kites) |
| kite | perpendicular diagonals, one pair of equal angles | [GE23](/tracks/geometry/ge23-trapezoids-and-kites) |
| midsegment | parallel, and half as long | [GE24](/tracks/geometry/ge24-the-midsegment) |
| tiles around a point | 360° together | this lesson |

## Checkpoint

That's unit 3. Test yourself with [Quadrilaterals and polygons](/decks/quadrilaterals-and-polygons). The next unit is about shapes that look the same and have a different size.
