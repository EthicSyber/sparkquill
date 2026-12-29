---
title: "AB7: Even or odd"
group: "Unit 1: Symmetry and groups"
summary: You can swap things in many ways to the same result. But never once with an even and once with an odd number of swaps.
---
## What you'll learn

- how to make any permutation from swaps
- why a permutation is either even or odd
- how to see it from the loops

## Only two at a time

You want to sort a row of books, but you only have two hands. So you can only swap two books at a time. Is that enough for every order? Yes: swap the right book to the first place, then the right one to the second place, and so on.

How many swaps does a loop take? A loop of 4 needs 3 of them. Swap 1 with 2, then 1 with 3, then 1 with 4, and you've made (1 2 3 4). A loop is always one swap cheaper than it's long.

> [!NOTE]
> A loop of the length $`k`$ is made of $`k - 1`$ swaps.

So (1 2 3)(4 5) takes $`2 + 1 = 3`$ swaps.

## Never both

You could also do it in a more complicated way. Swap two books back and forth first, and you have 5 swaps instead of 3. With more detours, 7 or 9. But can you do it with 4?

> [!NOTE]
> A permutation can't be made with an even number of swaps **and** with an odd number. So each one is either **even** or **odd**.

> *Why?* Count the loops, also the ones with a single member. What does one more swap of $`a`$ and $`b`$ do?
>
> - If $`a`$ and $`b`$ are in **the same** loop, the loop falls apart into two. One loop more.
> - If they're in **different** loops, the two become one. One loop less.
>
> So each swap changes the number of loops by exactly 1, up or down. At the start, there are $`n`$ loops, because nothing has moved. After an even number of swaps, the number of loops has changed by an even number, and after an odd number of swaps by an odd one. But the number of loops is a fact about the permutation. It doesn't know how you made it. ∎

Look for such things when you want to show that something is impossible: something that every step changes in a way you can control.

## Calculate with even and odd

Put two permutations together, and the numbers of swaps add up:

| | even | odd |
|---|---|---|
| **even** | even | odd |
| **odd** | odd | even |

That's how even and odd numbers add. Often, people write $`+1`$ for even and $`-1`$ for odd, and call it the **sign**. Then the signs multiply. You've met them: they're the plus and minus signs in a determinant.

Among the $`n!`$ permutations, exactly half are even, if $`n`$ is at least 2. That's because swapping 1 and 2 at the end turns every even one into an odd one, and back. The even ones are called $`A_n`$, the **alternating group**. Put two of them together, and you stay among them.

> [!PITFALL]
> A loop with an **even** length is an **odd** permutation. (1 2) is one swap, and (1 2 3) is two.

> [!TIP]
> `swaps([2, 3, 4, 1])` ([try it](/math#swaps%28%5B2%2C%203%2C%204%2C%201%5D%29)) takes a permutation apart into swaps.

## Practice

How many swaps does it take at least?

1. (1 2 3 4 5 6)
2. (1 2 3)(4 5 6)
3. `[2, 1, 4, 3, 5]`

Even or odd?

4. (1 2 3 4)
5. (1 2 3 4)(5 6)
6. `[3, 1, 2]`
7. An odd permutation, done 7 times

And now:

8. How many of the permutations of 5 things are even?
9. You turn around a row of 5 books, so that the last one is the first. How many swaps does that take at least?

:::solution Answers
1. $`5`$
2. $`4`$, because $`2 + 2 = 4`$.
3. $`2`$. The loops are (1 2)(3 4).
4. Odd. It takes 3 swaps.
5. Even. $`3 + 1 = 4`$
6. Even. It's a loop of 3, so 2 swaps.
7. Odd. Seven odd numbers add up to an odd one.
8. $`60`$, half of $`5! = 120`$.
9. $`2`$. The loops are (1 5)(2 4), and the book in the middle stays.
:::

## Self-check

> [!CHECK]
> - How many swaps does a loop of $`k`$ take?
> - What does a swap do to the number of loops?
> - Is (1 2 3 4) even or odd?
