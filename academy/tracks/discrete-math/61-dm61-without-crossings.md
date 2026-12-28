---
title: "DM61: Without crossings"
group: "Unit 4: Graphs and networks"
summary: Dots minus lines plus faces is always 2, and that's why three houses can't get three pipes each.
---
## What you'll learn

- when a network is planar
- Euler's formula
- two networks that are always in the way

## Draw it better

```graph
alt: Four dots a, b, c and d at the corners of a square, and a line between every two of them. The two diagonals cross.
grid: none
x: -1.9..1.9
y: -1.9..1.9
segment (-1.18, 1.2) (1.18, 1.2)
segment (1.2, 1.18) (1.2, -1.18)
segment (1.18, -1.2) (-1.18, -1.2)
segment (-1.2, -1.18) (-1.2, 1.18)
segment (-1.19, 1.19) (1.19, -1.19)
segment (1.19, 1.19) (-1.19, -1.19)
point (-1.2, 1.2) "a"
point (1.2, 1.2) "b"
point (1.2, -1.2) "c"
point (-1.2, -1.2) "d"
```

In this drawing of $`K_4`$, two lines cross. But you can draw it differently:

```graph
alt: The same network as a large triangle a, b, d with the dot c in the middle. No lines cross.
grid: none
x: -2.3..2.3
y: -1.7..2.3
segment (0.01, 1.58) (1.59, -0.98)
segment (1.58, -0.99) (0.02, -0.11)
segment (-0.02, -0.11) (-1.58, -0.99)
segment (-1.59, -0.98) (-0.01, 1.58)
segment (0, 1.58) (0, -0.08)
segment (1.58, -1) (-1.58, -1)
point (0, 1.6) "a"
point (1.6, -1) "b"
point (0, -0.1) "c"
point (-1.6, -1) "d"
```

> [!NOTE]
> A network is **planar** if you can draw it so that no lines cross.

It's enough that **one** drawing works. That matters for circuit boards: if the wires cross, there's a short circuit, or you need a second layer.

## Faces

A drawing without crossings cuts the paper into **faces**. The outside counts, too. In the second drawing, there are 3 triangles inside and the outside, so 4 faces. Count the dots $`V`$, the lines $`E`$ and the faces $`F`$ of a few drawings:

| Drawing | V | E | F | V - E + F |
|---|---|---|---|---|
| Triangle | 3 | 3 | 2 | 2 |
| $`K_4`$ | 4 | 6 | 4 | 2 |
| A tree with 8 dots | 8 | 7 | 1 | 2 |
| A cube | 8 | 12 | 6 | 2 |

> [!NOTE]
> **Euler's formula:** for every connected network that's drawn without crossings,
>
> ```math
> V - E + F = 2
> ```

> *Why?* If there's a circle, take away one of its lines. Two faces become one, so $`E`$ and $`F`$ both get 1 smaller, and $`V - E + F`$ stays the same. Go on until there are no circles left. Then it's a tree, with $`V - 1`$ lines and only the outside as a face: $`V - (V - 1) + 1 = 2`$. ∎

It's an invariant again, as in [DM15](/tracks/discrete-math/dm15-what-never-changes).

## Not too many lines

Every face has at least 3 lines around it, and every line is at 2 faces. So $`3F \le 2E`$. Put that into Euler's formula, and you get, for at least 3 dots:

```math
E \le 3V - 6
```

Now look at $`K_5`$. It has 5 dots and 10 lines, but $`3 \cdot 5 - 6 = 9`$. That's one line too many. So $`K_5`$ is **not** planar. You don't have to try a single drawing.

## Three houses

An old puzzle: three houses each need water, gas and power. Can you draw the 9 pipes without a crossing?

