---
title: "AB31: From clock to clock"
group: "Unit 2: Inside a group"
summary: How many maps keep the rule between two clocks? And in how many ways does a group look like itself?
---
## What you'll learn

- how to count all maps between two clocks
- what an automorphism is
- how the automorphisms of a clock are a group that you know

## Where does 1 go?

How many homomorphisms go from $`Z_{12}`$ to $`Z_8`$? Everything is made of ones. So say where 1 goes, and the rest follows: if 1 goes to $`k`$, then $`x`$ goes to $`kx`$.

Can $`k`$ be anything? No. 12 is 0 on the first clock, so $`12k`$ has to be 0 on the second one. That works for $`k = 0, 2, 4`$ and $`6`$, and for nothing else.

> [!NOTE]
> From $`Z_m`$ to $`Z_n`$, there are exactly $`\gcd(m, n)`$ homomorphisms. 1 goes to a multiple of $`\dfrac{n}{\gcd(m, n)}`$.

For $`Z_5`$ and $`Z_7`$, that's 1: everything goes to 0. The two clocks have nothing to say to each other.

From $`Z_{12}`$ to $`Z_{12}`$, there are 12: $`x`$ goes to $`0x, 1x, 2x`$ and so on up to $`11x`$.

## A group that looks like itself

An isomorphism from a group to **itself** is called an **automorphism**. You rename the members, and the table is still right. It's a symmetry of the group!

For the clock with 12 numbers, $`kx`$ is one if $`k`$ reaches everything: for 1, 5, 7 and 11. Take 5:

| $`x`$ | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| $`5x`$ | 0 | 5 | 10 | 3 | 8 | 1 | 6 | 11 | 4 | 9 | 2 | 7 |

Musicians know this one: it turns the 12 half steps into the circle of fourths.

If you do $`5x`$ and then $`7x`$, that's $`35x = 11x`$. So the automorphisms are multiplied like the numbers of $`U_{12}`$:

> [!NOTE]
> The automorphisms of any group are a group themselves. For the clock $`Z_n`$, it's $`U_n`$, so there are $`\varphi(n)`$ of them.

The clock that adds has the clock that multiplies as its symmetries. In [AB12](/tracks/abstract-algebra/ab12-clocks-that-multiply), these were just two different groups.

## Symmetries from inside

If the order matters, there's a source of automorphisms in the group itself: look at it from another member. For a fixed $`x`$, send $`a`$ to $`xax^{-1}`$. That keeps the rule:

```math
xabx^{-1} = xax^{-1} \cdot xbx^{-1}
```

Those are the **inner** automorphisms. Members of the center do nothing here, so there are $`\frac{|G|}{|Z(G)|}`$ of them. For $`D_4`$, that's $`\frac{8}{2} = 4`$, but it has 8 automorphisms in all. One of the others swaps the two kinds of flips. No place at the table can do that.

> [!PITFALL]
> An automorphism keeps every order. So a member with the order 4 never goes to one with the order 2. But the orders alone aren't enough: you have to check the rule.

> [!TIP]
> `clockmaps(12, 8)` ([try it](/math#clockmaps%2812%2C%208%29)) lists the maps between two clocks, and `automorphisms(D_4)` ([try it](/math#automorphisms%28D_4%29)) all ways to rename a group.

## Practice

How many homomorphisms are there?

1. From $`Z_{12}`$ to $`Z_8`$
2. From $`Z_5`$ to $`Z_7`$
3. From $`Z_6`$ to $`Z_6`$

How many automorphisms does it have?

4. $`Z_8`$
5. $`Z_{10}`$
6. $`Z_7`$
7. $`Z_2 \times Z_2`$

And now:

8. How many homomorphisms from $`Z_{12}`$ to $`Z_4`$ reach everything?
9. You do $`5x`$ on the clock with 12 numbers again and again. After how many times is everything back?

:::solution Answers
1. $`4`$, the greatest common divisor.
2. $`1`$. Everything goes to 0.
3. $`6`$, one for each place where 1 can go.
4. $`4`$: $`x`$, $`3x`$, $`5x`$ and $`7x`$.
5. $`4`$: $`x`$, $`3x`$, $`7x`$ and $`9x`$.
6. $`6`$. Only $`0x`$ isn't one.
7. $`6`$. The three members besides $`e`$ can change places in any way.
8. $`2`$. 1 has to go to 1 or 3.
9. $`2`$, because $`5 \cdot 5 = 25 = 2 \cdot 12 + 1`$.
:::

## Self-check

> [!CHECK]
> - Where can 1 go in a map from $`Z_m`$ to $`Z_n`$?
> - What's an automorphism?
> - What are the automorphisms of a clock?

## Checkpoint

You can look inside a group now: find its subgroups, cut it into cosets, sort it into classes, and squeeze it into a smaller group. With one theorem, you know what a map forgets and what it keeps. The next unit puts all of this to work: necklaces, dice, wallpaper, and a cube with 43 quintillion positions.
