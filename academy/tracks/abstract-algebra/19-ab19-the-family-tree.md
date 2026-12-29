---
title: "AB19: The family tree"
group: "Unit 2: Inside a group"
summary: Draw every subgroup of a group, from the smallest to the largest. The picture shows how the group is built.
---
## What you'll learn

- how to draw all subgroups of a group
- a new group with 8 members
- how two groups of the same size can look very different inside

## The square's tree

Here are all ten subgroups of $`D_4`$. A line leads from a subgroup up to the next larger one that contains it:

```graph
alt: The ten subgroups of the square's moves. At the top are all 8 moves. Below are three subgroups with 4 members, then five with 2 members, and e at the bottom. The turns only contain the half turn, and each of the other two contains the half turn and two flips.
title: All subgroups of the square
grid: none
x: -5..5
y: -3.6..3.6
segment (0, -2.72) (-4, -1.28)
segment (0, -2.72) (-2, -1.28)
segment (0, -2.72) (0, -1.28)
segment (0, -2.72) (2, -1.28)
segment (0, -2.72) (4, -1.28)
segment (-4, -0.72) (-3, 0.72)
segment (-2, -0.72) (-3, 0.72)
segment (0, -0.72) (-3, 0.72)
segment (0, -0.72) (0, 0.72)
segment (0, -0.72) (3, 0.72)
segment (2, -0.72) (3, 0.72)
segment (4, -0.72) (3, 0.72)
segment (-3, 1.28) (0, 2.72)
segment (0, 1.28) (0, 2.72)
segment (3, 1.28) (0, 2.72)
text (0, 3) "all 8"
text (-3, 1) "e, t², f, t²f"
text (0, 1) "e, t, t², t³"
text (3, 1) "e, t², tf, t³f"
text (-4, -1) "e, f"
text (-2, -1) "e, t²f"
text (0, -1) "e, t²"
text (2, -1) "e, tf"
text (4, -1) "e, t³f"
text (0, -3) "e"
```

You can read a lot from it:

- **Symmetries of simpler shapes.** The moves of a rectangle are $`e, t^2, f`$ and $`t^2 f`$. A kite only has $`e`$ and one flip. Less symmetry means further down.
- **The half turn is special.** All three subgroups with 4 members contain it. The other four subgroups with 2 members aren't in more than one of them.
- **No subgroup has 3, 5, 6 or 7 members.** That's no accident, as you'll see in [AB21](/tracks/abstract-algebra/ab21-the-size-must-fit).

How do you find them all? First take each member alone: $`\langle a \rangle`$ for every $`a`$. Then join them in pairs, and go on until nothing new comes up.

## Numbers with three square roots of -1

There's another group with 8 members where the order matters. In 1843, William Hamilton looked for numbers in space, and found a rule for three new units while walking over a bridge in Dublin. He cut it into the stone:

```math
i^2 = j^2 = k^2 = ijk = -1
```

From that, everything follows: $`ij = k`$, but $`ji = -k`$. And $`jk = i`$ and $`ki = j`$, the same way round. The eight numbers $`1, -1, i, -i, j, -j, k, -k`$ are a group, the **quaternion group** $`Q_8`$.

With quaternions, phones, planes and games calculate how things turn in space, without getting stuck.

## Same size, other inside

Count the members by their order:

| Group | Order 1 | Order 2 | Order 4 |
|---|---|---|---|
| $`D_4`$ | 1 | 5 | 2 |
| $`Q_8`$ | 1 | 1 | 6 |

In $`Q_8`$, only $`-1`$ undoes itself. So $`Q_8`$ has a single subgroup with 2 members, $`\{1, -1\}`$, and three with 4 members: $`\langle i \rangle`$, $`\langle j \rangle`$ and $`\langle k \rangle`$. Together with $`\{1\}`$ and the whole group, that's 6, not 10. The two groups can't be the same.

> [!PITFALL]
> The other direction isn't sure: two different groups can have trees that look the same. $`Z_4`$ and $`Z_9`$ both have three subgroups in a row.

> [!TIP]
> `subgroups(D_4)` ([try it](/math#subgroups%28D_4%29)) lists all ten, and `members(Q_8)` ([try it](/math#members%28Q_8%29)) shows the orders in $`Q_8`$.

## Practice

How many subgroups does it have?

1. $`S_3`$
2. $`Q_8`$
3. $`D_5`$
4. $`Z_2 \times Z_2`$
5. $`Z_2 \times Z_2 \times Z_2`$

And now:

6. How many subgroups of $`D_4`$ have 2 members?
7. How many subgroups of $`Q_8`$ have 2 members?
8. How many members do $`\{e, t^2, f, t^2 f\}`$ and $`\{e, t^2, tf, t^3 f\}`$ share?
9. How many members does the smallest subgroup of $`D_4`$ have that contains $`f`$ and $`t^2 f`$?

:::solution Answers
1. $`6`$: $`\{e\}`$, three with a flip, the turns, and everything.
2. $`6`$: with 1, 2, 4, 4, 4 and 8 members.
3. $`8`$: $`\{e\}`$, five with a flip, the turns, and everything.
4. $`5`$: $`\{e\}`$, three with 2 members, and everything.
5. $`16`$. Seven have 2 members, seven have 4, and there are the smallest and the largest one.
6. $`5`$: one for the half turn, and one for each flip.
7. $`1`$, and that's $`\{1, -1\}`$.
8. $`2`$: $`e`$ and the half turn.
9. $`4`$. $`f`$ and $`t^2 f`$ make $`t^2`$, and then nothing new.
:::

## Self-check

> [!CHECK]
> - How do you find every subgroup of a small group?
> - What's $`ij`$ and what's $`ji`$ for quaternions?
> - How do you see that $`D_4`$ and $`Q_8`$ are different?
