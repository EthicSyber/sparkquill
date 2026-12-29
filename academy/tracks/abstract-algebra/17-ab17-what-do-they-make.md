---
title: "AB17: What do they make?"
group: "Unit 2: Inside a group"
summary: Pick a few members and see what you can build. That's the smallest subgroup with all of them in it.
---
## What you'll learn

- how to build a subgroup from a few members
- why some members make the whole group
- what a set of generators is good for

## Start with one

You know this from [AB13](/tracks/abstract-algebra/ab13-one-makes-them-all). One member $`a`$ makes $`a, a^2, a^3`$ and so on, until it's home. All of these powers together are a subgroup, written $`\langle a \rangle`$. It has as many members as the order of $`a`$.

In $`Z_{12}`$, "power" means "again and again plus": $`\langle 3 \rangle = \{0, 3, 6, 9\}`$.

## Take two

Now start with 8 and 6 in $`Z_{12}`$. What can you reach?

1. You have 6 and 8, and 0 for free.
2. Put any two of them together: $`6 + 8 = 14`$ is 2, and $`8 + 8 = 16`$ is 4. New: 2 and 4.
3. Again: $`8 + 2 = 10`$. New: 10.
4. Again: nothing new. Done.

You've made $`\{0, 2, 4, 6, 8, 10\}`$, all the even numbers.

> [!NOTE]
> $`\langle a, b \rangle`$ is everything that you can make from $`a`$ and $`b`$ in any order and as often as you like. It's the **smallest subgroup** with $`a`$ and $`b`$ in it. You say that $`a`$ and $`b`$ **generate** it.

On a clock, there's a shortcut. 8 and 6 have the greatest common divisor 2, and you can mix 2 from them: $`8 - 6 = 2`$. So two numbers make the same as one number: the greatest common divisor of both and the size of the clock.

```math
\langle 8, 6 \rangle = \langle \gcd(8, 6, 12) \rangle = \langle 2 \rangle
```

You did the same with two jugs of water in [DM68](/tracks/discrete-math/dm68-two-jugs-of-water).

## Two are often enough

Large groups often have tiny sets of generators:

| Group | Members | Made by |
|---|---|---|
| $`D_n`$ | $`2n`$ | $`t`$ and $`f`$ |
| $`S_n`$ | $`n!`$ | all swaps of two |
| $`S_n`$ | $`n!`$ | only the swaps of neighbors: $`(1 2), (2 3), \ldots`$ |
| $`S_n`$ | $`n!`$ | one swap and one large loop: $`(1 2)`$ and $`(1 2 \ldots n)`$ |

The third row is how you sort a shelf if you can only swap two books next to each other. The last row is stranger: with a row of 52 cards, "swap the top two" and "put the top card at the bottom" are enough to reach **every** order of the deck.

> Why does one swap and one loop work for $`S_4`$? Do the loop, then the swap, then the loop backward. That swaps two other neighbors. So you can get every swap of neighbors, and those make everything. ∎

That's also how puzzles work. Rubik's cube has only six moves, one for each face, and they make a group with more than $`4 \cdot 10^{19}`$ members. In the next unit, you'll count them.

> [!PITFALL]
> In a group where the order matters, it isn't enough to take $`a^i b^j`$. Products such as $`abab`$ can be new.

> [!TIP]
> `makes(Z_12, {8, 6})` ([try it](/math#makes%28Z_12%2C%20%7B8%2C%206%7D%29)) builds the subgroup step by step. In $`S_n`$, write a loop with commas: `makes(S_4, {(1, 2), (1, 2, 3, 4)})` ([try it](/math#makes%28S_4%2C%20%7B%281%2C%202%29%2C%20%281%2C%202%2C%203%2C%204%29%7D%29)).

## Practice

How many members does it have?

1. $`\langle 3 \rangle`$ in $`Z_{12}`$
2. $`\langle 10 \rangle`$ in $`Z_{15}`$
3. $`\langle 4, 6 \rangle`$ in $`Z_{12}`$
4. $`\langle 6, 9 \rangle`$ in $`Z_{30}`$
5. $`\langle t^2, f \rangle`$ in $`D_4`$
6. $`\langle t, f \rangle`$ in $`D_5`$
7. $`\langle 2 \rangle`$ in $`U_7`$
8. $`\langle f, tf \rangle`$ in $`D_4`$
9. $`\langle (1 2 3) \rangle`$ in $`S_3`$

:::solution Answers
1. $`4`$: 0, 3, 6 and 9.
2. $`3`$. $`10`$ is the same as $`\gcd(10, 15) = 5`$: 0, 5 and 10.
3. $`6`$. They make 2.
4. $`10`$. They make 3, and $`\frac{30}{3} = 10`$.
5. $`4`$: $`e, t^2, f, t^2 f`$.
6. $`10`$. That's the whole group.
7. $`3`$: 2, 4 and 1.
8. $`8`$. $`tf`$ after $`f`$ is $`tff = t`$, and $`t`$ and $`f`$ make everything.
9. $`3`$: the loop, the loop done twice, and $`e`$.
:::

## Self-check

> [!CHECK]
> - What does $`\langle a, b \rangle`$ mean?
> - What do two numbers make on a clock?
> - Which two permutations make all of $`S_n`$?
