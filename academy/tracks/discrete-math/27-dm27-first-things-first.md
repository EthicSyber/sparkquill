---
title: "DM27: First things first"
group: "Unit 2: Sets, functions and relations"
summary: In a partial order, some things come before others, and some can't be compared at all.
---
## What you'll learn

- what a partial order is
- how to draw it with as few lines as possible
- how to turn it into a to-do list

## Before and after

A relation that's reflexive, **antisymmetric** and transitive is called a **partial order**. The only difference to [DM26](/tracks/discrete-math/dm26-the-same-in-a-way) is one property: links never go both ways between two different members. So there's an up and a down.

You know $`\le`$ for numbers. There, you can compare any two: $`a \le b`$ or $`b \le a`$. An order like that is called **total**, and it looks like a line.

"Divides" is an order, too, but only a partial one. 2 divides 6, but neither does 4 divide 6 nor 6 divide 4. They're **not comparable**. The subsets of a set with $`\subseteq`$ are the same kind: $`\{1\}`$ and $`\{2\}`$ stand side by side.

## A picture with few lines

"Divides" on $`\{1, 2, 3, 4, 6, 12\}`$ has 18 pairs. Drawing all the arrows would be a mess. So leave out what everybody can work out:

- no loops, because each number divides itself
- no shortcuts: if there's a line from 1 to 2 and one from 2 to 4, you don't need the one from 1 to 4
- no arrow heads, because "larger" is always further up

What's left is called a **Hasse diagram**:

```graph
alt: Six dots. 1 is at the bottom, with lines up to 2 and 3. 2 has lines up to 4 and 6, and 3 has a line up to 6. 4 and 6 have lines up to 12 at the top.
title: Divides, without the shortcuts
grid: none
x: -3..3
y: -3..2.5
segment (-0.01, -2.39) (-1.19, -1.11)
segment (0.01, -2.39) (1.19, -1.11)
segment (-1.2, -1.08) (-1.2, 0.58)
segment (-1.18, -1.09) (1.18, 0.59)
segment (1.2, -1.08) (1.2, 0.58)
segment (-1.19, 0.61) (-0.01, 1.89)
segment (1.19, 0.61) (0.01, 1.89)
point (0, -2.4) "1"
point (-1.2, -1.1) "2"
point (1.2, -1.1) "3"
point (-1.2, 0.6) "4"
point (1.2, 0.6) "6"
point (0, 1.9) "12"
```

7 lines tell you all 18 pairs. $`a`$ divides $`b`$ exactly when you can walk from $`a`$ to $`b`$ and only go up.

You can read more from it. The **greatest** member is 12, because all the others are below it. The **least** is 1. And where the paths up from 4 and 6 first meet, there's 12, their least common multiple. Where the paths down first meet, there's 2, their greatest common divisor.

> [!PITFALL]
> **Maximal** and **greatest** are different. Maximal means that nothing is above it. Greatest means that everything is below it. On $`\{2, 3, 4, 6\}`$, both 4 and 6 are maximal, but there's no greatest member.

## A to-do list

Before you can put on your shoes, you need socks and trousers. Before the jacket, you need a shirt. Let's use letters: socks $`s`$, trousers $`t`$, shoes $`h`$, shirt $`r`$, jacket $`j`$.

```graph
alt: Five dots. Arrows go from s to h, from t to h and from r to j.
grid: none
x: -3..3
y: -1.6..1.6
vector (-2.35, 0.78) (-1.65, -0.78)
vector (-0.85, 0.78) (-1.55, -0.78)
vector (1.6, 0.77) (1.6, -0.77)
point (-2.4, 0.9) "s"
point (-0.8, 0.9) "t"
point (-1.6, -0.9) "h"
point (1.6, 0.9) "r"
point (1.6, -0.9) "j"
```

This tells you what has to come before what. But you can only do one thing at a time, so you need a line. A line that respects all the arrows is called a **topological order**. Here's how you get one:

1. Take something with no open arrow into it, and write it down.
2. Cross it out, with all the arrows that start there.
3. Repeat until nothing is left.

One result is $`s, t, h, r, j`$. Another one is $`r, j, t, s, h`$. Both are fine, because the order leaves some choices open.

It fails in only one case: if the arrows go in a **circle**. If $`a`$ has to come before $`b`$, $`b`$ before $`c`$ and $`c`$ before $`a`$, nobody can start.

Why does it always work without a circle?

> Suppose each member had an arrow into it. Start anywhere and walk backward along the arrows, again and again. The set is finite, so at some point you're at a member for the second time. That's a circle. So without a circle, there's always a member that's free. ∎

Computers do this all day. A spreadsheet uses it to decide which cell to calculate first, a package manager to install what other packages need, and a school to check whether its courses can be taken at all.

> [!TIP]
> `hasse(relate(mod(y, x) = 0, x, y, {1, 2, 3, 4, 6, 12}))` ([try it](/math#hasse%28relate%28mod%28y%2C%20x%29%20%3D%200%2C%20x%2C%20y%2C%20%7B1%2C%202%2C%203%2C%204%2C%206%2C%2012%7D%29%29)) leaves out the shortcuts. `toposort({(s, h), (t, h), (r, j)})` ([try it](/math#toposort%28%7B%28s%2C%20h%29%2C%20%28t%2C%20h%29%2C%20%28r%2C%20j%29%7D%29)) finds an order step by step.

## Practice

Is it a partial order? Is it a total one?

1. $`\ge`$ on the whole numbers
2. $`<`$ on the whole numbers
3. $`\subseteq`$ on the subsets of $`\{1, 2, 3\}`$

Think about "divides" on $`\{2, 3, 5, 6, 10, 30\}`$:

4. Which members have nothing below them?
5. Is there a greatest member?
6. How many lines does the Hasse diagram have?

And in general:

7. $`a`$ comes before $`b`$, $`a`$ before $`c`$, $`b`$ before $`d`$, $`c`$ before $`d`$. How many topological orders are there?
8. The Hasse diagram for the subsets of $`\{1, 2, 3\}`$: how many dots does it have?
9. To bake, you need: flour before dough, eggs before dough, dough before cake. Is "eggs, dough, flour, cake" possible?

:::solution Answers
1. Both. You can compare any two numbers.
2. No. It isn't reflexive. Some books call it a strict order.
3. A partial order, but not a total one. $`\{1\}`$ and $`\{2\}`$ aren't comparable.
4. $`2, 3, 5`$
5. Yes, 30. All the others divide it.
6. $`6`$. From 2 to 6 and 10, from 3 to 6, from 5 to 10, and from 6 and 10 to 30.
7. $`2`$. $`a`$ is first and $`d`$ is last, and $`b`$ and $`c`$ can swap.
8. $`8`$, one for each subset.
9. No. The flour has to come before the dough.
:::

## Self-check

> [!CHECK]
> - What's the difference between a partial and a total order?
> - Which arrows does a Hasse diagram leave out?
> - What makes a to-do list impossible?

## Checkpoint

A Hasse diagram takes the shortcuts away. The next lesson does the opposite and adds them all. [DM28](/tracks/discrete-math/dm28-friends-of-friends) asks how far you can get.
