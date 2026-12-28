---
title: "DM56: No way around"
group: "Unit 4: Graphs and networks"
summary: A tree is a network without circles, and that makes it the cheapest way to stay connected.
---
## What you'll learn

- what a tree is, and how many lines it has
- five ways to say the same thing
- how many trees there are

## Connected, but only just

> [!NOTE]
> A **tree** is a connected network without a circle.

```graph
alt: A tree with eight dots. The dot r at the top is linked to a and b, a to c and d, b to e, and e to f and g.
grid: none
x: -3.1..3.2
y: -2.5..2.3
segment (-0.02, 1.59) (-1.58, 0.51)
segment (0.02, 1.59) (1.58, 0.51)
segment (-1.61, 0.48) (-2.39, -0.68)
segment (-1.59, 0.48) (-0.81, -0.68)
segment (1.6, 0.48) (1.6, -0.68)
segment (1.59, -0.72) (0.71, -1.78)
segment (1.61, -0.72) (2.49, -1.78)
point (0, 1.6) "r"
point (-1.6, 0.5) "a"
point (1.6, 0.5) "b"
point (-2.4, -0.7) "c"
point (-0.8, -0.7) "d"
point (1.6, -0.7) "e"
point (0.7, -1.8) "f"
point (2.5, -1.8) "g"
```

You see them everywhere: folders on a computer, family trees, the plan of a knockout tournament, the way a program is built. In all of them, there's exactly **one** path between two dots. If there were two, they'd make a circle.

A dot with only one line is a **leaf**. Here, c, d, f and g are leaves.

## Always one line less

The tree has 8 dots and 7 lines. That's true for every tree:

> [!NOTE]
> A tree with $`n`$ dots has exactly $`n - 1`$ lines.

First, every tree with at least two dots has a leaf. Walk along a path, and never turn back. You can't come to a dot twice, because there's no circle. So at some point you're stuck, and you're at a leaf.

> *The proof, by induction from [DM13](/tracks/discrete-math/dm13-dominoes).* One dot has 0 lines. Now take a tree with $`n + 1`$ dots, and cut off a leaf and its line. What's left is still connected and still has no circle, so it's a tree with $`n`$ dots. It has $`n - 1`$ lines. Put the leaf back, and it's $`n`$ lines. ∎

## Five ways to say it

For a network with $`n`$ dots, these all mean the same:

1. It's connected and has no circle.
2. It's connected and has $`n - 1`$ lines.
3. It has no circle and $`n - 1`$ lines.
4. It's connected, and every line is a bridge.
5. Between two dots, there's always exactly one path.

So a tree is on the edge in both directions. Take away any line, and it falls apart. Add any line, and there's exactly one circle.

## A root

Often, one dot is the **root**, and you draw everything hanging down from it. Then every other dot has exactly one **parent** above it, and that's another reason for the $`n - 1`$ lines: one for each dot, except for the root.

If every dot has at most 2 children, it's a **binary tree**. In level 0, there's 1 dot, in level 1 there are at most 2, then 4, and so on. With the levels from 0 to $`h`$, there's room for

```math
1 + 2 + 4 + \dots + 2^h = 2^{h + 1} - 1
```

dots. So a million things fit into a tree with only 20 levels. That's why a search in a sorted tree takes only 20 steps, and why databases are built like that.

## Trees inside a network

In a connected network, you can take away lines from circles until none is left. What remains is a **spanning tree**: it has all the dots, and just enough lines. How many different ones are there?

For the complete network $`K_n`$, there's a beautiful answer by Arthur Cayley:

```math
n^{n - 2}
```

So 4 dots with names have $`4^2 = 16`$ trees: 4 stars, and $`\frac{4!}{2} = 12`$ paths.

> [!PITFALL]
> "$`n - 1`$ lines" alone isn't enough. A triangle and a single dot have 4 dots and 3 lines, but it isn't a tree.

> [!TIP]
> `treecount({(a, b), (b, c), (c, d), (d, a), (a, c)})` ([try it](/math#treecount%28%7B%28a%2C%20b%29%2C%20%28b%2C%20c%29%2C%20%28c%2C%20d%29%2C%20%28d%2C%20a%29%2C%20%28a%2C%20c%29%7D%29)) counts the spanning trees of a square with one diagonal.

## Practice

1. How many lines does a tree with 40 dots have?
2. A network has 12 dots, no circle and 9 lines. How many parts does it have?
3. In a knockout tournament, 32 teams play. How many games are there until the winner is found?
4. A tree has one dot of degree 4, and all the others are leaves. How many dots does it have?
5. What's the sum of all degrees in a tree with 15 dots?
6. How many spanning trees does the ring $`C_9`$ have?
7. How many spanning trees does $`K_5`$ have?
8. How many dots can a binary tree have at most, with the levels 0 to 4?
9. A tree has 6 dots, and 3 of them are leaves. The others have the degrees 2, 2 and $`x`$. What's $`x`$?

:::solution Answers
1. $`39`$
2. $`3`$, because $`12 - 9 = 3`$. Each part is a tree with one line less than dots.
3. $`31`$. In each game, one team drops out.
4. $`5`$. It's a star.
5. $`28`$, because $`2 \cdot 14 = 28`$.
6. $`9`$. Take away any one of the lines.
7. $`125`$, because $`5^3 = 125`$.
8. $`31`$, because $`2^5 - 1 = 31`$.
9. $`3`$. The sum has to be 10, and $`3 + 2 + 2 = 7`$.
:::

## Self-check

> [!CHECK]
> - Why does every tree have a leaf?
> - What happens if you add a line to a tree?
> - Why is every line of a tree a bridge?

## Checkpoint

A network has many spanning trees. If each line has a price, one of them is the cheapest. [DM57](/tracks/discrete-math/dm57-the-cheapest-net) finds it, and it's surprisingly easy.
