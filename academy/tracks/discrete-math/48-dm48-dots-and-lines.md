---
title: "DM48: Dots and lines"
group: "Unit 4: Graphs and networks"
summary: Friends, roads and cables all look the same if you leave out everything but who is linked to whom.
---
## What you'll learn

- what a network is, and why the drawing doesn't matter
- what a degree is
- the first theorem about networks

## Leave out the rest

Five people are at a party. Ana knows Ben and Cleo, Ben knows Cleo, too, Cleo knows Dan, and Dan knows Eva. Make a dot for each person, and a line for two people who know each other:

```graph
alt: Five dots a to e. There are lines between a and b, a and c, b and c, c and d, and d and e.
grid: none
x: -2.9..3.3
y: -1.6..1.6
segment (-2.2, 0.88) (-2.2, -0.88)
segment (-2.18, 0.89) (-0.62, 0.01)
segment (-2.18, -0.89) (-0.62, -0.01)
segment (-0.58, 0) (0.98, 0)
segment (1.02, 0) (2.58, 0)
point (-2.2, 0.9) "a"
point (-2.2, -0.9) "b"
point (-0.6, 0) "c"
point (1, 0) "d"
point (2.6, 0) "e"
```

The same picture could show five towns with roads, or five computers with cables. That's the point: whatever you prove about the picture is true for all of them.

> [!NOTE]
> A **network** has **dots**, and **lines** that join two different dots. In math books, the network is called a **graph**, a dot is a **vertex** (two of them are vertices), and a line is an **edge**.

This has nothing to do with the graph of a function. It's just the same word.

In the language of [DM21](/tracks/discrete-math/dm21-in-this-order), a line is a pair. But here the order doesn't count: "Ana knows Ben" and "Ben knows Ana" are the same line. So a network without directions is a symmetric relation from [DM25](/tracks/discrete-math/dm25-whos-linked-to-whom), in which nothing is linked to itself.

## The degree

The **degree** of a dot is the number of lines that end there.

| Dot | Linked to | Degree |
|---|---|---|
| a | b, c | 2 |
| b | a, c | 2 |
| c | a, b, d | 3 |
| d | c, e | 2 |
| e | d | 1 |

Add up the degrees: $`2 + 2 + 3 + 2 + 1 = 10`$. There are 5 lines. Twice as many, and that's no accident:

> [!NOTE]
> **Handshake theorem:** the degrees of all dots add up to twice the number of lines.
>
> ```math
> \sum_{v} \deg(v) = 2 \cdot |E|
> ```

You've proved it in [DM38](/tracks/discrete-math/dm38-count-it-twice) already, with handshakes at a party. Each line has two ends, so it's counted at two dots.

## What follows from it

- The sum of the degrees is always even.
- The number of dots with an **odd** degree is even. In the example, there are two: c and e.

So nobody can build a network of 5 computers in which each one has exactly 3 cables. The sum would be 15. You don't have to try a single drawing.

*How many lines does a network with 6 dots have if every degree is 3?* The sum is 18, so there are 9 lines.

## At most

Two dots have at most one line between them here. So with $`n`$ dots, there are at most $`\binom{n}{2} = \frac{n(n - 1)}{2}`$ lines, one for each choice of two. And no degree is larger than $`n - 1`$.

> [!PITFALL]
> Not every even sum is possible. The degrees 3, 3, 1, 1 add up to 8. But two dots are linked to **everybody**, so each of the others has at least 2 lines.

> [!TIP]
> Write a network as a set of pairs: `degseq({(a, b), (a, c), (b, c), (c, d), (d, e)})` ([try it](/math#degseq%28%7B%28a%2C%20b%29%2C%20%28a%2C%20c%29%2C%20%28b%2C%20c%29%2C%20%28c%2C%20d%29%2C%20%28d%2C%20e%29%7D%29)) lists the degrees and all the neighbors.

## Practice

1. A network has the degrees 3, 2, 2, 2 and 1. How many lines does it have?
2. In a network with 8 dots, every degree is 5. How many lines are there?
3. Can a network with 7 dots have only the degree 3?
4. How many lines can a network with 10 dots have at most?
5. 9 teams play in a league, each one once against each other one. How many games are there?
6. Four of the five dots of a network have the degrees 4, 3, 3 and 2. Is the degree of the fifth one even or odd?
7. A network has 12 lines, and every degree is 4. How many dots are there?
8. Can the degrees of a network be 3, 3, 3 and 1?
9. A network has 6 dots and 14 lines. How many lines are missing until everything is linked to everything?

:::solution Answers
1. $`5`$, because $`\frac{10}{2} = 5`$.
2. $`20`$, because $`\frac{8 \cdot 5}{2} = 20`$.
3. No. The sum would be 21, and that's odd.
4. $`45`$, because $`\binom{10}{2} = 45`$.
5. $`36`$, because $`\binom{9}{2} = 36`$.
6. Even. The others add up to 12.
7. $`6`$, because $`24 : 4 = 6`$.
8. No. The sum is 10, but three dots are linked to all the others, so the last one has 3 lines, too.
9. $`1`$, because $`\binom{6}{2} = 15`$.
:::

## Self-check

> [!CHECK]
> - What does a network leave out?
> - Why is the sum of all degrees even?
> - Why can't exactly one dot have an odd degree?

## Checkpoint

You can draw the same network in many ways. How do you see that two drawings show the same one? [DM49](/tracks/discrete-math/dm49-same-network-other-drawing) has the answer.
