---
title: "DM60: How many colors?"
group: "Unit 4: Graphs and networks"
summary: Exams, radio stations and maps: give out as few colors as you can, and never the same one to neighbors.
---
## What you'll learn

- how to turn a timetable into colors
- how to find a lower limit and an upper one
- a theorem that needed a computer

## The exam plan

A school has exams in math, physics, chemistry, art, history and biology. A line means: some student takes both, so the two can't be at the same time.

```graph
alt: Six dots M, P, C, A, H and B. There are lines from M to P, M to C, M to B, P to B, C to B, P to A, A to B, A to H and C to H.
grid: none
x: -2.6..2.6
y: -2.2..2.5
segment (-0.02, 1.79) (-1.88, 0.51)
segment (0.02, 1.79) (1.88, 0.51)
segment (0, 1.78) (0, -0.08)
segment (-1.88, 0.49) (-0.02, -0.09)
segment (1.88, 0.49) (0.02, -0.09)
segment (-1.89, 0.48) (-1.21, -1.48)
segment (-1.19, -1.48) (-0.01, -0.12)
segment (-1.18, -1.5) (1.18, -1.5)
segment (1.89, 0.48) (1.21, -1.48)
point (0, 1.8) "M"
point (-1.9, 0.5) "P"
point (1.9, 0.5) "C"
point (-1.2, -1.5) "A"
point (1.2, -1.5) "H"
point (0, -0.1) "B"
```

How many time slots do you need? Give each time slot a **color**. Two dots with a line between them need different colors.

> [!NOTE]
> The **chromatic number** $`\chi(G)`$ is the smallest number of colors, so that no line joins two dots of the same color. The letter is a Greek "chi".

Here, 3 are enough: M and A in the first slot, P and C in the second one, B and H in the third one. Fewer don't work, because M, P and B are a triangle: all three have to be different.

So you need **two** arguments:

- **Enough:** show a coloring.
- **Not fewer:** show why. Usually, that's a group in which everybody is linked to everybody. $`k`$ such dots need $`k`$ colors.

You know two cases already. $`\chi = 1`$ means that there are no lines. And $`\chi \le 2`$ is the same as bipartite, from [DM59](/tracks/discrete-math/dm59-two-teams). So an odd ring needs 3 colors, although it has no triangle if it's longer than 3.

## An upper limit

Go through the dots in any order, and give each one the first color that none of its neighbors has yet. If the largest degree is $`\Delta`$, then at most $`\Delta`$ colors are taken. So there's always one free among the first $`\Delta + 1`$:

```math
\chi(G) \le \Delta + 1
```

Greedy gives you **a** coloring, but not always the best one. It depends on the order. Take a path a, b, c, d, and color a first, then d, then b, then c: a gets 1, d gets 1, b gets 2, and c is next to b and d, so it needs 3. But two colors would be enough.

To find $`\chi`$ is one of the hard questions from [DM55](/tracks/discrete-math/dm55-every-town-once). Already "are 3 colors enough?" is NP-complete.

## Maps

On a map, neighbors should have different colors. Make a dot for each country, and a line for each border. How many colors does a map need?

In 1852, a student noticed that four were always enough. Mathematicians tried to prove it for more than a hundred years. In 1976, Kenneth Appel and Wolfgang Haken did it: they reduced the question to 1834 cases, and a **computer** checked them for more than a thousand hours. Many people didn't like that. Is it a proof if no person can read it? Today, a program that checks proofs step by step has confirmed it.

> [!NOTE]
> **Four color theorem:** if you can draw a network without crossings, 4 colors are enough.

That 5 are enough has a short proof on paper, and [DM61](/tracks/discrete-math/dm61-without-crossings) has the tool for it.

## More timetables

- **Radio stations** near each other need different frequencies.
- **Sudoku** is a coloring with 9 colors: 81 dots, and a line between two cells in the same row, column or box.
- A **compiler** has only a few fast places in the processor. Two values that are needed at the same time can't have the same place.

> [!PITFALL]
> A coloring with 4 colors only proves $`\chi \le 4`$. Maybe 3 are enough, too. You need the second argument.

> [!TIP]
> `colors({(M, P), (M, C), (M, B), (P, B), (C, B), (P, A), (A, B), (A, H), (C, H)})` ([try it](/math#colors%28%7B%28M%2C%20P%29%2C%20%28M%2C%20C%29%2C%20%28M%2C%20B%29%2C%20%28P%2C%20B%29%2C%20%28C%2C%20B%29%2C%20%28P%2C%20A%29%2C%20%28A%2C%20B%29%2C%20%28A%2C%20H%29%2C%20%28C%2C%20H%29%7D%29)) gives the smallest number, and a plan.

## Practice

What's the chromatic number?

1. $`K_7`$
2. $`C_{10}`$
3. $`C_{11}`$
4. $`K_{5,8}`$
5. A tree with 30 dots
6. The network with the lines (a, b), (b, c), (c, a), (c, d), (d, e), (e, c)

Think:

7. Every degree of a network is at most 5. How many colors are enough for sure?
8. A **wheel** is a ring with 5 dots and one more dot in the middle that's linked to all of them. How many colors does it need?
9. In how many ways can you color a path with 4 dots, if you have 3 colors and may use as many of them as you like?

:::solution Answers
1. $`7`$, because everybody is linked to everybody.
2. $`2`$, because the ring is even.
3. $`3`$, because the ring is odd.
4. $`2`$, one for each side.
5. $`2`$
6. $`3`$. There are two triangles, and they share only c.
7. $`6`$, because $`\Delta + 1 = 6`$.
8. $`4`$. The ring is odd, so it needs 3, and the middle needs one of its own.
9. $`24`$, because $`3 \cdot 2 \cdot 2 \cdot 2 = 24`$.
:::

## Self-check

> [!CHECK]
> - Which two arguments do you need for $`\chi = 3`$?
> - Why are $`\Delta + 1`$ colors always enough?
> - What do the colors stand for in an exam plan?

## Checkpoint

The four color theorem is about networks that you can draw without crossings. Which ones are these? [DM61](/tracks/discrete-math/dm61-without-crossings) counts dots, lines and faces.
