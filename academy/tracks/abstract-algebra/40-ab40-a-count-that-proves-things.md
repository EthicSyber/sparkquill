---
title: "AB40: A count that proves things"
group: "Unit 3: Groups at work"
summary: Let a clock turn rows of members, and count what stays. Out comes a theorem that you've used on trust until now.
---
## What you'll learn

- a trick for groups whose size is a power of a prime
- the proof of Cauchy's theorem
- how much a count can prove

## Orbits of one or many

Let the clock $`Z_p`$ act on some things, with a prime $`p`$. The size of an orbit divides $`p`$. So there are only two kinds of orbits: with 1 thing, or with $`p`$ things.

Take away the large orbits. You take away a multiple of $`p`$. What's left are the things that never move.

> [!NOTE]
> If $`Z_p`$ acts on $`N`$ things, then the number of things that stay leaves the same rest as $`N`$, divided by $`p`$.

It works for any group with $`p^k`$ members, too: all orbits with more than one thing have a multiple of $`p`$.

**An example.** $`Z_5`$ acts on 23 things. How many stay? 3, 8, 13, 18 or 23, and never 0. At least three things stay, whatever the clock does.

## Cauchy's theorem

In [AB23](/tracks/abstract-algebra/ab23-sizes-that-are-missing), you got this one without a proof: if a prime $`p`$ divides the size of a group, there's a member with the order $`p`$. Here's the proof. It's from James McKay, from 1959, and it fits on a card.

> Look at all rows $`(a_1, a_2, \dots, a_p)`$ of $`p`$ members with the product $`e`$. You can choose the first $`p - 1`$ freely, and then the last one is fixed, because it has to undo the rest. So there are $`|G|^{p-1}`$ rows. That's a multiple of $`p`$.
>
> Now turn a row: put the first member at the end. Is the product still $`e`$? From $`a_1 \cdot (a_2 \cdots a_p) = e`$ follows that $`a_2 \cdots a_p`$ undoes $`a_1`$, so $`(a_2 \cdots a_p) \cdot a_1 = e`$, too. So the clock $`Z_p`$ acts on these rows.
>
> Which rows stay? The ones with the same member everywhere: $`(a, a, \dots, a)`$ with $`a^p = e`$. Their number leaves the same rest as $`|G|^{p-1}`$, so it's a multiple of $`p`$. But it isn't 0, because $`(e, e, \dots, e)`$ is one of them. So there are at least $`p - 1`$ more. Each of them has an $`a`$ with $`a^p = e`$ that isn't $`e`$, and its order is $`p`$. ∎

The group is a stranger. You know nothing about it but its size. And still, you've found something inside it, only by counting.

## Watch it work

Take $`S_3`$ and $`p = 3`$. There are $`6^2 = 36`$ rows of three with the product $`e`$. The ones that stay have $`a^3 = e`$: that's $`e`$ and the two loops of 3. So 3 rows stay, and 33 rows make 11 orbits of 3.

Take $`S_3`$ and $`p = 2`$. There are 6 rows $`(a, a^{-1})`$. The ones that stay have $`a^2 = e`$: $`e`$ and three swaps. So 4 rows stay, and 2 rows make one orbit.

## One more

You've met another proof of this kind in [AB25](/tracks/abstract-algebra/ab25-sort-them-into-classes): a group with $`p^k`$ members has a center with more than $`e`$. The group acts on itself, the things that stay are the center, and their number is a multiple of $`p`$.

> [!PITFALL]
> The rest is the same, but the number isn't. If 10 things are there and $`p = 5`$, it's possible that 0, 5 or all 10 stay.

> [!TIP]
> `members(S_4)` ([try it](/math#members%28S_4%29)) shows the orders. Its size is $`24 = 2^3 \cdot 3`$, so there have to be members with the orders 2 and 3.

## Practice

$`Z_p`$ acts on $`N`$ things. What's the smallest number of things that can stay?

1. $`p = 5`$ and $`N = 23`$
2. $`p = 7`$ and $`N = 100`$
3. $`p = 3`$ and $`N = 12`$

And now:

4. How many rows $`(a, b, c)`$ of members of $`Z_7`$ have the sum 0?
5. How many of them stay when you turn them?
6. A group has 10 members. How many rows of 5 members have the product $`e`$?
7. How many members $`a`$ of $`S_4`$ have $`a^2 = e`$?
8. How many members $`a`$ of $`S_4`$ have $`a^3 = e`$?
9. A group has 30 members. For how many primes does Cauchy's theorem promise a member with that order?

:::solution Answers
1. $`3`$. $`23 = 4 \cdot 5 + 3`$.
2. $`2`$. $`100 = 14 \cdot 7 + 2`$.
3. $`0`$. 12 is a multiple of 3, so maybe everything moves.
4. $`49`$. Two are free: $`7^2 = 49`$.
5. $`1`$. $`3a = 0`$ is only true for 0.
6. $`10000`$. $`10^4 = 10000`$.
7. $`10`$. $`e`$, 6 swaps, and 3 double swaps. It's even, as it has to be.
8. $`9`$. $`e`$ and 8 loops of 3. It's a multiple of 3.
9. $`3`$. For 2, 3 and 5.
:::

## Self-check

> [!CHECK]
> - Which sizes can an orbit of $`Z_p`$ have?
> - Why does the product stay $`e`$ when you turn a row?
> - Which rows stay, and why is there more than one?
