---
title: "AB26: Left and right agree"
group: "Unit 2: Inside a group"
summary: For some subgroups, it doesn't matter from which side you shift them. Those are the ones that you can calculate with.
---
## What you'll learn

- what a normal subgroup is
- three ways to recognize one
- why half of a group is always normal

## Two ways to cut

In [AB20](/tracks/abstract-algebra/ab20-shift-it-along), $`H = \{e, f\}`$ had different cosets from the left and from the right. Now take the turns $`R = \{e, t, t^2, t^3\}`$. From both sides, there are two tiles: the turns and the flips. So $`aR = Ra`$ for every $`a`$.

> [!NOTE]
> A subgroup $`N`$ is **normal** if $`aN = Na`$ for every $`a`$ in the group.

That doesn't mean that $`an = na`$. The members may change places among themselves: $`ft = t^3 f`$. The turn that comes out is another one, but it's still a turn.

Take $`aN = Na`$, and put $`a^{-1}`$ behind it. You get $`aNa^{-1} = N`$. So there's a second way to say it: **a normal subgroup looks the same from everywhere**.

## How to recognize one

1. **Conjugates stay inside.** For every $`n`$ in $`N`$ and every $`x`$ in the group, $`xnx^{-1}`$ is in $`N`$. In other words, $`N`$ is made of whole classes from [AB25](/tracks/abstract-algebra/ab25-sort-them-into-classes).
2. **It has half of the members.** Then there's only one other coset, the rest, from the left and from the right. So $`A_n`$ is normal in $`S_n`$, and the turns are normal in $`D_n`$.
3. **The group is commutative.** Then every subgroup is normal.

And one conjugate that leads out shows that it's **not** normal: $`tft^{-1} = t^2 f`$ isn't in $`\{e, f\}`$.

## Whole classes only

With the classes of $`S_4`$, you can find all its normal subgroups without trying anything. The sizes are 1, 6, 3, 8 and 6. You need the 1, and the sum has to divide 24:

- 1: just $`e`$
- $`1 + 3 = 4`$: $`e`$ and the double swaps
- $`1 + 3 + 8 = 12`$: that's $`A_4`$
- 24: everything

Other sums, such as $`1 + 6 = 7`$ or $`1 + 8 = 9`$, don't divide 24. So there are at most four, and all four are there.

> [!PITFALL]
> "Normal" depends on the group around it. $`\{e, (1 2)(3 4)\}`$ is normal in $`\{e, (1 2)(3 4), (1 3)(2 4), (1 4)(2 3)\}`$, and this one is normal in $`S_4`$. But the small one isn't normal in $`S_4`$.

> [!TIP]
> `isnormal(D_4, {e, f})` ([try it](/math#isnormal%28D_4%2C%20%7Be%2C%20f%7D%29)) shows a way out if there's one, and `subgroups(S_4)` ([try it](/math#subgroups%28S_4%29)) marks the normal ones.

## Practice

Is it normal?

1. The turns in $`D_5`$
2. $`\{e, f\}`$ in $`D_4`$
3. $`\{e, t^2\}`$ in $`D_4`$
4. $`A_5`$ in $`S_5`$
5. $`\{e, (1 2)\}`$ in $`S_3`$
6. $`\{1, -1\}`$ in $`Q_8`$

How many normal subgroups does it have?

7. $`S_3`$
8. $`D_4`$
9. $`Z_{12}`$

:::solution Answers
1. Yes. They're half of the group.
2. No. $`tft^{-1} = t^2 f`$ is outside.
3. Yes. The half turn commutes with everything.
4. Yes. It's half of the group.
5. No. $`(1 3)(1 2)(1 3) = (2 3)`$ is outside.
6. Yes. $`-1`$ commutes with everything.
7. $`3`$: $`\{e\}`$, the turns, and everything.
8. $`6`$: $`\{e\}`$, $`\{e, t^2\}`$, the three with 4 members, and everything.
9. $`6`$. The group is commutative, so all its subgroups are normal.
:::

## Self-check

> [!CHECK]
> - What does $`aN = Na`$ say, and what doesn't it say?
> - Why is half of a group always normal?
> - How do classes help you to find normal subgroups?
