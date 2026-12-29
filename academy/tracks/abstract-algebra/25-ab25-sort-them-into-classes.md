---
title: "AB25: Sort them into classes"
group: "Unit 2: Inside a group"
summary: Put all conjugates in one box. The sizes of the boxes obey a rule, and that alone proves something about groups.
---
## What you'll learn

- how conjugates cut a group into classes
- what the center of a group is
- how counting the boxes proves a theorem

## Boxes

"Is a conjugate of" is an equivalence: everybody is one of itself, it works in both directions, and in a chain. So the group falls apart into **conjugacy classes**. For the square:

| Class | What it is |
|---|---|
| $`\{e\}`$ | nothing |
| $`\{t^2\}`$ | the half turn |
| $`\{t, t^3\}`$ | the quarter turns |
| $`\{f, t^2 f\}`$ | flips over the middles of sides |
| $`\{tf, t^3 f\}`$ | flips over the diagonals |

The classes are exactly what you'd call "kinds of moves". And the sizes add up:

```math
8 = 1 + 1 + 2 + 2 + 2
```

## Who's alone?

A member is alone in its class if $`xax^{-1} = a`$ for every $`x`$. That means $`xa = ax`$: it commutes with everybody.

> [!NOTE]
> The **center** of a group is the set of all members that commute with every other one. It's a subgroup, written $`Z(G)`$.

For the square, the center is $`\{e, t^2\}`$. It doesn't matter whether you do a half turn before or after a flip. For the triangle, it's just $`\{e\}`$. For a commutative group, it's everything.

## How large is a class?

Take a member $`a`$, and collect everything that commutes with it. That's a subgroup $`C(a)`$. Two members $`x`$ and $`y`$ show you the same conjugate of $`a`$ when they're in the same coset of $`C(a)`$. So there are as many conjugates as cosets:

> [!NOTE]
> The class of $`a`$ has $`\dfrac{|G|}{|C(a)|}`$ members. So the size of every class **divides** the size of the group.

For $`f`$ in $`D_4`$: it commutes with $`e`$, $`f`$, $`t^2`$ and $`t^2 f`$. So its class has $`\frac{8}{4} = 2`$ members.

## Counting proves something

Here's a group that you know nothing about, except that it has $`9 = 3^2`$ members. Is there somebody besides $`e`$ who commutes with everybody?

> All classes have 1, 3 or 9 members, and together they make 9. The class of $`e`$ has 1. If every other class had 3 or 9 members, the sum would be 1 plus a multiple of 3. That's never 9. So there must be more classes with 1 member. ∎

> [!NOTE]
> If the number of members is a power of a prime, then the center is larger than $`\{e\}`$.

You've proved something about millions of groups, only by counting boxes.

> [!PITFALL]
> Classes aren't cosets. Cosets of one subgroup all have the same size, classes usually don't. And except for $`\{e\}`$, a class is never a subgroup, because $`e`$ isn't in it.

> [!TIP]
> `center(D_4)` ([try it](/math#center%28D_4%29)) finds the center, `commutes(D_4, f)` ([try it](/math#commutes%28D_4%2C%20f%29)) what commutes with a member, and `conjugates(D_4)` ([try it](/math#conjugates%28D_4%29)) all classes.

## Practice

How many members does the center have?

1. $`D_4`$
2. $`S_3`$
3. $`D_6`$
4. $`Q_8`$

And now:

5. How many members of $`D_4`$ commute with $`f`$?
6. How many classes does $`Q_8`$ have?
7. A group has 20 members, and 4 of them commute with $`a`$. How many members does the class of $`a`$ have?
8. Can a group with 8 members have a class with 3 members?
9. A group has 6 members and classes with 1, 2 and 3 members. Is it commutative?

:::solution Answers
1. $`2`$: $`e`$ and the half turn.
2. $`1`$, only $`e`$.
3. $`2`$: $`e`$ and the half turn $`t^3`$.
4. $`2`$: 1 and $`-1`$.
5. $`4`$: $`e, t^2, f, t^2 f`$.
6. $`5`$: $`\{1\}`$, $`\{-1\}`$, $`\{i, -i\}`$, $`\{j, -j\}`$ and $`\{k, -k\}`$.
7. $`5`$, because $`\frac{20}{4} = 5`$.
8. No. 3 doesn't divide 8.
9. No. In a commutative group, every class has 1 member. This one is $`S_3`$.
:::

## Self-check

> [!CHECK]
> - What does a class with one member tell you?
> - How do you calculate the size of a class?
> - Why does a group with 9 members have a center with more than $`e`$?
