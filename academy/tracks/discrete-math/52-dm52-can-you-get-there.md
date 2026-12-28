---
title: "DM52: Can you get there?"
group: "Unit 4: Graphs and networks"
summary: Walk along the lines, and see which dots hang together and which lines hold them.
---
## What you'll learn

- walks, paths and circles
- what connected means, and which lines are bridges
- how a matrix counts ways

## Walk along the lines

- A **walk** goes from dot to dot along the lines. You may use dots and lines as often as you like.
- A **path** is a walk that never comes to the same dot twice.
- A **circle** (or cycle) is a walk that ends where it starts, and uses no other dot and no line twice.

The **length** is the number of **lines**, not of dots.

If there's a walk from $`u`$ to $`v`$, then there's also a path. Whenever you come to a dot twice, cut out the loop in between. After that, the way is shorter, so at some point you have to stop.

## Connected

A network is **connected** if you can get from every dot to every other one. "You can get there" is an equivalence relation on the dots. Its classes are the **components**, the parts that hang together.

How many lines does it take to connect $`n`$ dots? Start without any line, so there are $`n`$ parts. Each new line joins at most two parts into one. To get down to one part, you need at least $`n - 1`$ lines.

## Lines that must not fail

```graph
alt: Seven dots. The dots a, b and c are a triangle. A single line goes from c to d. The dots d, e, f and g are linked by the lines d e, d f, e f, e g and f g.
grid: none
x: -3.7..3.7
y: -1.6..1.6
segment (-3, 0.88) (-3, -0.88)
segment (-2.98, 0.89) (-1.62, 0.01)
segment (-2.98, -0.89) (-1.62, -0.01)
segment (-1.58, 0) (-0.02, 0)
segment (0.02, 0.01) (1.38, 0.89)
segment (0.02, -0.01) (1.38, -0.89)
segment (1.4, 0.88) (1.4, -0.88)
segment (1.42, 0.89) (2.98, 0.01)
segment (1.42, -0.89) (2.98, -0.01)
point (-3, 0.9) "a"
point (-3, -0.9) "b"
point (-1.6, 0) "c"
point (0, 0) "d"
point (1.4, 0.9) "e"
point (1.4, -0.9) "f"
point (3, 0) "g"
```

Take away the line from a to b, and you can still get everywhere. But without the line from c to d, the left side is cut off. Such a line is called a **bridge**.

> [!NOTE]
> A line is a bridge exactly when it isn't part of a circle.

> *Why?* If the line from $`u`$ to $`v`$ is part of a circle, the rest of the circle is a way around it. And if there's a way around it, then this way and the line make a circle. ∎

In a power grid or a company network, a bridge is a warning: one broken cable, and half of the building is offline.

## The matrix counts ways

Here's something you wouldn't expect. Take the adjacency matrix $`A`$ from [DM51](/tracks/discrete-math/dm51-write-it-down) and square it:

```math
A^2 = \begin{pmatrix} 0 & 1 & 1 & 1 \\ 1 & 0 & 1 & 0 \\ 1 & 1 & 0 & 1 \\ 1 & 0 & 1 & 0 \end{pmatrix}^2 = \begin{pmatrix} 3 & 1 & 2 & 1 \\ 1 & 2 & 1 & 2 \\ 2 & 1 & 3 & 1 \\ 1 & 2 & 1 & 2 \end{pmatrix}
```

In row a and column c, there's a 2. And there are exactly 2 walks of length 2 from a to c: over b and over d.

> [!NOTE]
> The entry of $`A^k`$ in row $`u`$ and column $`v`$ is the number of walks of length $`k`$ from $`u`$ to $`v`$.

Why does it work? To multiply, you go through all the dots $`w`$ in the middle, and add up "is there a line from $`u`$ to $`w`$" times "is there one from $`w`$ to $`v`$". That's a 1 for each $`w`$ that works. Product and sum rule, nothing else. If you know [matrices](/tracks/linear-algebra) from linear algebra, you've got a new use for them.

The diagonal of $`A^2`$ is 3, 2, 3, 2. Those are the degrees: from each dot, you can go to any neighbor and back.

> [!PITFALL]
> $`A^k`$ counts **walks**, not paths. From a to b in 3 steps, "a, b, a, b" counts, too.

> [!TIP]
> `walks({(a, b), (a, c), (a, d), (b, c), (c, d)}, a, c, 2)` ([try it](/math#walks%28%7B%28a%2C%20b%29%2C%20%28a%2C%20c%29%2C%20%28a%2C%20d%29%2C%20%28b%2C%20c%29%2C%20%28c%2C%20d%29%7D%2C%20a%2C%20c%2C%202%29)) counts walks, `bridges({(a, b), (a, c), (b, c), (c, d), (d, e), (d, f), (e, f), (e, g), (f, g)})` ([try it](/math#bridges%28%7B%28a%2C%20b%29%2C%20%28a%2C%20c%29%2C%20%28b%2C%20c%29%2C%20%28c%2C%20d%29%2C%20%28d%2C%20e%29%2C%20%28d%2C%20f%29%2C%20%28e%2C%20f%29%2C%20%28e%2C%20g%29%2C%20%28f%2C%20g%29%7D%29)) finds the bridges, and `components` lists the parts.

## Practice

The network has the lines (1, 2), (2, 3), (3, 1), (3, 4), (5, 6).

1. How many components does it have?
2. How many bridges does it have?
3. How many walks of length 2 go from 1 to 3?
4. How many walks of length 2 go from 3 to 3?

Think:

5. How many lines does a connected network with 20 dots have at least?
6. How long is the longest possible **path** in a network with 9 dots?
7. A network has 10 dots and 6 lines. How many components does it have at least?
8. How many bridges does the path $`P_8`$ have?
9. How many walks of length 3 go from one corner of a triangle to another one?

:::solution Answers
1. $`2`$: 1, 2, 3, 4 and 5, 6.
2. $`2`$: the lines (3, 4) and (5, 6).
3. $`1`$, over 2.
4. $`3`$, its degree.
5. $`19`$
6. $`8`$, through all the dots.
7. $`4`$, because each line takes away one part at most.
8. $`7`$, all of them.
9. $`3`$. From 1 to 2, it's 1212, 1312 and 1232.
:::

## Self-check

> [!CHECK]
> - What's the difference between a walk and a path?
> - Why does a connected network need $`n - 1`$ lines?
> - What does $`A^2`$ count?

## Checkpoint

You know how to see whether there is a way. Now you want the one with the fewest steps, and [DM53](/tracks/discrete-math/dm53-ring-by-ring) finds it.
