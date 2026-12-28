---
title: "DM14: More dominoes"
group: "Unit 1: Logic and proofs"
summary: Induction works wherever each case leans on smaller ones, not only on the one before.
---
## What you'll learn

- how to use induction without a sum
- what strong induction is
- how to find the hole in a false proof

## Not only sums

**$`2^n > n^2`$ for all $`n \ge 5`$.**

For 2, 3 and 4 it's wrong, so the first domino is number 5: $`32 > 25`$.

> **Base case:** $`2^5 = 32 > 25 = 5^2`$.
>
> **Induction step:** suppose $`2^n > n^2`$ for some $`n \ge 5`$. Then $`2^{n + 1} = 2 \cdot 2^n > 2n^2`$. Is that at least $`(n + 1)^2 = n^2 + 2n + 1`$? Yes: $`n^2 \ge 5n = 2n + 3n > 2n + 1`$. ∎

**$`n^3 - n`$ is a multiple of 3 for all $`n \ge 0`$.**

> **Base case:** $`0`$ is a multiple of 3.
>
> **Induction step:** $`(n + 1)^3 - (n + 1) = (n^3 - n) + 3(n^2 + n)`$. The first part is a multiple of 3, because we suppose it. The second one is a multiple of 3 anyway. ∎

The trick is to **find the old case inside the new one**.

## Tiles

A board has $`2^n \times 2^n`$ squares, and one of them, anywhere, is missing. You can cover the rest with L-shaped tiles of three squares. Always!

```graph
alt: A board of 4 by 4 squares with the upper right one missing, cut into four quarters. An L-shaped tile in the middle covers one square of each of the three quarters that have no hole.
title: One tile in the middle
size: equal
x: -1..5
y: -1..5
xstep: 1
ystep: 1
polygon (0, 0) (4, 0) (4, 4) (0, 4)
polygon (3, 3) (4, 3) (4, 4) (3, 4) "hole"
polygon (1, 1) (3, 1) (3, 2) (2, 2) (2, 3) (1, 3) "tile"
segment (2, 0) (2, 4)
segment (0, 2) (4, 2)
```

> **Base case:** a board of 2 × 2 with one square missing is exactly one tile.
>
> **Induction step:** cut the larger board into four quarters. One of them has the hole. Put a tile in the middle, so that it covers one square of each of the other three. Now **every** quarter has one square less, and each one can be covered, because we suppose it. ∎

The proof is also a recipe. It tells you how to lay the tiles, and it's exactly what programmers call **recursion**.

## Strong induction

Sometimes the domino just before isn't enough. Then use **all** the ones that have fallen already:

> **Base case:** the first statement is right. **Step:** if the statements up to $`n`$ are **all** right, then so is the next one.

**You can pay every amount from 8 cents on with 3-cent and 5-cent stamps.**

> **Base cases:** $`8 = 3 + 5`$, $`9 = 3 + 3 + 3`$ and $`10 = 5 + 5`$.
>
> **Step:** let $`n \ge 11`$, and suppose that all the amounts from 8 to $`n - 1`$ work. Then $`n - 3`$ is one of them. Pay it, and add a 3-cent stamp. ∎

You look back three steps, so you need three base cases.

Another one: **every whole number from 2 on is a product of primes.** If $`n`$ is prime, you're done. If not, then $`n = ab`$ with two smaller numbers. Both are products of primes, because we suppose it for all smaller numbers. So $`n`$ is one, too. Here, "the one before" would be of no use.

## All horses have the same color

Here's a "proof" of nonsense.

> **Base case:** one horse has the same color as itself.
>
> **Induction step:** suppose that any $`n`$ horses have the same color. Take $`n + 1`$ horses in a row. The first $`n`$ have the same color, and the last $`n`$ have the same color. Both groups share the horses in the middle, so all of them have the same color.

Where's the mistake? The base case is fine. The step is fine for 3 horses, for 4 and for 1000. But from 1 to 2, the groups are "the first horse" and "the second horse", and **there's nobody in the middle**. The first domino falls and doesn't reach the second one.

> [!PITFALL]
> Test the step with the smallest number. That's where false proofs break.

> [!TIP]
> `forall(2^n > n^2, n, 5, 100)` ([try it](/math#forall%282%5En%20%3E%20n%5E2%2C%20n%2C%205%2C%20100%29)) checks a claim before you prove it. For the stamps, `forall(exists(exists(3x + 5y = n, x, 0, 9), y, 0, 5), n, 8, 27)` ([try it](/math#forall%28exists%28exists%283x%20%2B%205y%20%3D%20n%2C%20x%2C%200%2C%209%29%2C%20y%2C%200%2C%205%29%2C%20n%2C%208%2C%2027%29)) tries all the ways to pay.

## Practice

1. $`3^n > 10n`$ is right from some number on. Which one is the smallest base case?
2. How many L-tiles do you need for a board of 8 × 8 with one square missing?
3. What's the largest amount that you can't pay with 3-cent and 5-cent stamps?
4. How can you pay 23 cents?

You have 4-cent and 5-cent stamps, and every amount from 12 on works.

5. How far do you look back in the step?
6. How many base cases do you need?

And in general:

7. $`a_1 = 2`$, and each number is 3 times the one before, less 2. What's $`a_4`$?
8. For which $`n`$ does the step in the horse proof fail?
9. You break a bar of chocolate with 24 pieces, always one part along a line. How many breaks until all the pieces are single?

:::solution Answers
1. $`4`$, because $`81 > 40`$, but $`27 < 30`$.
2. $`21`$, from $`\frac{64 - 1}{3}`$.
3. $`7`$
4. $`5 + 5 + 5 + 5 + 3 = 23`$, for example.
5. $`4`$ steps: add a 4-cent stamp to $`n - 4`$.
6. $`4`$: 12, 13, 14 and 15.
7. $`28`$, from 2, 4, 10 and 28.
8. $`n = 1`$, the step from one horse to two.
9. $`23`$. Each break makes one part more, and you go from 1 to 24.
:::

## Self-check

> [!CHECK]
> - What may you suppose in a strong induction?
> - Why did the stamps need three base cases?
> - Where exactly does the horse proof break?

## Checkpoint

The chocolate had a secret: it doesn't matter how you break it. The last lesson of this unit is about things that never change: [DM15](/tracks/discrete-math/dm15-what-never-changes).
