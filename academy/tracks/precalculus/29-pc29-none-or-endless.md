---
title: "PC29: None or endless"
group: "Unit 3: Systems and matrices"
summary: A row of zeros tells you what kind of system you have.
---
## What you'll learn

- how to go on until each letter stands alone
- how to see that there's no solution
- how to write down endlessly many

## All the way

After the staircase, you can also clear the numbers **above** each step, and divide until each step is a 1. Then there's nothing left to calculate:

```math
\begin{bmatrix}1 & 0 & 0 & \mid & 1 \\ 0 & 1 & 0 & \mid & 2 \\ 0 & 0 & 1 & \mid & 3\end{bmatrix}
```

The rows say $`x = 1`$, $`y = 2`$ and $`z = 3`$. This is the **reduced** form.

## A row that can't be true

```math
\begin{aligned}
x + y + z &= 6 \\
x - y + z &= 2 \\
2x + 2z &= 9
\end{aligned}
```

The staircase ends like this:

```math
\begin{bmatrix}1 & 1 & 1 & \mid & 6 \\ 0 & -2 & 0 & \mid & -4 \\ 0 & 0 & 0 & \mid & 1\end{bmatrix}
```

The last row says $`0 = 1`$. No numbers in the world make that true, so **there's no solution**.

## A row of nothing

Change the 9 into an 8, and the reduced form is

```math
\begin{bmatrix}1 & 0 & 1 & \mid & 4 \\ 0 & 1 & 0 & \mid & 2 \\ 0 & 0 & 0 & \mid & 0\end{bmatrix}
```

The last row says $`0 = 0`$. That's true, but it tells you nothing. The third equation was the sum of the other two all along. So two equations are left for three letters, and one letter stays free. Choose any $`z`$, and the rest follows:

```math
x = 4 - z \qquad y = 2
```

With $`z = t`$, that's the line $`(4 - t, 2, t)`$ from [PC25](/tracks/precalculus/pc25-lines-in-space). Two planes cross in a line, and the third plane goes through the same line.

| The last row | What it says | Solutions |
|---|---|---|
| $`0 \; 0 \; 1 \mid 3`$ | $`z = 3`$ | one, if every letter has its step |
| $`0 \; 0 \; 0 \mid 1`$ | $`0 = 1`$ | none |
| $`0 \; 0 \; 0 \mid 0`$ | $`0 = 0`$ | endlessly many, if the other rows agree |

## Too many, too few

Three equations for two letters are three lines. Move one of them:

```graph
alt: The lines y = x and y = 4 minus x cross at (2, 2). A slider moves a third, horizontal line. All three meet only when it is at the height 2.
title: Three lines, two letters
size: equal
x: -1..6
y: -1..5
xstep: 1
ystep: 1
slider h = 3 (0..4 step 0.5)
y = x
y = 4 - x
y = h
show "the third line is at the height" = h
```

Most of the time, three lines have no common point. Only at the height 2 do they all agree. With **fewer** equations than letters, it's the other way around: there's never exactly one solution, because some letter always stays free.

## A free letter is useful

*Propane burns:* $`a`$ *of* C₃H₈ *and* $`b`$ *of* O₂ *become* $`c`$ *of* CO₂ *and* $`d`$ *of* H₂O. Every atom has to be there afterward: carbon $`3a = c`$, hydrogen $`8a = 2d`$, oxygen $`2b = 2c + d`$. Three equations, four letters. Choose $`a = 1`$, and the rest is $`c = 3`$, $`d = 4`$ and $`b = 5`$.

> [!PITFALL]
> "No solution" and "endlessly many" both start with a row of zeros on the left. Look at the right side before you decide.

## Practice

1. The last row of a staircase is $`0 \; 0 \; 0 \mid 4`$. How many solutions are there?
2. The rows are $`1 \; 0 \; 3 \mid 1`$ and $`0 \; 1 \; 1 \mid 2`$ and $`0 \; 0 \; 0 \mid 0`$. How many solutions are there?
3. How many solutions do $`x - 2y = 1`$ and $`-2x + 4y = 3`$ have?
4. The reduced form is $`\begin{bmatrix}1 & 0 & 2 & \mid & 5 \\ 0 & 1 & -1 & \mid & 3\end{bmatrix}`$. Write $`x`$ and $`y`$ with $`z`$.
5. Solve $`x + y + z = 3`$ and $`x + 2y + 3z = 4`$. Leave $`z`$ free.
6. For which $`k`$ do $`x + 2y = 3`$ and $`3x + ky = 9`$ have endlessly many solutions?
7. For which $`k`$ do $`x + y = 2`$ and $`2x + 2y = k`$ have a solution at all?
8. $`a`$ of H₂ and $`b`$ of O₂ become $`c`$ of H₂O. What are the smallest whole numbers $`(a, b, c)`$?

:::solution Answers
1. $`0`$. The row says $`0 = 4`$.
2. Endlessly many. $`z`$ is free.
3. $`0`$. Two times the first plus the second is $`0 = 5`$.
4. $`x = 5 - 2z, y = 3 + z`$
5. $`x = 2 + z, y = 1 - 2z`$
6. $`6`$. Then the second equation is 3 times the first.
7. $`4`$
8. $`(2, 1, 2)`$. Hydrogen gives $`2a = 2c`$, and oxygen $`2b = c`$.
:::

## Self-check

> [!CHECK]
> - What does a row of zeros with a 5 at the end tell you?
> - When may you choose a letter freely?
> - Why do two equations never fix three letters?

## Checkpoint

So far, a table was only a short way to write equations. It can do much more: [PC30](/tracks/precalculus/pc30-tables-that-add).
