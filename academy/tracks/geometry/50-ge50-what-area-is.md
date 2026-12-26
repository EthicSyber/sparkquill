---
title: "GE50: What area is"
group: "Unit 7: Area and volume"
summary: How many squares fit into it? Every rule in this unit starts from that question.
---
## What you'll learn

- what the area of a shape measures
- why you multiply for a rectangle
- how to add, subtract and change units

## Counting squares

A fence goes **around** a garden. Grass covers what's **inside**. The way around is the perimeter, and the size of the inside is the **area**.

To measure a length, you count how often a unit fits. For an area, the unit is a square with sides of 1: one square centimeter (cm²), one square meter (m²).

```graph
alt: A rectangle, 6 wide and 4 high. Lines cut it into 4 rows with 6 squares each.
title: 4 rows of 6 squares
grid: none
x: -1.5..7.5
y: -1.3..4.8
polygon (0, 0) (6, 0) (6, 4) (0, 4)
segment (1, 0) (1, 4)
segment (2, 0) (2, 4)
segment (3, 0) (3, 4)
segment (4, 0) (4, 4)
segment (5, 0) (5, 4)
segment (0, 1) (6, 1)
segment (0, 2) (6, 2)
segment (0, 3) (6, 3)
text (2.8, -0.9) "6"
text (-0.9, 1.8) "4"
```

4 rows with 6 squares each are $`4 \cdot 6 = 24`$ squares. The same works when the sides aren't whole numbers, because you can cut the unit squares into smaller ones.

> **The area of a rectangle is width times height:** $`A = a \cdot b`$. For a square, that's $`A = a^2`$.

Two more facts carry everything that follows:

- Congruent shapes have the same area. Moving or turning a shape doesn't change it.
- When you cut a shape into pieces, the areas of the pieces add up to the whole.

> [!PITFALL]
> The perimeter doesn't tell you the area. A rectangle of 5 by 5 and one of 9 by 1 both have a perimeter of 20, but their areas are 25 and 9.

## Cut it up, or fill it up

*How large is this room?*

```graph
alt: A room in the shape of an L. The bottom side is 8, the left side is 6, the top side is 3 and the right side is 2. All corners are right angles.
title: All corners are right angles
grid: none
x: -1.8..9.5
y: -1.4..7
polygon (0, 0) (8, 0) (8, 2) (3, 2) (3, 6) (0, 6)
text (3.8, -0.9) "8"
text (-0.9, 2.8) "6"
text (1.3, 6.2) "3"
text (8.2, 0.8) "2"
```

**Cut it up.** A line cuts it into a lower part of 8 by 2 and an upper part of 3 by 4, because $`6 - 2 = 4`$:

```math
8 \cdot 2 + 3 \cdot 4 = 28
```

**Or fill it up.** Take the full rectangle and subtract the corner that's missing, which is 5 by 4:

```math
8 \cdot 6 - 5 \cdot 4 = 28
```

Two ways, one answer. That's also the best check there is.

## Working backwards

*A rectangle has an area of 91 and is 7 wide. How high is it?* From $`7x = 91`$ comes $`x = 13`$.

*A square has an area of 50. How long is its side?* $`\sqrt{50} = 5\sqrt{2}`$, about 7.07.

## Changing units

One meter is 100 centimeters. So one square meter is a square of 100 by 100 centimeters:

```math
100 \cdot 100 = 10000
```

That's 10,000 cm², not 100. You already know why from [GE32](/tracks/geometry/ge32-twice-as-large): lengths times 100 mean areas times $`100^2`$.

> [!TIP]
> Bring all lengths to the same unit **before** you multiply. 2 m by 30 cm is $`2 \cdot 0.3 = 0.6`$ m², and it's never 60 of anything.

## Practice

1. A rectangle is 12 long and 7.5 wide. How large is its area?
2. A square has a perimeter of 36. How large is its area?
3. A rectangle has an area of 84, and one side is 14. How long is its perimeter?
4. A wall is 5 m wide and 2.6 m high. It has a window of 1.5 m by 1.2 m. How many square meters are left to paint?
5. A pool of 10 by 6 has a path around it that's 1 wide. How large is the area of the path?
6. The diagonal of a rectangle is 13, and one side is 5. How large is its area?
7. How many tiles of 20 cm by 20 cm do you need for a floor of 4 m by 3 m?
8. How many square centimeters are 2.5 m²?
9. A rectangle has a perimeter of 30, and its length is twice its width. How large is its area?

:::solution Answers
1. 90, because $`12 \cdot 7.5 = 90`$.
2. 81. One side is $`36 \div 4 = 9`$, and $`9^2 = 81`$.
3. 40. The other side is $`84 \div 14 = 6`$, and $`2 \cdot (14 + 6) = 40`$.
4. 11.2 m². It's $`5 \cdot 2.6 - 1.5 \cdot 1.2 = 11.2`$.
5. 36. With the path it's 12 by 8, so $`12 \cdot 8 - 10 \cdot 6 = 36`$.
6. 60. The other side is $`\sqrt{13^2 - 5^2} = 12`$, and $`5 \cdot 12 = 60`$.
7. 300. There are 20 along one side and 15 along the other: $`20 \cdot 15 = 300`$.
8. 25000, because $`2.5 \cdot 10000 = 25000`$.
9. 50. From $`2(x + 2x) = 30`$ comes $`x = 5`$, and $`5 \cdot 10 = 50`$.
:::

## Self-check

> [!CHECK]
> - What's the difference between perimeter and area?
> - Which two ways can you use for a shape made of rectangles?
> - Why is one square meter 10,000 square centimeters?

## Checkpoint

What if the corners aren't right angles? Then you make them right angles: [GE51](/tracks/geometry/ge51-parallelograms-and-triangles).
