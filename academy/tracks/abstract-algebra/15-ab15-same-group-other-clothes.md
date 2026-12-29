---
title: "AB15: Same group, other clothes"
group: "Unit 1: Symmetry and groups"
summary: Two groups can look completely different and still be the same. Here's how to tell.
---
## What you'll learn

- when two groups are the same
- how to show that two groups are different
- a list of all commutative groups

## Only the names

Compare three groups with 4 members:

- the four turns of a square: $`e, q, q^2, q^3`$
- the clock with 4 numbers: 0, 1, 2, 3
- $`U_5`$, in the order 1, 2, 4, 3

Write down their tables. If you replace each name in one table by its partner in another one, you get exactly the other table. The moves, the hours and the numbers are only different clothes. Underneath, it's the same group.

> [!NOTE]
> Two groups are **isomorphic** if you can pair up their members so that products go with products: if $`a`$ goes with $`x`$ and $`b`$ goes with $`y`$, then $`ab`$ goes with $`xy`$. You write $`G \cong H`$.

For somebody who only looks at the structure, isomorphic groups are the same. That's why it pays to know a group well: you know all its copies.

Another pair: $`D_3`$ and $`S_3`$. Each move of the triangle is a permutation of its corners, and all 6 permutations come up. So $`D_3 \cong S_3`$.

## Show that they're different

If you find a partner for everybody, two groups are the same. But how do you show that there's no way at all to pair them up? Look for something that names can't change:

1. **The number of members.** 6 and 8 never fit together.
2. **Does the order matter?** $`S_3`$ and $`Z_6`$ both have 6 members, but only one is commutative.
3. **The orders of the members.** $`Z_4`$ has two members with the order 4, and $`Z_2 \times Z_2`$ has none.

One difference is enough.

> [!PITFALL]
> If you don't find a difference, that doesn't prove that they're the same. Then you have to pair up the members and check.

## The whole list

Of all commutative groups with finitely many members, we know every single one:

> [!NOTE]
> Every finite commutative group is a row of clocks side by side, and the number of members of each clock is a power of a prime. There's only one way to do it, apart from the order.

The proof is long, but using it is easy. How many commutative groups with 8 members are there? $`8 = 2^3`$, and you can split the 3 into a sum in three ways: 3, 2 + 1 and 1 + 1 + 1. So there are three groups:

```math
Z_8 \qquad Z_4 \times Z_2 \qquad Z_2 \times Z_2 \times Z_2
```

For 72, split each prime by itself. $`72 = 2^3 \cdot 3^2`$ gives 3 ways for the 2 and 2 ways for the 3, so $`3 \cdot 2 = 6`$ groups.

And to compare two rows of clocks, cut them into powers of primes. $`Z_4 \times Z_6`$ is $`Z_4 \times Z_2 \times Z_3`$, and $`Z_2 \times Z_{12}`$ is $`Z_2 \times Z_4 \times Z_3`$. The same pieces, so the same group.

For groups that aren't commutative, the list is a lot wilder. With 1024 members, there are more than 49 billion of them.

> [!TIP]
> `samegroup([4, 6], [2, 12])` ([try it](/math#samegroup%28%5B4%2C%206%5D%2C%20%5B2%2C%2012%5D%29)) compares two rows of clocks, and `abelian(72)` ([try it](/math#abelian%2872%29)) lists all the groups with 72 members.

## Practice

Is it the same group?

1. $`Z_4`$ and $`Z_2 \times Z_2`$
2. $`Z_{10}`$ and $`Z_2 \times Z_5`$
3. $`Z_{24}`$ and $`S_4`$
4. $`U_8`$ and $`U_{12}`$
5. $`U_5`$ and $`U_8`$
6. $`Z_6 \times Z_{10}`$ and $`Z_2 \times Z_{30}`$

How many commutative groups are there?

7. With 9 members
8. With 30 members
9. With 16 members

:::solution Answers
1. No. $`Z_4`$ has members with the order 4, and the other one doesn't.
2. Yes. 2 and 5 share no factor.
3. No. In $`S_4`$, the order matters.
4. Yes. Both have 4 members, and everybody undoes themselves. That's the group of the rectangle.
5. No. 2 has the order 4 in $`U_5`$, and in $`U_8`$, no order is larger than 2.
6. Yes. Both have the pieces 2, 2, 3 and 5.
7. $`2`$: $`Z_9`$ and $`Z_3 \times Z_3`$.
8. $`1`$. $`30 = 2 \cdot 3 \cdot 5`$, and there's nothing to split.
9. $`5`$. You can split 4 into 4, 3 + 1, 2 + 2, 2 + 1 + 1 and 1 + 1 + 1 + 1.
:::

## Self-check

> [!CHECK]
> - When are two groups isomorphic?
> - Which three things can show that they aren't?
> - How do you find all commutative groups with $`n`$ members?

## Checkpoint

You started with a triangle made of cardboard, and now you can tell apart things that look the same and recognize things that look different. The next unit looks inside a group: which smaller groups are in there, and why their size is never an accident.
