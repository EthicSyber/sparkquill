---
title: "AB32: Groups that do something"
group: "Unit 3: Groups at work"
summary: A group on paper is a table. At work, it moves things around: corners, colors, cards, cubes, and even its own members.
---
## What you'll learn

- what it means that a group acts on something
- why one group can have many jobs
- why every finite group is made of permutations

## One group, many jobs

The eight moves of the square move its four corners. But they move other things, too:

| The group $`D_4`$ moves | How many things | What the quarter turn does |
|---|---|---|
| the corners | 4 | a loop of 4 |
| the sides | 4 | a loop of 4 |
| the two diagonals | 2 | swaps them |
| the middle of the square | 1 | nothing |

The table of the group is always the same. Only the things are different.

> [!NOTE]
> A group **acts** on a set if each member $`g`$ moves the things $`x`$ of the set to things $`g \cdot x`$ of the set, with two rules:
>
> - $`e \cdot x = x`$
> - $`(ab) \cdot x = a \cdot (b \cdot x)`$

The second rule says: whether you multiply first, or do one move after the other, you end up in the same place. It follows that $`a^{-1}`$ brings back what $`a`$ moved. So each member of the group works as a permutation of the things.

In the words of [AB28](/tracks/abstract-algebra/ab28-maps-that-keep-the-rule), an action is a homomorphism from the group to the permutations of the things.

## Something can get lost

On the two diagonals, the half turn does nothing, though it isn't $`e`$. That's allowed. The members that move nothing at all are the kernel of the action. For the diagonals, these are $`e`$, $`t^2`$ and the two flips over the diagonals.

If only $`e`$ moves nothing, you can read the whole group from the moves. That's the case for the corners.

## A group moves itself

The best trick: let a group act on its own members. $`g`$ sends $`x`$ to $`gx`$. In [AB10](/tracks/abstract-algebra/ab10-the-whole-table), you saw that every row of the table has each member once. So $`g`$ is a permutation of the members, and only $`e`$ moves nothing.

> [!NOTE]
> **Cayley's theorem:** every group with $`n`$ members is the same as a subgroup of $`S_n`$.

So permutations aren't just one example of groups. Every finite group is one of them. On the clock with 4 numbers, "plus 1" becomes the loop $`(0\;1\;2\;3)`$, and "plus 2" becomes $`(0\;2)(1\;3)`$.

There's a second way to act on yourself: $`g`$ sends $`x`$ to $`gxg^{-1}`$. That's the conjugate from [AB24](/tracks/abstract-algebra/ab24-seen-from-elsewhere).

> [!PITFALL]
> "$`g`$ sends $`x`$ to $`xg`$" isn't an action if the order matters. First $`b`$, then $`a`$ would give $`xba`$, but $`(ab) \cdot x`$ is $`xab`$. The wrong side turns the order around.

> [!TIP]
> In the math tools, you say what moves with loops. `orbits({(1, 2, 3), (5, 6)})` ([try it](/math#orbits%28%7B%281%2C%202%2C%203%29%2C%20%285%2C%206%29%7D%29)) follows two moves, and `D_4` stands for the moves of the four corners.

## Practice

1. How many of the 8 moves of a square leave both diagonals where they are?
2. $`S_4`$ moves 4 things. How many things does Cayley's theorem use for $`S_4`$?
3. On $`Z_6`$, "plus 2" is a permutation of the 6 numbers. How many loops does it have?
4. And how many loops does "plus 1" have?
5. $`g`$ sends $`x`$ to $`gx`$, in a group with 10 members. How many things does $`g`$ leave in place if $`g`$ isn't $`e`$?

Is it an action of the clock $`Z_4`$ on the corners of a square?

6. $`k`$ turns the square by $`k`$ quarter turns.
7. $`k`$ turns the square by $`k`$ half turns.
8. Every $`k`$ does nothing.
9. $`k`$ turns the square by $`k + 1`$ quarter turns.

:::solution Answers
1. $`4`$. $`e`$, the half turn, and the flips over the two diagonals.
2. $`24`$. It moves the members, and $`4! = 24`$.
3. $`2`$. The even numbers and the odd ones.
4. $`1`$. It goes through all six.
5. $`0`$. From $`gx = x`$ follows $`g = e`$.
6. Yes. Turns add up, and 4 quarter turns are none.
7. Yes. Two half turns are none, and so are four.
8. Yes. It's a boring one, but both rules are true.
9. No. 0 is the $`e`$ of the clock, and it would turn the square.
:::

## Self-check

> [!CHECK]
> - Which two rules does an action need?
> - How can a member of a group do nothing at all?
> - What does Cayley's theorem say?