```graph
alt: Three houses 1, 2 and 3 at the top, and a, b and c for water, gas and power at the bottom. Each house is linked to all three.
grid: none
x: -2.3..2.3
y: -1.7..1.7
segment (-1.6, 0.98) (-1.6, -0.98)
segment (-1.59, 0.98) (-0.01, -0.98)
segment (-1.58, 0.99) (1.58, -0.99)
segment (-0.01, 0.98) (-1.59, -0.98)
segment (0, 0.98) (0, -0.98)
segment (0.01, 0.98) (1.59, -0.98)
segment (1.58, 0.99) (-1.58, -0.99)
segment (1.59, 0.98) (0.01, -0.98)
segment (1.6, 0.98) (1.6, -0.98)
point (-1.6, 1) "1"
point (0, 1) "2"
point (1.6, 1) "3"
point (-1.6, -1) "a"
point (0, -1) "b"
point (1.6, -1) "c"
```

That's $`K_{3,3}`$, with 6 dots and 9 lines. Now $`3 \cdot 6 - 6 = 12`$, so the first test says nothing. But the network is bipartite. It has no triangles, so every face has at least **4** lines around it. Then $`4F \le 2E`$, and

```math
E \le 2V - 4
```

That's $`2 \cdot 6 - 4 = 8`$, and 9 is too many. So the puzzle has no solution.

## Only these two

In 1930, Kazimierz Kuratowski proved something amazing: $`K_5`$ and $`K_{3,3}`$ are the **only** obstacles.

> [!NOTE]
> A network is planar exactly when neither $`K_5`$ nor $`K_{3,3}`$ is hidden in it. "Hidden" means that you may take away dots and lines, and that a line may have extra dots along the way.

## Five solids

A soccer ball, a pyramid, a die: blow up any solid without holes like a balloon, and draw its edges on the surface. That's a planar network, so Euler's formula is true for it. And it's the reason why there are only five regular solids, from the tetrahedron to the icosahedron.

> [!PITFALL]
> $`E \le 3V - 6`$ only works in one direction. If it's false, the network isn't planar. If it's true, you know nothing yet, as $`K_{3,3}`$ shows.

> [!TIP]
> `planar({(1, a), (1, b), (1, c), (2, a), (2, b), (2, c), (3, a), (3, b), (3, c)})` ([try it](/math#planar%28%7B%281%2C%20a%29%2C%20%281%2C%20b%29%2C%20%281%2C%20c%29%2C%20%282%2C%20a%29%2C%20%282%2C%20b%29%2C%20%282%2C%20c%29%2C%20%283%2C%20a%29%2C%20%283%2C%20b%29%2C%20%283%2C%20c%29%7D%29)) gives the answer and the reason.

## Practice

1. A connected planar drawing has 10 dots and 15 lines. How many faces does it have?
2. One has 7 dots and 5 faces. How many lines does it have?
3. How many lines can a planar network with 10 dots have at most?
4. Is $`K_6`$ planar?
5. Is $`K_{2,5}`$ planar?
6. A network has 7 dots and 16 lines. Is it planar?
7. A solid has 12 corners and 30 edges. How many faces does it have?
8. $`K_5`$ without one line has 9 lines. Is it planar?
9. A drawing without crossings has 3 parts, 12 dots and 14 lines. How many faces does it have?

:::solution Answers
1. $`7`$, because $`10 - 15 + 7 = 2`$.
2. $`10`$, because $`7 - 10 + 5 = 2`$.
3. $`24`$, because $`3 \cdot 10 - 6 = 24`$.
4. No. It has $`K_5`$ in it.
5. Yes. Put the five dots in a row, and one of the two on each side.
6. No, because $`3 \cdot 7 - 6 = 15`$.
7. $`20`$. It's the icosahedron.
8. Yes. The line you left out was the only one that had to cross.
9. $`6`$. Two more lines would connect the parts without a new face: $`12 - 16 + F = 2`$.
:::

## Self-check

> [!CHECK]
> - What happens to $`V - E + F`$ if you take a line out of a circle?
> - Why does $`K_{3,3}`$ need a test of its own?
> - Which two networks are the only obstacles?

## Checkpoint

Now back to the two teams. Four people, four jobs, and not everybody can do everything. Does each one get a job? [DM62](/tracks/discrete-math/dm62-everybody-gets-a-partner) has a surprisingly clear answer.
