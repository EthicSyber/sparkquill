---
title: "AB45: Forty-three quintillion"
group: "Unit 3: Groups at work"
summary: How many positions does the cube have? And why can you never solve a cube if somebody turned a single corner by hand?
---
## What you'll learn

- how to count the positions of the cube
- the three laws that every turn obeys
- how to tell that a cube was taken apart

## Take it apart

Take a cube apart and put it together at random. How many ways are there?

- 8 corners in 8 places: $`8!`$ ways
- Each corner in one of 3 directions: $`3^8`$ ways
- 12 edges in 12 places: $`12!`$ ways
- Each edge in one of 2 directions: $`2^{12}`$ ways

```math
8! \cdot 3^8 \cdot 12! \cdot 2^{12} = 519024039293878272000
```

That's 519 quintillion. But can you reach all of these by turning? No, because every turn obeys three laws.

## Three laws

**Law 1: swaps.** A turn of a face moves 4 corners in a loop and 4 edges in a loop. Each loop of 4 is odd, so both together are even. So the permutation of all 20 pieces is always **even**, as you know it from [AB7](/tracks/abstract-algebra/ab07-even-or-odd).

**Law 2: twists.** Say for each corner by how many thirds it's twisted: 0, 1 or 2. For the top and the bottom, a turn changes nothing. For the other faces, it twists two corners by 1 and two by 2, and that adds up to 6. So the sum of all twists is always a **multiple of 3**.

**Law 3: flips.** In the same way, a turn flips no edge or four edges. So the number of flipped edges is always **even**.

> [!NOTE]
> A position of the cube can be reached if and only if
>
> - its permutation of the pieces is even,
> - its twists add up to a multiple of 3, and
> - its number of flipped edges is even.

You've seen why these are needed. That they're also enough follows from the next lesson: with some clever series, you can put any three pieces where you want.

## The number

The first law leaves half of the ways, the second one a third, and the third one a half: $`2 \cdot 3 \cdot 2 = 12`$. So:

```math
\frac{519024039293878272000}{12} = 43252003274489856000
```

That's 43 quintillion. If you looked at a million positions each second, you'd need more than a million years.

In the words of [AB20](/tracks/abstract-algebra/ab20-shift-it-along): the group of the cube has the index 12 in the group of all ways to put it together. There are 12 cosets, twelve worlds, and no turn leads from one to another.

## What can't happen

- Only **one corner is twisted**: the twists add up to 1 or 2. Impossible.
- Only **one edge is flipped**: 1 is odd. Impossible.
- Only **two pieces are swapped**: one swap is odd. Impossible.

If you ever have a cube like this at the end, somebody has turned a corner by hand or taken the cube apart. At random, only one of 12 cubes can be solved.

> [!PITFALL]
> Two corners swapped **and** two edges swapped is possible: two swaps are even. The series R U R' U' R' F R² U' R' U' R U R' F' does exactly that.

> [!TIP]
> `cubelaws(1, 0, 0)` ([try it](/math#cubelaws%281%2C%200%2C%200%29)) tests the three laws. The numbers are swaps, thirds of twists, and flipped edges. `groupsize({R, U, F, D, L, B})` ([try it](/math#groupsize%28%7BR%2C%20U%2C%20F%2C%20D%2C%20L%2C%20B%7D%29)) counts all positions in a moment.

## Practice

Can you reach it by turning?

1. Three corners in a loop, straight, and everything else solved
2. One corner twisted, everything else solved
3. One corner twisted by a third to the left, another one by a third to the right
4. Three edges flipped in their places
5. Four corners in a loop, and nothing else
6. Two corners swapped and two edges swapped

And now:

7. How many swaps does a loop of 4 take?
8. The small cube with 2 · 2 · 2 pieces has only corners. If you hold one corner fixed, the other 7 can be in any order, and their twists are free except for the last one. How many positions are there?
9. You put 24 cubes together at random. How many of them can be solved on average?

:::solution Answers
1. Yes. A loop of 3 is even.
2. No. The sum of the twists is no multiple of 3.
3. Yes. $`1 + 2 = 3`$.
4. No. 3 is odd.
5. No. A loop of 4 is odd.
6. Yes. Two swaps are even.
7. $`3`$. One less than its length.
8. $`3674160`$. $`7! \cdot 3^6 = 3674160`$.
9. $`2`$. $`\frac{24}{12} = 2`$.
:::

## Self-check

> [!CHECK]
> - Which three laws does every turn obey?
> - Where does the 12 come from?
> - What do you know if a single edge is flipped?
