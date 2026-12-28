---
title: "DM50: Famous networks"
group: "Unit 4: Graphs and networks"
summary: Paths, rings, complete networks, two-sided ones and cubes: you'll meet them everywhere.
---
## What you'll learn

- five families of networks and their short names
- how to count their lines
- why computers like cubes

## Paths and rings

A **path** $`P_n`$ is a row of $`n`$ dots, each one linked to the next. It has $`n - 1`$ lines. If you also link the last one to the first one, you get a **ring** or **cycle** $`C_n`$, with $`n`$ lines. It needs at least 3 dots.

## Everybody with everybody

In the **complete** network $`K_n`$, every dot is linked to every other one. Here's $`K_5`$:

```graph
alt: Five dots a to e in a circle, and a line between every two of them.
grid: none
x: -2.22..2.22
y: -1.99..2.3
segment (0.02, 1.59) (1.5, 0.5)
segment (0.01, 1.58) (0.93, -1.27)
segment (-0.01, 1.58) (-0.93, -1.27)
segment (-0.02, 1.59) (-1.5, 0.5)
segment (1.51, 0.47) (0.95, -1.27)
segment (1.5, 0.48) (-0.92, -1.28)
segment (1.5, 0.49) (-1.5, 0.49)
segment (0.92, -1.29) (-0.92, -1.29)
segment (0.92, -1.28) (-1.5, 0.48)
segment (-0.95, -1.27) (-1.51, 0.47)
point (0, 1.6) "a"
point (1.52, 0.49) "b"
point (0.94, -1.29) "c"
point (-0.94, -1.29) "d"
point (-1.52, 0.49) "e"
```

You know its number of lines: it's a choice of two, $`\binom{5}{2} = 10`$. In general, it's $`\frac{n(n - 1)}{2}`$. That grows quickly. If each of 1000 phones had a cable to each other one, you'd need $`\frac{1000 \cdot 999}{2} = 499500`$ cables. That's why there are telephone exchanges.

## Two sides

In $`K_{m,n}`$, there are $`m`$ dots on one side and $`n`$ on the other. Every dot is linked to **all** dots of the other side, and to none on its own. Here's $`K_{2,3}`$:

```graph
alt: Two dots a and b at the top, three dots 1, 2 and 3 at the bottom. Each dot at the top is linked to each one at the bottom.
grid: none
x: -2.7..2.7
y: -1.7..1.7
segment (-1.01, 0.98) (-1.99, -0.98)
segment (-0.99, 0.98) (-0.01, -0.98)
segment (-0.98, 0.99) (1.98, -0.99)
segment (0.98, 0.99) (-1.98, -0.99)
segment (0.99, 0.98) (0.01, -0.98)
segment (1.01, 0.98) (1.99, -0.98)
point (-1, 1) "a"
point (1, 1) "b"
point (-2, -1) "1"
point (0, -1) "2"
point (2, -1) "3"
```

It has $`m \cdot n`$ lines, by the product rule: choose one from each side. So $`K_{2,3}`$ has 6.

$`K_{1,n}`$ is a **star**: one dot in the middle that's linked to all the others.

## Cubes

Take all rows of $`n`$ digits 0 and 1 as dots. Link two of them if they differ in **exactly one** place. That's the cube $`Q_n`$. For $`n = 3`$, it really looks like one:

```graph
alt: A cube with 8 corners. The corners are named after the rows of three digits 0 and 1, and an edge joins two rows that differ in one digit.
grid: none
x: -2.3..2.3
y: -2.3..2.3
segment (-1.58, -1.6) (0.58, -1.6)
segment (-1.6, -1.58) (-1.6, 0.58)
segment (-1.59, -1.59) (-0.61, -0.61)
segment (0.6, -1.58) (0.6, 0.58)
segment (0.61, -1.59) (1.59, -0.61)
segment (-1.58, 0.6) (0.58, 0.6)
segment (-1.59, 0.61) (-0.61, 1.59)
segment (0.61, 0.61) (1.59, 1.59)
segment (-0.58, -0.6) (1.58, -0.6)
segment (-0.6, -0.58) (-0.6, 1.58)
segment (1.6, -0.58) (1.6, 1.58)
segment (-0.58, 1.6) (1.58, 1.6)
point (-1.6, -1.6) "000"
point (0.6, -1.6) "100"
point (-1.6, 0.6) "010"
point (0.6, 0.6) "110"
point (-0.6, -0.6) "001"
point (1.6, -0.6) "101"
point (-0.6, 1.6) "011"
point (1.6, 1.6) "111"
```

