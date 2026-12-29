---
title: "AB20: Shift it along"
group: "Unit 2: Inside a group"
summary: Put one member in front of a whole subgroup. You get copies of it that fill the group like tiles.
---
## What you'll learn

- what a coset is
- why cosets never overlap
- when two members are in the same one

## Copies of a subgroup

Take $`H = \{0, 3, 6, 9\}`$ in $`Z_{12}`$, and add 1 to everything. Then add 2:

| Shift | Result |
|---|---|
| $`0 + H`$ | 0, 3, 6, 9 |
| $`1 + H`$ | 1, 4, 7, 10 |
| $`2 + H`$ | 2, 5, 8, 11 |

Add 3, and you're back at $`H`$. These three sets are the **cosets** of $`H`$. Each number of the clock is in exactly one of them.

> [!NOTE]
> For a subgroup $`H`$ and a member $`a`$, the **coset** $`aH`$ is the set of all $`ah`$ with $`h`$ in $`H`$. If you add, you write $`a + H`$.

## They never overlap

Two facts are true for every subgroup of every group:

1. **All cosets have the same size.** $`ah`$ and $`ak`$ can only be equal if $`h = k`$, because you can cancel $`a`$.
2. **Two cosets are equal, or they share nothing.**

> Why the second one? Suppose $`c`$ is in $`aH`$ and in $`bH`$. Then $`c = ah = bk`$. So $`a = bkh^{-1}`$, and everything in $`aH`$ is $`b`$ times something of $`H`$. So $`aH`$ is inside $`bH`$. The other way round works the same. ∎

And $`a`$ is always in $`aH`$, because $`e`$ is in $`H`$. So the cosets fill the group without gaps, like tiles.

When do $`a`$ and $`b`$ lie in the same tile? If you get from one to the other with a member of $`H`$:

```math
aH = bH \quad \text{when} \quad a^{-1} b \; \text{is in} \; H
```

For numbers, that's $`b - a`$. With $`H = 12\mathbb{Z}`$, the cosets are the hours: 5, 17 and 29 are in the same one. So "the same rest" from [DM26](/tracks/discrete-math/dm26-the-same-in-a-way) is one example of a coset.

## Left or right?

If the order matters, there are two kinds. Take $`H = \{e, f\}`$ in $`D_4`$, and put $`t`$ in front or behind:

- $`tH = \{t, tf\}`$
- $`Ht = \{t, ft\} = \{t, t^3 f\}`$

They're different! There are left cosets and right cosets. Both fill the group, but in different ways. In [AB26](/tracks/abstract-algebra/ab26-left-and-right-agree), you'll see when they agree.

You know cosets from drawings, too. A line through the origin is a subgroup of the plane, and its cosets are all the lines parallel to it.

> [!PITFALL]
> Most cosets aren't subgroups: $`1 + H`$ doesn't contain 0. Only $`H`$ itself is one.

> [!TIP]
> `cosets(S_3, {e, (1, 2)})` ([try it](/math#cosets%28S_3%2C%20%7Be%2C%20%281%2C%202%29%7D%29)) lists the left and the right cosets next to each other.

## Practice

1. How many cosets does $`\langle 4 \rangle`$ have in $`Z_{12}`$?
2. What's the smallest number in the coset of $`\langle 4 \rangle`$ in $`Z_{12}`$ that 7 is in?
3. What's the largest number in $`2 + \langle 5 \rangle`$ in $`Z_{15}`$?
4. How many members does each coset of $`\{e, f\}`$ in $`D_4`$ have?
5. How many cosets does $`A_4`$ have in $`S_4`$?
6. Are 5 and 17 in the same coset of $`6\mathbb{Z}`$?
7. Are 5 and 17 in the same coset of $`5\mathbb{Z}`$?

Take $`H = \{e, (1 2)\}`$ in $`S_3`$. Besides $`(1 3)`$, there's one more member. Write it as a loop, and start with 1.

8. in $`(1 3)H`$
9. in $`H(1 3)`$

:::solution Answers
1. $`4`$. It has 3 members, and $`\frac{12}{3} = 4`$.
2. $`3`$. The coset is 3, 7 and 11.
3. $`12`$. The coset is 2, 7 and 12.
4. $`2`$, as many as the subgroup.
5. $`2`$: the even ones and the odd ones.
6. Yes. $`17 - 5 = 12`$ is a multiple of 6.
7. No. 12 isn't a multiple of 5.
8. (1 2 3). First $`(1 2)`$, then $`(1 3)`$: 1 goes to 2, and 2 goes to 1 and on to 3.
9. (1 3 2). First $`(1 3)`$, then $`(1 2)`$: 1 goes to 3, and 3 goes to 1 and on to 2.
:::

## Self-check

> [!CHECK]
> - What's a coset?
> - Why can't two different cosets share a member?
> - When are $`a`$ and $`b`$ in the same coset?
