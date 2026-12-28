---
title: "LA74: Motion in its own directions"
group: "Unit 5: Eigenvalues"
summary: Several quantities that push and pull each other turn into separate, simple ones.
---
## What you'll learn

- how to write linked changes as one equation
- how to solve it with eigenvectors
- how to see from the eigenvalues whether something is stable

## Two cold rooms

It's 0 degrees outside. Two rooms are next to each other, with one wall between them and one wall to the outside each. Every hour, heat flows from warm to cold through every wall. If $`x`$ and $`y`$ are the temperatures, the speeds of change are

```math
\begin{aligned}
x' &= -2x + y \\
y' &= x - 2y
\end{aligned}
```

Each room loses heat through two walls, and gets some back from the other room. You can't solve the first equation alone, because $`y`$ is in it. You can't solve the second one alone, either.

## One letter for both

Write both temperatures as one vector:

```math
\vec{x}\,' = A\vec{x}, \quad A = \begin{bmatrix}-2 & 1 \\ 1 & -2\end{bmatrix}
```

For a single quantity, you know the answer: $`x' = ax`$ has the solutions $`x = c \cdot e^{at}`$ ([CA76](/tracks/calculus/ca76-an-equation-for-a-change)). Now start in an eigenvector. There, $`A`$ only multiplies by $`\lambda`$, so the motion stays on its line, and it's as if there were only one quantity:

> **If** $`A\vec{v} = \lambda\vec{v}`$**, then** $`\vec{x} = e^{\lambda t} \vec{v}`$ **is a solution.**

$`A`$ has the eigenvalue $`-1`$ for $`(1, 1)`$ and $`-3`$ for $`(1, -1)`$. Every other start is a mix of the two.

## The solution

In the beginning, the first room has 10 degrees and the second one 0. Split the start: $`(10, 0) = 5 \cdot (1, 1) + 5 \cdot (1, -1)`$. So

```math
\begin{aligned}
x &= 5e^{-t} + 5e^{-3t} \\
y &= 5e^{-t} - 5e^{-3t}
\end{aligned}
```

```graph
alt: The temperatures of both rooms over time. The warm room cools down fast, the cold one warms up at first, and then they fall together towards 0.
title: First they become equal, then they cool down
x: 0..4
y: 0..10
xstep: 1
ystep: 2
slider a = 10 (0..10 step 1)
slider b = 0 (0..10 step 1)
y = (a + b)/2*e^(-x) + (a - b)/2*e^(-3x) for 0..4
y = (a + b)/2*e^(-x) - (a - b)/2*e^(-3x) for 0..4
```

The eigenvectors tell a story. $`(1, 1)`$ is what both rooms have in common, and it fades slowly. $`(1, -1)`$ is the difference, and it fades three times as fast. So the rooms first become equally warm, and then they cool down together.

## Stable or not?

$`e^{\lambda t}`$ shrinks if $`\lambda`$ is negative, and grows if it's positive. With a complex $`\lambda = a + bi`$, the motion turns, and $`a`$ decides about growing:

| Eigenvalues | The motion |
|---|---|
| all negative | everything comes back to zero |
| one is positive | nearly every start runs away |
| $`a \pm bi`$ with negative $`a`$ | a spiral into zero |
| $`\pm bi`$ | round and round for ever |

An aircraft, a power grid, a bank, a robot on two legs: whoever builds something writes down such a matrix, and checks that all the real parts are negative. If one is positive, a small push is enough, and it gets worse and worse.

> [!PITFALL]
> Don't mix up steps and flow. For steps, the **size** is compared with 1 ([LA67](/tracks/linear-algebra/la67-a-thousand-steps-at-once)). For a flow, the **real part** is compared with 0. An eigenvalue of $`-3`$ explodes in steps, but in a flow, it dies out quickly.

> [!TIP]
> `dsystem([[-2, 1], [1, -2]], [10, 0])` ([try it](/math#dsystem%28%5B%5B-2%2C%201%5D%2C%20%5B1%2C%20-2%5D%5D%2C%20%5B10%2C%200%5D%29)) solves it, with all the steps.

## Practice

1. $`x' = -3x`$ and $`x(0) = 4`$. What's $`x`$?

Now the two rooms.

2. Both start with 4 degrees. What's the temperature of the first room?
3. They start with 4 and $`-4`$ degrees. What's the temperature of the first room now?
4. $`(6, 2) = a \cdot (1, 1) + b \cdot (1, -1)`$. What are $`a`$ and $`b`$?
5. So what's $`x`$ for the start $`(6, 2)`$?

And in general:

6. The eigenvalues are 0.5 and $`-2`$. Is that stable?
7. The eigenvalues are $`-1 \pm 3i`$. What does the motion look like?
8. A spring with a brake follows $`x'' = -2x - 3x'`$. With $`v = x'`$, what's the matrix for $`(x, v)`$?
9. What's the larger eigenvalue of that matrix?

:::solution Answers
1. $`4e^{-3t}`$
2. $`4e^{-t}`$, because there's no difference.
3. $`4e^{-3t}`$, because there's only a difference.
4. $`(4, 2)`$
5. $`4e^{-t} + 2e^{-3t}`$
6. No. The part with 0.5 grows without end.
7. A spiral into zero. The real part is negative.
8. $`\begin{bmatrix}0 & 1 \\ -2 & -3\end{bmatrix}`$
9. $`-1`$. The other one is $`-2`$, so the spring comes to rest.
:::

## Self-check

> [!CHECK]
> - Why does a motion that starts in an eigenvector stay on its line?
> - What do $`(1, 1)`$ and $`(1, -1)`$ mean for the two rooms?
> - When is a system stable?

## Checkpoint

Two rooms only cool down. But two weights on springs swing, and so does a bridge: [LA75](/tracks/linear-algebra/la75-why-bridges-swing).
