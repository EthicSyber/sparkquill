---
title: "LA5: Two pictures of one system"
group: "Unit 1: Vectors and their combinations"
summary: Lines that cross, or arrows that add up: the same numbers, seen from two sides.
---
## What you'll learn

- how to read a system by rows and by columns
- how to see from the arrows how many solutions there are
- which question about vectors belongs to which question about equations

## Read the rows

```math
\begin{aligned}
2x + y &= 8 \\
x + 3y &= 9
\end{aligned}
```

You know the first picture from [AL17](/tracks/algebra/al17-two-equations-at-once). Each **row** is a line, and the solution is the point where they cross:

```graph
alt: Two falling lines, 2x + y = 8 and x + 3y = 9. They cross at (3, 2).
title: The rows: two lines
size: equal
x: -1..10
y: -1..9
xstep: 1
ystep: 1
y = 8 - 2x
y = (9 - x)/3
point (3, 2) "(3, 2)"
```

## Read the columns

Now read the same numbers from top to bottom:

```math
x \cdot \begin{bmatrix}2 \\ 1\end{bmatrix} + y \cdot \begin{bmatrix}1 \\ 3\end{bmatrix} = \begin{bmatrix}8 \\ 9\end{bmatrix}
```

Each **column** is an arrow. The question isn't where something crosses, but how much of each arrow you need: 3 of the first one and 2 of the second one.

```graph
alt: The arrow (2, 1) three times in a row, and from there the arrow (1, 3) twice. The path ends at (8, 9).
title: The columns: arrows that add up
size: equal
x: -1..10
y: -1..10
xstep: 1
ystep: 1
vector (0, 0) (2, 1)
vector (2, 1) (4, 2)
vector (4, 2) (6, 3)
vector (6, 3) (7, 6)
vector (7, 6) (8, 9)
point (8, 9) "goal"
```

> **Rows: where do the lines meet? Columns: which mix of the arrows reaches the goal? Both have the same answer.**

With two letters, both pictures are easy. With 50 equations and 50 letters, nobody can imagine 50 walls that meet in one point. But "mix 50 arrows until you hit the goal" is still a clear thought. That's why linear algebra loves the columns.

## None, one or endless

In [PC29](/tracks/precalculus/pc29-none-or-endless), you saw that a system has no solution, one solution or endlessly many. Look at the arrows, and you see why.

- **The arrows point in different directions.** Then their grid covers the whole plane, so you reach every goal, and in exactly one way.
- **The arrows are parallel, and the goal isn't on their line.** Take $`(2, 1)`$ and $`(4, 2)`$ with the goal $`(6, 5)`$. You can only walk up and down one line, so you never get there: no solution.
- **The arrows are parallel, and the goal is on their line.** Take the goal $`(6, 3)`$ instead. You can use 3 of the first arrow, or 1 of each, or $`-1`$ of the first and 2 of the second. There are endlessly many ways.

| Question about equations | Question about arrows |
|---|---|
| Is there a solution? | Can you reach the goal with these arrows? |
| Is there only one? | Is there only one way? |
| What's the solution? | What are the weights? |

The next lessons are about the right side of this table. First "Can you reach it?", and then "Is there only one way?".

> [!PITFALL]
> The two pictures look completely different, and the solution $`(3, 2)`$ isn't a point in the second one. There, it's the **number of steps** along each arrow.

## Practice

1. Write $`5x - y = 2`$, $`3x + 4y = 15`$ with columns. What's the arrow that belongs to $`y`$?
2. And which arrow is the goal in problem 1?
3. $`x \cdot (1, 4) + y \cdot (2, 1) = (5, 6)`$. What's the first equation? Write its right side.
4. Solve problem 3. Find $`(x, y)`$.
5. The arrows are $`(3, 6)`$ and $`(1, 2)`$, and the goal is $`(4, 7)`$. How many solutions are there?
6. The arrows are $`(3, 6)`$ and $`(1, 2)`$, and the goal is $`(4, 8)`$. Is there more than one solution?
7. The arrows are $`(3, 6)`$ and $`(1, 3)`$. Is there exactly one solution for every goal?
8. For which $`k`$ can the arrows $`(2, 5)`$ and $`(4, 10)`$ reach the goal $`(6, k)`$?
9. A system has 4 equations and 7 letters. How many arrows are there, and how many components does each of them have? Write (arrows, components).

:::solution Answers
1. $`(-1, 4)`$
2. $`(2, 15)`$
3. $`5`$. The equation is $`x + 2y = 5`$.
4. $`(1, 2)`$
5. $`0`$. Both arrows lie on the line where the second number is twice the first one, and $`(4, 7)`$ doesn't.
6. Yes. $`(4, 8)`$ lies on the line of both arrows, so there are endlessly many.
7. Yes. The arrows aren't parallel, so their grid covers the plane.
8. $`15`$, because every multiple of $`(2, 5)`$ has a second number that is 2.5 times the first one.
9. $`(7, 4)`$
:::

## Self-check

> [!CHECK]
> - What is a row of a system, as a picture? And a column?
> - When do two arrows reach every goal in the plane?
> - What does the solution (3, 2) mean in the picture with the arrows?

## Checkpoint

So the big question is: which places can you reach at all? There's a word for it: [LA6](/tracks/linear-algebra/la06-everything-you-can-reach).
