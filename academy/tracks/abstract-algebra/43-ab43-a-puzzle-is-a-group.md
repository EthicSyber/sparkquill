---
title: "AB43: A puzzle is a group"
group: "Unit 3: Groups at work"
summary: Every position of a puzzle is a permutation, and every move is one, too. How far away can the solution be?
---
## What you'll learn

- why the positions of a puzzle are a group
- how to find the shortest way by computer
- what God's number is

## A tiny puzzle

Four tiles lie in a row, and they should be in the order 1, 2, 3, 4. You have two moves:

- $`a`$ swaps the first two tiles.
- $`b`$ takes the last tile and puts it first.

Can you always solve it? And how many moves does it take at most?

Every move is a permutation of the four places. Doing moves one after the other means multiplying them. So the positions that you can reach are exactly the group that $`a = (1\;2)`$ and $`b = (1\;2\;3\;4)`$ make. From [AB17](/tracks/abstract-algebra/ab17-what-do-they-make), you know that a swap of neighbors and one large loop make everything: all $`4! = 24`$ positions.

> [!NOTE]
> The positions of such a puzzle are the members of a group, and the moves make the group. **Solving** a position means writing it as a product of moves.

That's a new kind of question. It's easy to know that a product exists. To find a short one is hard.

## In rings

Start at the solved position, and mark it with 0. All positions one move away get a 1. All new positions one more move away get a 2. And so on, ring by ring, as in [DM53](/tracks/discrete-math/dm53-ring-by-ring). For the tiny puzzle, with $`a`$, $`b`$ and the way back $`b'`$:

| Moves | 0 | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|---|
| Positions | 1 | 3 | 5 | 6 | 5 | 3 | 1 |

Together, that's 24. The farthest position needs 6 moves, and there's only one like it.

> [!NOTE]
> The number of moves that's always enough, and sometimes needed, is called **God's number** of the puzzle. Someone who knows everything would never need more.

You also see something nice: the puzzle looks the same from every position. The rings around any other position have the same sizes, because the group doesn't care where you start.

## A bound without a computer

How many positions can you reach with $`n`$ moves? If you have 3 choices for each move, there are at most $`3^n`$ rows of $`n`$ moves. So for many positions, you need many moves.

For Rubik's cube, count a half turn as one move. There are $`6 \cdot 3 = 18`$ moves. After a move, it makes no sense to turn the same face again, so 15 are left. With up to 16 moves, you get at most

```math
1 + 18 + 18 \cdot 15 + \dots + 18 \cdot 15^{15} \approx 8.4 \cdot 10^{18}
```

positions. But the cube has about $`4.3 \cdot 10^{19}`$. So some positions need at least 17 moves.

The true number is **20**. Four people proved it in 2010 with a clever plan and computers that would have taken 35 years on a single machine.

> [!PITFALL]
> Two different rows of moves can lead to the same position. So counting rows only gives a bound, and never the exact number.

> [!TIP]
> `farthest({(1, 2), (1, 2, 3, 4)})` ([try it](/math#farthest%28%7B%281%2C%202%29%2C%20%281%2C%202%2C%203%2C%204%29%7D%29)) finds the rings of a small puzzle, and `fewestmoves({(1, 2), (1, 2, 3, 4)}, (1, 3))` ([try it](/math#fewestmoves%28%7B%281%2C%202%29%2C%20%281%2C%202%2C%203%2C%204%29%7D%2C%20%281%2C%203%29%29)) the shortest way to a position.

## Practice

A puzzle has three tiles and two moves: $`a`$ swaps the first two, and $`c`$ swaps the last two.

1. How many positions does it have?
2. How many positions are exactly one move away?
3. What's its God's number?

A lamp has a dial with 12 positions. A move turns it by one step in either direction.

4. What's its God's number?
5. And if a move can also be 3 steps in either direction?

And now:

6. A puzzle has only the moves $`(1\;2\;3)`$ and $`(2\;3\;4)`$. How many positions does it have?
7. With 4 choices for each move, how many rows of exactly 5 moves are there?
8. You have 2 choices for each move, and the puzzle has 1000 positions. How many moves are needed at least for some position? Count all rows with up to $`n`$ moves.
9. A puzzle has one solved position, 4 positions that need one move, 6 that need two, and 1 that needs three. What's its God's number?

:::solution Answers
1. $`6`$. The two swaps make $`S_3`$.
2. $`2`$. One with $`a`$, one with $`c`$. Both undo themselves.
3. $`3`$. The rings are 1, 2, 2 and 1.
4. $`6`$. The opposite side.
5. $`3`$. For 5, take $`3 + 3 - 1`$. For 6, take $`3 + 3`$. For 4, take $`3 + 1`$.
6. $`12`$. Loops of 3 are even, so it's $`A_4`$.
7. $`1024`$. $`4^5 = 1024`$.
8. $`9`$. Up to 8 moves, there are $`1 + 2 + 4 + \dots + 256 = 511`$ rows. That isn't enough, but with 9 moves, it's 1023.
9. $`3`$. One position needs 3 moves, and none needs more.
:::

## Self-check

> [!CHECK]
> - What are the members of the group of a puzzle?
> - How does the search in rings work?
> - Why do you know without a computer that the cube sometimes needs 17 moves?
