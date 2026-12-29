---
title: "AB47: Solve it step by step"
group: "Unit 3: Groups at work"
summary: Fix one thing after another, and never lose what you have. The same idea solves the cube by hand and counts its positions in a moment.
---
## What you'll learn

- what's behind every method for the cube
- how a computer counts 43 quintillion positions without listing them
- how far you've come in this unit

## A chain of subgroups

If you solve a cube by hand, you go layer by layer. First, some edges are right. From now on, you only use series that keep them. Then the first corners are right, and you keep those, too. With each step, there are fewer series left that you may use, until only $`e`$ is left.

In the language of groups, that's a chain of subgroups, each one inside the one before:

```math
G = G_0 \supset G_1 \supset G_2 \supset \dots \supset \{e\}
```

Each $`G_k`$ is the stabilizer of everything that's already solved. In step $`k`$, you look at which coset you're in, and take a series that brings you into the next subgroup.

> [!NOTE]
> To solve a puzzle, choose a chain of subgroups, and for each step a short list of series, one for each coset. It's enough to have $`|G_0|/|G_1| + |G_1|/|G_2| + \dots`$ of them, though the group has the **product** of these numbers.

That's why you can learn it. A sum of small numbers instead of a product.

## Counting with a chain

The same chain counts the group. Look at the 48 stickers. Sticker 1 can go to 24 places. While it stays, a sticker of another corner can still go to 21 places, then the next one to 18, and so on. By [AB34](/tracks/abstract-algebra/ab34-what-stays), you multiply:

```math
24 \cdot 21 \cdot 18 \cdot 15 \cdot 12 \cdot 9 \cdot 6 = 88179840
```

for the corners, and for the edges with the corners in place:

```math
24 \cdot 22 \cdot 20 \cdot 18 \cdot 16 \cdot 14 \cdot 12 \cdot 10 \cdot 8 \cdot 6 \cdot 2 = 490497638400
```

The product of the two is $`43252003274489856000`$. You can see the laws in it: the last corner has no choice of its twist, the last edge has no flip, and once the corners are in place, the edges have to be even.

A program can do that for any puzzle with only its moves. Charles Sims found the method around 1970, and the math tools use it.

## A shorter chain

In 1981, Morwen Thistlethwaite found a chain with only four steps. In each one, some faces may only be turned by 180°:

| Moves that are left | How many positions | Cosets in this step |
|---|---|---|
| all | $`4.3 \cdot 10^{19}`$ | 2048 |
| F and B only by 180° | $`2.1 \cdot 10^{16}`$ | 1082565 |
| R and L only by 180°, too | $`1.95 \cdot 10^{10}`$ | 29400 |
| all faces only by 180° | 663552 | 663552 |

The numbers on the right are small enough to look through completely. That proved that 52 turns are always enough. From there, people got it down to 20 in 2010, and 20 is the truth.

## Checkpoint

Look at what the few rules of a group can do now:

- They count: necklaces, painted cubes, molecules.
- They forbid: no wallpaper with fifths, no single twisted corner.
- They prove: Cauchy's theorem, with a clock and some rows.
- They solve: commutators, conjugates and chains, for the cube and for any puzzle like it.

So far, there was only one operation. Numbers have two: plus and times. In the next unit, you'll see what happens when both live together: in rings.

> [!PITFALL]
> A chain of subgroups solves every position, but not on the shortest way. Along the detour through the subgroups, you take more turns than you'd need.

> [!TIP]
> `groupsize({R, U})` ([try it](/math#groupsize%28%7BR%2C%20U%7D%29)) shows such a chain for two faces: which sticker can still go to how many places.

## Practice

1. A chain has steps with 24, 21 and 6 cosets. How many positions does the puzzle have?
2. How many series do you need to know at most for this puzzle, one for each coset?
3. $`S_5`$ moves 5 things. Fix 1, then 2, then 3, then 4. How many places are left for 3 while 1 and 2 stay?
4. How many permutations in $`S_6`$ keep 1, 2 and 3 in place?
5. In $`A_5`$, 1 can go to 5 places, and while it stays, 2 can go to 4. How many places are left for 3 while both stay?
6. How many edges of the cube can you still flip freely if the first 11 are right?
7. $`2048 \cdot 1082565 \cdot 29400 \cdot 663552`$ is the number of positions of the cube. How many cosets are there in the third step?
8. Two chains for the same group have different steps. Can the products of their numbers be different?
9. How many turns are always enough for the cube, if you know everything and count a half turn as one?

:::solution Answers
1. $`3024`$. $`24 \cdot 21 \cdot 6 = 3024`$.
2. $`51`$. $`24 + 21 + 6 = 51`$.
3. $`3`$. It can stay, or go to 4 or 5.
4. $`6`$. $`3! = 6`$.
5. $`3`$. $`\frac{60}{5 \cdot 4} = 3`$.
6. $`0`$. The number of flipped edges is even.
7. $`29400`$. The steps go from left to right.
8. No. Both are the size of the group.
9. $`20`$. That's God's number of the cube.
:::

## Self-check

> [!CHECK]
> - What does a chain of subgroups have to do with solving a puzzle?
> - Why is a sum of cosets better than their product?
> - How does a program count the positions of the cube?
