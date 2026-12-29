---
title: "AB38: Paint the cube"
group: "Unit 3: Groups at work"
summary: Six faces, a few colors, and 24 turns. With the table of the turns, it's one line.
---
## What you'll learn

- how to count painted cubes
- how to paint corners and edges instead
- how to do the same for other solids

## The faces

Paint each face of a cube. Two cubes are the same if you can turn one so that it looks like the other. With 2 colors, how many are there? By hand, it takes a while, and it's easy to miss one.

Take the table of the turns from [AB35](/tracks/abstract-algebra/ab35-how-to-hold-a-cube), and count the loops of the faces:

| Turns | How many | What happens to the faces | Loops |
|---|---|---|---|
| $`e`$ | 1 | all stay | 6 |
| quarter turns around faces | 6 | two stay, one loop of 4 | 3 |
| half turns around faces | 3 | two stay, two swaps | 4 |
| thirds around corners | 8 | two loops of 3 | 2 |
| half turns around edges | 6 | three swaps | 3 |

Now Burnside:

```math
\frac{k^6 + 6k^3 + 3k^4 + 8k^2 + 6k^3}{24} = \frac{k^6 + 3k^4 + 12k^3 + 8k^2}{24}
```

- With 2 colors: $`\frac{64 + 48 + 96 + 32}{24} = 10`$
- With 3 colors: $`\frac{729 + 243 + 324 + 72}{24} = 57`$

You can check the first one: with 0, 1, 2, 3, 4, 5 and 6 black faces, there are $`1 + 1 + 2 + 2 + 2 + 1 + 1 = 10`$ cubes. Two black faces are next to each other or opposite. Three meet in a corner, or they make a U.

## The corners

The turns are the same, but the loops aren't. Now 8 corners move:

| Turns | How many | Loops of the corners |
|---|---|---|
| $`e`$ | 1 | 8 |
| quarter turns around faces | 6 | 2 |
| half turns around faces | 3 | 4 |
| thirds around corners | 8 | 4 |
| half turns around edges | 6 | 4 |

For a third around a corner, this corner and the opposite one stay, and the other six make two loops of 3. So the formula is $`\frac{k^8 + 17k^4 + 6k^2}{24}`$. With 2 colors, that's $`\frac{256 + 272 + 24}{24} = 23`$.

It's also the number of ways to paint the **faces of an octahedron**. Its faces lie where the cube has its corners.

## All different

What if all six faces have different colors, and you have exactly 6? Then no turn but $`e`$ keeps a cube, and Burnside becomes a simple division: $`\frac{6!}{24} = 30`$. These are the dice from [AB35](/tracks/abstract-algebra/ab35-how-to-hold-a-cube).

> [!PITFALL]
> "With 3 colors" means that up to 3 colors are used. The 57 cubes include the ones with only one or two colors.

> [!TIP]
> `paint(6, 3)` ([try it](/math#paint%286%2C%203%29)) paints the faces of a cube, and `paint(8, 2)` ([try it](/math#paint%288%2C%202%29)) the faces of an octahedron, or the corners of a cube.

## Practice

1. How many cubes are there with 1 color for the faces?
2. A quarter turn around a face: how many colorings of the faces with 3 colors does it keep?
3. A third around a corner: how many colorings of the faces with 4 colors does it keep?
4. How many cubes are there with up to 4 colors for the faces?
5. A tetrahedron has 1 turn with 4 loops of the faces, and 11 turns with 2 loops. How many ways are there to paint its faces with 2 colors?
6. And with 3 colors?
7. A half turn around an edge of a cube keeps that edge and the opposite one. How many loops do the 12 edges have?
8. How many cubes have exactly one red face and one blue face, and four white ones?
9. How many cubes use both of 2 colors at least once?

:::solution Answers
1. $`1`$. $`\frac{1 + 3 + 12 + 8}{24} = 1`$.
2. $`27`$. Three loops: $`3^3 = 27`$.
3. $`16`$. Two loops: $`4^2 = 16`$.
4. $`240`$. $`\frac{4096 + 768 + 768 + 128}{24} = 240`$.
5. $`5`$. $`\frac{16 + 11 \cdot 4}{12} = 5`$. Only the number of black faces counts.
6. $`15`$. $`\frac{81 + 11 \cdot 9}{12} = 15`$.
7. $`7`$. Two stay, and the other ten make five swaps.
8. $`2`$. Red and blue are neighbors, or they're opposite.
9. $`8`$. 10 in all, without the two that have one color.
:::

## Self-check

> [!CHECK]
> - What are the loops of the faces for each kind of turn?
> - Why do the corners give another formula, though the turns are the same?
> - When is a simple division enough?
