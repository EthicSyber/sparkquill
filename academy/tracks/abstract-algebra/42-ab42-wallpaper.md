---
title: "AB42: Wallpaper"
group: "Unit 3: Groups at work"
summary: Repeat a pattern in two directions, and turns by a fifth become impossible. That's why there are exactly 17 kinds of wallpaper.
---
## What you'll learn

- which turns a repeating pattern can have
- why a fifth isn't among them
- what the 17 groups are

## In two directions

A bathroom floor repeats in two directions. You can slide it to the right and up, and it fits again. Besides slides, it can have mirrors, glides and turns. Which turns?

You know floors with squares, with quarter turns, and floors with hexagons, with turns by 60°. But have you ever seen a floor that repeats and has turns by 72°, like a regular pentagon? You haven't, and here's why.

## No fives

> [!NOTE]
> If a pattern repeats in two directions, it can only have turns by 180°, 120°, 90° and 60°. So the order of a turn is 1, 2, 3, 4 or 6.

> **Why?** Around some points, the pattern has turns by 72°. Take two such points $`A`$ and $`B`$ that are as close together as possible. They can't come closer and closer, because the pattern repeats in steps.

```graph
alt: Two points A and B, 6 apart. B turned around A by 72 degrees is B', and A turned around B the other way is A'. The two new points are only 2.3 apart.
title: Turn by 72 degrees, and the points move together
size: equal
grid: none
x: -1..7
y: -1.2..6.6
segment (0, 0) (6, 0)
segment (0, 0) (1.85, 5.71)
segment (6, 0) (4.15, 5.71)
dashed segment (1.85, 5.71) (4.15, 5.71)
scatter (0, 0) (6, 0) (4.15, 5.71) (1.85, 5.71)
text (0, -0.7) "A"
text (6, -0.7) "B"
text (1.85, 6.31) "B'"
text (4.15, 6.31) "A'"
text (1.2, 0.55) "72°"
text (4.8, 0.55) "72°"
```

> Turn $`B`$ around $`A`$ by 72°. You get $`B'`$. The pattern still fits, so there's a center of turns at $`B'`$, too. Turn $`A`$ around $`B`$ the other way, and you get $`A'`$. But look at the distance of $`A'`$ and $`B'`$: it's smaller than the one of $`A`$ and $`B`$. And those were the closest ones. That can't be. ∎

With the distance $`d`$ of $`A`$ and $`B`$ and an angle $`w`$, the new distance is $`d \cdot |1 - 2\cos w|`$:

| Turn by | New distance, if the old one is 1 | Is it possible? |
|---|---|---|
| 180° | $`3`$ | yes |
| 120° | $`2`$ | yes |
| 90° | $`1`$ | yes |
| 72° | $`0.38`$ | no, too close |
| 60° | $`0`$ | yes, it's the same point |

For turns smaller than 60°, it's even simpler: $`B`$ and $`B'`$ are already closer together than $`A`$ and $`B`$.

## Seventeen

Now go through all ways to mix slides, turns, mirrors and glides. It takes some pages, and there are exactly **17** groups. Sorted by their smallest turn:

| Smallest turn | Groups |
|---|---|
| none | 4 |
| 180° | 5 |
| 120° | 3 |
| 90° | 3 |
| 60° | 2 |

```math
4 + 5 + 3 + 3 + 2 = 17
```

Evgraf Fedorov proved it in 1891, together with the same question for space: there, 230 groups are possible, and every crystal has one of them. So a crystal can't have turns by 72° either.

## Almost

In 1982, Dan Shechtman saw a picture of a metal with ten bright spots in a ring, as if it had turns by 36°. Many didn't believe it. But the theorem is right, and so was the picture: the atoms are in order, but the pattern **never repeats**. Such things are called quasicrystals. In 2011, Shechtman got the Nobel Prize for them.

> [!PITFALL]
> The theorem is only about patterns that repeat. A single flower can have five petals, and a plate can have turns by 72°.

> [!TIP]
> `abs(1 - 2cos(72 deg))` ([try it](/math#abs%281%20-%202cos%2872%20deg%29%29)) gives the number from the table. Try other angles.

## Practice

Can a repeating pattern have turns by this angle?

1. 90°
2. 45°
3. 120°
4. 36°
5. 60°

And now:

6. A floor has turns by 60°. How many different turns, 0° included, are there around such a point?
7. A floor has turns by 90° around one point and by 180° around another one. What's the smallest turn of the pattern, in degrees?
8. If there were turns by 60° and by 90° around the same point, by which smallest angle could you turn there, in degrees?
9. How many of the 17 groups have a turn that isn't by 180°?

:::solution Answers
1. Yes. Squares do it.
2. No. The points would come closer and closer.
3. Yes. Triangles and hexagons do it.
4. No. The same turn, done twice, would be 72°.
5. Yes. Hexagons do it.
6. $`6`$. $`\frac{360}{60} = 6`$.
7. $`90`$. That's the one that counts in the table.
8. $`30`$. First 90° forward, then 60° back. That's impossible, so no pattern has both.
9. $`8`$. $`3 + 3 + 2 = 8`$.
:::

## Self-check

> [!CHECK]
> - Which turns can a repeating pattern have?
> - What goes wrong with turns by 72°?
> - What's special about a quasicrystal?
