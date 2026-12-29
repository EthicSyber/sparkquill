---
title: "AB39: Every color counted"
group: "Unit 3: Groups at work"
summary: How many patterns use black exactly three times? Put the loops into one polynomial, and it answers every question at once.
---
## What you'll learn

- what the cycle index of a group is
- how to count patterns with a given number of each color
- how chemists counted molecules with it

## Keep the loops apart

In Burnside's lemma, you only counted the loops. If you want to know how often each color is used, their lengths matter, too: a black loop of 3 makes 3 black things at once.

So write down every move as a product. $`x_1`$ is for a thing that stays, $`x_2`$ for a loop of 2, $`x_3`$ for a loop of 3, and so on. For the eight moves of a square on its corners:

| Moves | How many | Product |
|---|---|---|
| $`e`$ | 1 | $`x_1^4`$ |
| flips over the diagonals | 2 | $`x_1^2 x_2`$ |
| half turn, flips over the middles | 3 | $`x_2^2`$ |
| quarter turns | 2 | $`x_4`$ |

> [!NOTE]
> The average of these products is the **cycle index** of the group. For the square, it's
>
> $`\frac{x_1^4 + 2x_1^2 x_2 + 3x_2^2 + 2x_4}{8}`$

## What to put in

**The number of colors.** Put $`k`$ for every $`x`$, and you get Burnside's formula back.

**The colors themselves.** Call the colors $`b`$ and $`w`$. A thing that stays is black or white: $`x_1 = b + w`$. A loop of 2 is all black or all white: $`x_2 = b^2 + w^2`$. And $`x_4 = b^4 + w^4`$. Put that in and multiply out:

```math
b^4 + b^3 w + 2b^2 w^2 + b w^3 + w^4
```

Now read it: one pattern with 4 black corners, one with 3, **two** with 2, one with 1, and one with 0. This is **Pólya's theorem**.

## Only one number

Often, you only want one of these numbers. Then you don't have to multiply everything out. Ask each move: in how many ways can it share out its loops?

**An example.** The 6 corners of a hexagon, 3 black and 3 white, turns and flips allowed. The group is $`D_6`$ with 12 moves.

| Moves | How many | Loops | Ways to get 3 black |
|---|---|---|---|
| $`e`$ | 1 | six of 1 | $`\binom{6}{3} = 20`$ |
| turns by 60° and 300° | 2 | one of 6 | 0 |
| turns by 120° and 240° | 2 | two of 3 | 2 |
| half turn | 1 | three of 2 | 0 |
| flips through corners | 3 | two of 1, two of 2 | $`2 \cdot 2 = 4`$ |
| flips through sides | 3 | three of 2 | 0 |

$`\frac{20 + 2 \cdot 2 + 3 \cdot 4}{12} = 3`$. So there are 3 patterns.

## Molecules

Benzene is a ring of 6 carbon atoms with a hydrogen atom at each one. Swap 2 of the hydrogen atoms for chlorine. How many different molecules are there? It's the hexagon with 2 black corners, and the answer is 3. Chemists knew in the 19th century that there are exactly three of them. That was a strong argument that the molecule is a ring.

George Pólya built this theory in 1937, and chemical compounds were one of its main uses.

> [!PITFALL]
> A loop needs **one** color. With loops of 2 only, you can never get an odd number of black things.

> [!TIP]
> `cycleindex(D_4)` ([try it](/math#cycleindex%28D_4%29)) writes the polynomial, and `inventory(D_6, [3, 3])` ([try it](/math#inventory%28D_6%2C%20%5B3%2C%203%5D%29)) counts patterns with exactly 3 black and 3 white corners.

## Practice

Take the 4 corners of a square, turns and flips.

1. How many patterns have exactly 2 black corners?
2. How many have exactly 1 black corner?

Take the 6 corners of a hexagon, turns and flips.

3. How many patterns have exactly 2 black corners?
4. How many have exactly 4 black corners?

Take the 6 faces of a cube, with its 24 turns.

5. How many patterns have exactly 3 black faces?
6. How many have exactly 5 black faces?

And now:

7. A move has two loops of 2 and two loops of 1. In how many ways can 3 of the 6 things be black?
8. A move has three loops of 2. In how many ways can 4 of the 6 things be black?
9. How many different patterns do 3 black and 2 white beads make on a bracelet?

:::solution Answers
1. $`2`$. Next to each other, or opposite.
2. $`1`$. Every corner can go to every place.
3. $`3`$. The two are neighbors, or one is between them, or two are.
4. $`3`$. Swap black and white in the last one.
5. $`2`$. They meet in a corner, or they make a U.
6. $`1`$. Only the place of the white one counts, and that can be anywhere.
7. $`4`$. One loop of 2 and one loop of 1: $`2 \cdot 2 = 4`$.
8. $`3`$. Choose the loop that stays white.
9. $`2`$. The white ones are neighbors, or they aren't.
:::

## Self-check

> [!CHECK]
> - What does $`x_3`$ stand for in a cycle index?
> - What do you put in for $`x_3`$ if the colors are $`b`$ and $`w`$?
> - Why is there no pattern with 3 black things if all loops have the length 2?