$`Q_n`$ has $`2^n`$ dots, and each one has the degree $`n`$, because there are $`n`$ places to change. So the handshake theorem gives you the lines:

```math
\frac{n \cdot 2^n}{2} = n \cdot 2^{n - 1}
```

For the cube with $`n = 3`$, that's $`3 \cdot 4 = 12`$, and that's how many edges a cube has.

Some supercomputers were wired like this. With $`2^{10} = 1024`$ computers, each one has only 10 cables, and a message still needs at most 10 steps: change one wrong digit after the other.

## All in a table

| Network | Dots | Lines | Degrees |
|---|---|---|---|
| $`P_n`$ | $`n`$ | $`n - 1`$ | 1 at the ends, 2 in between |
| $`C_n`$ | $`n`$ | $`n`$ | 2 |
| $`K_n`$ | $`n`$ | $`\frac{n(n - 1)}{2}`$ | $`n - 1`$ |
| $`K_{m,n}`$ | $`m + n`$ | $`m \cdot n`$ | $`n`$ on one side, $`m`$ on the other |
| $`Q_n`$ | $`2^n`$ | $`n \cdot 2^{n-1}`$ | $`n`$ |

## The opposite

The **complement** of a network has the same dots, and exactly the lines that were missing. It's the complement from [DM18](/tracks/discrete-math/dm18-both-either-only-one), and the set you look at is all the pairs of dots. If a network has $`n`$ dots and $`m`$ lines, its complement has $`\frac{n(n - 1)}{2} - m`$.

The ring $`C_5`$ has a surprise. Its complement has $`10 - 5 = 5`$ lines, and it's the star from [DM49](/tracks/discrete-math/dm49-same-network-other-drawing). So $`C_5`$ is isomorphic to its own complement.

> [!PITFALL]
> $`P_n`$ is named after its dots here, not after its lines. Some books count the lines instead, so look it up first.

> [!TIP]
> `degseq({(1, a), (1, b), (1, c), (2, a), (2, b), (2, c)})` ([try it](/math#degseq%28%7B%281%2C%20a%29%2C%20%281%2C%20b%29%2C%20%281%2C%20c%29%2C%20%282%2C%20a%29%2C%20%282%2C%20b%29%2C%20%282%2C%20c%29%7D%29)) shows the degrees of $`K_{2,3}`$.

## Practice

How many lines does it have?

1. $`P_9`$
2. $`C_{12}`$
3. $`K_7`$
4. $`K_{4,6}`$
5. $`Q_4`$

Think:

6. $`K_n`$ has 66 lines. What's $`n`$?
7. What's the degree of each dot in $`K_{5,5}`$?
8. A network has 8 dots and 11 lines. How many lines does its complement have?
9. Which two of the families are the same network for 3 dots: $`P_3`$, $`C_3`$, $`K_3`$?

:::solution Answers
1. $`8`$
2. $`12`$
3. $`21`$, because $`\frac{7 \cdot 6}{2} = 21`$.
4. $`24`$, because $`4 \cdot 6 = 24`$.
5. $`32`$, because $`4 \cdot 2^3 = 32`$.
6. $`12`$, because $`\frac{12 \cdot 11}{2} = 66`$.
7. $`5`$
8. $`17`$, because $`\frac{8 \cdot 7}{2} - 11 = 28 - 11`$.
9. $`C_3`$ and $`K_3`$. Both are a triangle.
:::

## Self-check

> [!CHECK]
> - Why does $`K_n`$ have $`\binom{n}{2}`$ lines?
> - How do you count the lines of a cube without drawing it?
> - What's a star, as a two-sided network?

## Checkpoint

A person sees a drawing at a glance. A computer can't. [DM51](/tracks/discrete-math/dm51-write-it-down) turns networks into something that a program can read.
