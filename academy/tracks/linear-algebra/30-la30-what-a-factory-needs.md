---
title: "LA30: What a factory needs"
group: "Unit 2: Matrices as machines"
summary: Part of what you make, you use up yourself. A matrix finds out how much you have to make.
---
## What you'll learn

- how to describe who needs what from whom
- how to find out how much has to be made
- how a sum without end can stand in for an inverse

## Power needs steel, and steel needs power

A small country has two industries, power and steel. To make 1 unit of power, it takes 0.2 units of power and 0.4 units of steel. For 1 unit of steel, it takes 0.3 units of power and 0.1 units of steel. Each column belongs to one product and lists what it needs:

```math
A = \begin{bmatrix}0.2 & 0.3 \\ 0.4 & 0.1\end{bmatrix}
```

If the country makes $`\vec{x}`$, the industries themselves use up $`A\vec{x}`$. What's left for the people is

```math
\vec{x} - A\vec{x} = (I - A)\vec{x}
```

*How much has to be made, so that 60 units of power and 30 units of steel are left?* Solve $`(I - A)\vec{x} = (60, 30)`$:

```math
\begin{bmatrix}0.8 & -0.3 \\ -0.4 & 0.9\end{bmatrix} \begin{bmatrix}x_1 \\ x_2\end{bmatrix} = \begin{bmatrix}60 \\ 30\end{bmatrix}
```

The determinant is $`0.8 \cdot 0.9 - 0.3 \cdot 0.4 = 0.6`$, so by the rule for 2 × 2 matrices:

```math
\vec{x} = \frac{1}{0.6} \begin{bmatrix}0.9 & 0.3 \\ 0.4 & 0.8\end{bmatrix} \begin{bmatrix}60 \\ 30\end{bmatrix} = \begin{bmatrix}105 \\ 80\end{bmatrix}
```

Check the power: $`0.2 \cdot 105 + 0.3 \cdot 80 = 45`$ gets used up, and $`105 - 45 = 60`$ is left.

> **What has to be made is the solution of** $`(I - A)\vec{x} = \vec{d}`$**, where** $`\vec{d}`$ **is what people want.**

The economist Wassily Leontief did this for the whole United States, with a table of dozens of industries, and got the Nobel Prize for it in 1973.

## Round by round

You can also think in rounds. The people want $`\vec{d} = (60, 30)`$, so make that. But making it takes

```math
A\vec{d} = \begin{bmatrix}0.2 & 0.3 \\ 0.4 & 0.1\end{bmatrix} \begin{bmatrix}60 \\ 30\end{bmatrix} = \begin{bmatrix}21 \\ 27\end{bmatrix}
```

So make that as well. That takes $`A \cdot A\vec{d} = A^2\vec{d} = (12.3, 11.1)`$ more, and so on. Each round is smaller, and all together:

```math
\vec{x} = \vec{d} + A\vec{d} + A^2\vec{d} + A^3\vec{d} + \ldots
```

You know this from [AT58](/tracks/algebra-2/at58-sums-without-end). With a plain number $`q`$ between 0 and 1, the sum $`1 + q + q^2 + \ldots`$ is $`\frac{1}{1 - q}`$. With matrices, it's the inverse of $`I - A`$:

```math
(I - A)^{-1} = I + A + A^2 + A^3 + \ldots
```

This works as long as the rounds get smaller and smaller. In the graph, you see how the power gets closer to 105 and the steel closer to 80:

```graph
alt: Two rows of points for the rounds 1 to 9. The upper one starts at 60 and climbs toward the dashed line at 105, the lower one starts at 30 and climbs toward the dashed line at 80.
title: Power and steel, round by round
x: 0..10
y: 0..120
xstep: 1
ystep: 20
dashed segment (0, 105) (10, 105)
dashed segment (0, 80) (10, 80)
point (1, 60)
point (2, 81)
point (3, 93.3)
point (4, 99.09)
point (5, 102.06)
point (6, 103.53)
point (7, 104.26)
point (8, 104.63)
point (9, 104.82)
point (1, 30)
point (2, 57)
point (3, 68.1)
point (4, 74.13)
point (5, 77.05)
point (6, 78.53)
point (7, 79.26)
point (8, 79.63)
point (9, 79.82)
```

## When it can't work

If a factory needs 1.1 units of power to make 1 unit of power, it can never deliver anything. Then the rounds get larger and larger, the sum has no end value, and the formula gives negative amounts. So a negative number in $`\vec{x}`$ is a warning: this economy can't feed itself.

> [!PITFALL]
> Columns are products, and rows are what's needed. If you mix them up, the numbers look fine and are wrong. Say one entry as a sentence: "0.4 units of steel for 1 unit of power".

> [!TIP]
> `inv([[0.8, -0.3], [-0.4, 0.9]]) * [60, 30]` ([try it](/math#inv%28%5B%5B0.8%2C%20-0.3%5D%2C%20%5B-0.4%2C%200.9%5D%5D%29%20%2A%20%5B60%2C%2030%5D)) solves it in one line.

## Practice

For problems 1 to 5, $`A = \begin{bmatrix}0.5 & 0.2 \\ 0.1 & 0.4\end{bmatrix}`$.

1. Write $`I - A`$.
2. The country makes $`(10, 20)`$. How much do the industries use up themselves?
3. And how much is left?
4. What's the determinant of $`I - A`$?
5. The people want $`(8, 4)`$. How much has to be made?

Only one product:

6. A power plant uses up 0.2 of all the power that it makes. How much does it have to make, so that 40 are left?
7. What's $`1 + 0.2 + 0.2^2 + 0.2^3 + \ldots`$?
8. A plant needs 1.1 units for each unit that it makes. Can it ever deliver something?
9. $`A = \begin{bmatrix}0 & 0.5 \\ 0.5 & 0\end{bmatrix}`$, and the people want $`(3, 3)`$. How much has to be made?

:::solution Answers
1. $`\begin{bmatrix}0.5 & -0.2 \\ -0.1 & 0.6\end{bmatrix}`$
2. $`(9, 9)`$
3. $`(1, 11)`$
4. $`0.28`$
5. $`(20, 10)`$
6. $`50`$
7. $`1.25`$, because $`\frac{1}{1 - 0.2} = 1.25`$.
8. No
9. $`(6, 6)`$. Half of what each one makes goes to the other one.
:::

## Self-check

> [!CHECK]
> - What does a column of the table say?
> - Why do you solve with I - A and not with A?
> - What do the rounds have to do with the inverse?

## Checkpoint

All machines so far were linear. Put one small bend between two matrices, and something new happens: they can learn. [LA31](/tracks/linear-algebra/la31-a-machine-that-learns).
