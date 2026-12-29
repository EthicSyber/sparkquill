---
title: "AB5: Home again"
group: "Unit 1: Symmetry and groups"
summary: Repeat a permutation often enough, and everything is back. The loops tell you when.
---
## What you'll learn

- what the order of a permutation is
- how to read it off the loops
- how to do a permutation a hundred times in your head

## Again and again

A loop of 3 is home after 3 times. (1 2 3) takes 1 to 2, to 3, and back to 1. The same is true for 2 and 3.

Now take (1 2 3)(4 5). The first loop is home after 3, 6, 9 times and so on. The second one is home after 2, 4, 6. Both are home **together** for the first time after 6.

> [!NOTE]
> The **order** of a permutation is how often you do it until everything is back for the first time. It's the least common multiple of the lengths of its loops.

| Loops | Lengths | Order |
|---|---|---|
| (1 2) | 2 | 2 |
| (1 2)(3 4) | 2 and 2 | 2 |
| (1 2 3)(4 5) | 3 and 2 | 6 |
| (1 2 3 4)(5 6 7 8 9 10) | 4 and 6 | 12 |

## A hundred times

What's (1 2 3 4 5) done 100 times? After every 5 times, it's home. 100 is a multiple of 5, so nothing has changed. And 102 times is the same as twice: each number goes 2 places on.

> [!NOTE]
> Only the **rest** counts, divided by the length of the loop.

For (1 2 3)(4 5) done 100 times, look at each loop alone. $`100 = 3 \cdot 33 + 1`$, so the first loop goes one place on. $`100 = 2 \cdot 50`$, so the second one is home. The result is (1 2 3).

## Eight perfect shuffles

A magician cuts a deck of 52 cards exactly in half, and lets the halves fall into each other: one card from the left, one from the right, always in turn. The top card stays on top. It looks as if everything gets mixed up. But a perfect shuffle is a permutation, so it has an order. How large is it?

Count the places from 0 to 51. The card at place $`k`$ goes to place $`2k`$. If that's too far, take away 51. So after $`n`$ shuffles, it's at the rest of $`2^n k`$ divided by 51. Everything is home when $`2^n`$ leaves the rest 1:

```math
2^8 = 256 = 5 \cdot 51 + 1
```

**Eight** perfect shuffles, and the deck is as it was. Magicians train for years to do this.

And if the top card goes to the second place instead? Then you'd need 52. A small change in the rule, and a very different order.

## The largest order

How do you mix 5 things so that it takes as long as possible to come home? A loop of 5 takes 5 times. But a loop of 3 and one of 2 take 6. For 7 things, 4 and 3 give 12. Lengths that share no factor are the best.

> [!PITFALL]
> The order is the least common multiple, not the product. Loops with the lengths 4 and 6 are home after 12 times, and not only after 24.

> [!TIP]
> `home([2, 3, 1, 5, 4])` ([try it](/math#home%28%5B2%2C%203%2C%201%2C%205%2C%204%5D%29)) counts the times, `repeat([2, 3, 1, 5, 4], 100)` ([try it](/math#repeat%28%5B2%2C%203%2C%201%2C%205%2C%204%5D%2C%20100%29)) does it a hundred times, and `riffle(52)` ([try it](/math#riffle%2852%29)) shuffles the cards.

## Practice

What's the order?

1. (1 2 3 4 5 6)
2. (1 2)(3 4 5 6 7)
3. (1 2 3 4)(5 6)
4. `[2, 1, 4, 5, 3]`

And now:

5. What's (1 2 3) done 200 times? Write the loop.
6. What's (1 2 3 4) done twice? Write the loops.
7. What's the largest order for 5 things?
8. How many perfect shuffles bring 8 cards back? The top card stays on top, so look for a power of 2 that leaves the rest 1, divided by 7.
9. A permutation has the order 12. After how many **more** times is everything home if you've done it 100 times?

:::solution Answers
1. $`6`$
2. $`10`$
3. $`4`$, because 2 divides 4.
4. $`6`$. The loops are (1 2)(3 4 5).
5. (1 3 2). $`200 = 3 \cdot 66 + 2`$, so each number goes 2 places on.
6. (1 3)(2 4). From 1 to 3, from 3 to 1, and so on. The loop falls apart.
7. $`6`$, with a loop of 3 and one of 2.
8. $`3`$, because $`2^3 = 8 = 7 + 1`$.
9. $`8`$. The next multiple of 12 is 108.
:::

## Self-check

> [!CHECK]
> - What's the order of a permutation?
> - How do you find it from the loops?
> - Why do eight perfect shuffles change nothing?
