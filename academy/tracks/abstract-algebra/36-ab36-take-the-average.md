---
title: "AB36: Take the average"
group: "Unit 3: Groups at work"
summary: How many patterns are really different? Ask every move how many it keeps, and take the average. It's always a whole number.
---
## What you'll learn

- how to count patterns when turning doesn't matter
- Burnside's lemma, and why it's true
- how loops tell you what a move keeps

## Four corners, two colors

Color each corner of a square black or white. There are $`2^4 = 16`$ ways. But you may turn the square. How many are really different?

You can still do this one by hand:

```graph
alt: Six squares with full and hollow corners. The numbers of full corners are 0, 1, 2 next to each other, 2 opposite each other, 3 and 4. Below them are the numbers 1, 4, 4, 2, 4 and 1.
title: Six patterns, and how often each one is among the 16
grid: none
x: -0.6..15.8
y: -1.1..2.1
polygon (0, 0) (1.6, 0) (1.6, 1.6) (0, 1.6)
hollow point (0, 0)
hollow point (1.6, 0)
hollow point (1.6, 1.6)
hollow point (0, 1.6)
text (0.8, -0.8) "1"
polygon (2.7, 0) (4.3, 0) (4.3, 1.6) (2.7, 1.6)
point (2.7, 0)
hollow point (4.3, 0)
hollow point (4.3, 1.6)
hollow point (2.7, 1.6)
text (3.5, -0.8) "4"
polygon (5.4, 0) (7, 0) (7, 1.6) (5.4, 1.6)
scatter (5.4, 0) (7, 0)
hollow point (7, 1.6)
hollow point (5.4, 1.6)
text (6.2, -0.8) "4"
polygon (8.1, 0) (9.7, 0) (9.7, 1.6) (8.1, 1.6)
scatter (8.1, 0) (9.7, 1.6)
hollow point (9.7, 0)
hollow point (8.1, 1.6)
text (8.9, -0.8) "2"
polygon (10.8, 0) (12.4, 0) (12.4, 1.6) (10.8, 1.6)
scatter (10.8, 0) (12.4, 0) (12.4, 1.6)
hollow point (10.8, 1.6)
text (11.6, -0.8) "4"
polygon (13.5, 0) (15.1, 0) (15.1, 1.6) (13.5, 1.6)
scatter (13.5, 0) (15.1, 0) (15.1, 1.6) (13.5, 1.6)
text (14.3, -0.8) "1"
```

There are 6. Below each one, you see how many of the 16 colorings are the same pattern: $`1 + 4 + 4 + 2 + 4 + 1 = 16`$. Dividing 16 by the 4 turns gives 4, and that's wrong, because the orbits don't have the same size.

## Ask the moves

Turn the question around. For each move, count the colorings that it **keeps**:

| Move | It keeps a coloring if | How many |
|---|---|---|
| $`e`$ | always | 16 |
| quarter turn | all corners have the same color | 2 |
| half turn | opposite corners have the same color | 4 |
| three quarter turns | all corners have the same color | 2 |

The average is $`\frac{16 + 2 + 4 + 2}{4} = 6`$. There it is!

> [!NOTE]
> **Burnside's lemma:** the number of orbits is the average number of things that a move keeps.
>
> $`\text{orbits} = \frac{1}{|G|} \sum_{g} (\text{things that } g \text{ keeps})`$

> **Why?** Count all pairs of a move $`g`$ and a thing $`x`$ with $`g \cdot x = x`$. Move by move, that's the sum above. Thing by thing, it's the sum of all stabilizers. Now take an orbit with $`k`$ things. Each of them has a stabilizer with $`\frac{|G|}{k}`$ members. Together, that's $`|G|`$. So each orbit adds exactly $`|G|`$ to the sum, however large it is. Divide by $`|G|`$, and you've counted the orbits. ∎

## Count the loops

What does a move keep? If it sends corner 1 to corner 2, they need the same color. So all corners in a **loop** have the same color, and each loop can choose its own.

> [!NOTE]
> With $`k`$ colors, a move with $`c`$ loops keeps $`k^c`$ colorings. Things that stay in place are loops, too.

Now you can do any number of colors at once. For the square with turns and flips, the eight moves have these loops:

| Moves | How many | Loops | Keeps |
|---|---|---|---|
| $`e`$ | 1 | 4 | $`k^4`$ |
| flips over the diagonals | 2 | 3 | $`k^3`$ |
| half turn, flips over the middles | 3 | 2 | $`k^2`$ |
| quarter turns | 2 | 1 | $`k`$ |

```math
\frac{k^4 + 2k^3 + 3k^2 + 2k}{8}
```

With $`k = 3`$, that's $`\frac{81 + 54 + 27 + 6}{8} = 21`$.

> [!PITFALL]
> Don't forget the loops with one member. The flip over a diagonal has **three** loops on the corners: one swap, and two corners that stay.

> [!TIP]
> `patterns(D_4, 3)` ([try it](/math#patterns%28D_4%2C%203%29)) shows the whole table. Instead of `D_4`, you can write moves in loops: `patterns({(1, 2, 3, 4)}, 2)` ([try it](/math#patterns%28%7B%281%2C%202%2C%203%2C%204%29%7D%2C%202%29)).

## Practice

How many colorings does the move keep?

1. $`(1\;2\;3\;4\;5)`$ on 5 things, with 3 colors
2. $`(1\;2)(3\;4)`$ on 5 things, with 2 colors
3. $`(1\;2\;3)`$ on 6 things, with 2 colors
4. $`e`$ on 4 things, with 5 colors

How many different patterns are there?

5. The 3 corners of a triangle with 2 colors, turns only
6. The 3 corners of a triangle with 3 colors, turns and flips
7. The 4 corners of a square with 3 colors, turns only
8. A flag with 3 stripes and 2 colors, if you can look at it from both sides
9. A flag with 4 stripes and 3 colors, if you can look at it from both sides

:::solution Answers
1. $`3`$. One loop.
2. $`8`$. Three loops, because 5 stays: $`2^3 = 8`$.
3. $`16`$. The loop, and three things that stay: $`2^4 = 16`$.
4. $`625`$. $`5^4 = 625`$.
5. $`4`$. $`\frac{8 + 2 + 2}{3} = 4`$.
6. $`10`$. $`\frac{27 + 3 + 3 + 9 + 9 + 9}{6} = 10`$.
7. $`24`$. $`\frac{81 + 3 + 9 + 3}{4} = 24`$.
8. $`6`$. $`\frac{8 + 4}{2} = 6`$: turned around, the middle stripe stays.
9. $`45`$. $`\frac{81 + 9}{2} = 45`$.
:::

## Self-check

> [!CHECK]
> - Why can't you just divide by the size of the group?
> - What does Burnside's lemma say in words?
> - Why does a move with $`c`$ loops keep $`k^c`$ colorings?
