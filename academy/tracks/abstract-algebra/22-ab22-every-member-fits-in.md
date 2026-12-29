---
title: "AB22: Every member fits in"
group: "Unit 2: Inside a group"
summary: Lagrange has a whole family of children: orders, Fermat's little theorem, and groups with a prime number of members.
---
## What you'll learn

- why the order of a member divides the size of the group
- a proof of Fermat's theorem in one line
- all groups with a prime number of members

## Orders divide, too

In $`U_7`$, the orders were 1, 2, 3 and 6, and all of them divide 6. In [AB12](/tracks/abstract-algebra/ab12-clocks-that-multiply), that looked like magic. Now it's one line: the powers of $`a`$ are a subgroup $`\langle a \rangle`$, and it has as many members as the order of $`a`$. So Lagrange does the rest.

> [!NOTE]
> In a group with $`n`$ members, the order of every member divides $`n`$. So $`a^n = e`$ for **every** member $`a`$.

> The second part: if $`a`$ has the order $`k`$ and $`n = km`$, then $`a^n = (a^k)^m = e^m = e`$. ∎

## Fermat and Euler for free

Take the group $`U_p`$ for a prime $`p`$. It has $`p - 1`$ members, and doing nothing is 1. So for every $`a`$ that $`p`$ doesn't divide:

```math
a^{p-1} \equiv 1 \pmod{p}
```

That's Fermat's little theorem from [DM78](/tracks/discrete-math/dm78-fermats-little-theorem). There, you needed a necklace of an argument. And for $`U_n`$ with its $`\varphi(n)`$ members, you get Euler's theorem from [DM79](/tracks/discrete-math/dm79-strangers-to-n), the reason why RSA works:

```math
a^{\varphi(n)} \equiv 1 \pmod{n}
```

**An example.** What's the rest of $`3^{100}`$, divided by 7? $`3^6`$ leaves 1, and $`100 = 6 \cdot 16 + 4`$. So you only need $`3^4 = 81`$, and that leaves 4.

## A prime number of members

Let a group have 13 members, and take any $`a`$ except $`e`$. Its order divides 13, and it isn't 1. So it's 13, and $`a`$ makes the whole group.

> [!NOTE]
> If the number of members is a prime $`p`$, then the group is the clock $`Z_p`$. Every member except $`e`$ is a generator.

So there's exactly one group with 2, 3, 5, 7 or 101 members. Nobody has to look for others.

## An impossible group

In [AB10](/tracks/abstract-algebra/ab10-the-whole-table), you met a group where everybody undoes themselves, with 4 members. Is there one with 6? Suppose there is. Take two members $`a`$ and $`b`$ besides $`e`$. If everybody undoes themselves, then $`ab = (ab)^{-1} = b^{-1} a^{-1} = ba`$, so the order doesn't matter. Then $`\{e, a, b, ab\}`$ is a subgroup with 4 members. But 4 doesn't divide 6. So there's no such group.

> [!PITFALL]
> $`a^n = e`$ doesn't mean that $`a`$ has the order $`n`$. The order can be any divisor of $`n`$ that comes up.

> [!TIP]
> `members(U_7)` ([try it](/math#members%28U_7%29)) lists the orders, and `powmod(3, 100, 7)` ([try it](/math#powmod%283%2C%20100%2C%207%29)) finds a rest at once.

## Practice

1. How many different orders are possible in a group with 9 members?
2. $`a`$ is in a group with 12 members. Which exponent from 0 to 11 has the same effect as $`a^{40}`$?
3. What's the rest of $`3^{100}`$, divided by 7?
4. What's the rest of $`2^{50}`$, divided by 11?
5. What's the rest of $`7^{42}`$, divided by 20?
6. How many generators does a group with 13 members have?
7. How many different groups with 17 members are there?
8. $`a^{15} = e`$ and $`a^8 = e`$. What's the order of $`a`$?
9. Can a group with 10 members have a member with the order 4?

:::solution Answers
1. $`3`$: 1, 3 and 9.
2. $`4`$. $`40 = 12 \cdot 3 + 4`$, and $`a^{12} = e`$.
3. $`4`$. $`3^6`$ leaves 1, and $`3^4 = 81`$ leaves 4.
4. $`1`$. $`2^{10}`$ leaves 1, and $`50 = 10 \cdot 5`$.
5. $`9`$. $`\varphi(20) = 8`$ and $`42 = 8 \cdot 5 + 2`$, so it's $`7^2 = 49`$.
6. $`12`$, everybody except $`e`$.
7. $`1`$, the clock with 17 numbers.
8. $`1`$. The order divides 15 and 8, so $`a`$ is $`e`$.
9. No. 4 doesn't divide 10.
:::

## Self-check

> [!CHECK]
> - Why does the order of a member divide the size of the group?
> - How does Fermat's little theorem follow?
> - Which groups have a prime number of members?
