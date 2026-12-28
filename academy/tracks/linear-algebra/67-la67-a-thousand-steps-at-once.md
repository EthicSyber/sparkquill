---
title: "LA67: A thousand steps at once"
group: "Unit 5: Eigenvalues"
summary: In its own directions, a machine that runs again and again only takes powers of numbers.
---
## What you'll learn

- how to find high powers of a matrix
- how to see the future of a population
- why one eigenvalue wins in the end

## The inside cancels

What's $`A`$ times $`A`$?

```math
A^2 = PDP^{-1} \, PDP^{-1} = PD^2P^{-1}
```

$`P^{-1}`$ and $`P`$ meet in the middle, and they cancel. That happens every time, so

```math
A^n = PD^nP^{-1}
```

And a power of $`D`$ is easy: each number on the diagonal gets the exponent. $`A^{1000}`$ takes no more work than $`A^2`$.

## Snails

A garden has young and grown snails. Every year, each grown snail has two young ones and lives on, and each young one grows up. If there are $`x`$ young and $`y`$ grown snails, next year there are $`2y`$ young and $`x + y`$ grown ones:

```math
M = \begin{bmatrix}0 & 2 \\ 1 & 1\end{bmatrix}
```

The trace is 1 and the determinant is $`-2`$, so the eigenvalues are 2 and $`-1`$. The directions are $`(1, 1)`$ and $`(2, -1)`$.

Somebody brings 3 grown snails. Split the start along these directions:

```math
(0, 3) = 2 \cdot (1, 1) - 1 \cdot (2, -1)
```

Now each year multiplies the first part by 2 and the second one by $`-1`$. After 10 years:

```math
2 \cdot 2^{10} \cdot (1, 1) - (-1)^{10} \cdot (2, -1) = (2046, 2049)
```

That's 4095 snails, without counting ten years one by one.

```graph
alt: The number of young and grown snails in the first five years as points: (0, 3), (6, 3), (6, 9), (18, 15) and (30, 33). They jump from one side of the dashed line y = x to the other and get closer and closer to its direction.
title: Year after year, closer to one direction
x: 0..40
y: 0..40
xstep: 10
ystep: 10
dashed line (0, 0) (1, 1)
segment (0, 3) (6, 3)
segment (6, 3) (6, 9)
segment (6, 9) (18, 15)
segment (18, 15) (30, 33)
point (0, 3) "0"
point (6, 3) "1"
point (6, 9) "2"
point (18, 15) "3"
point (30, 33) "4"
```

## The largest one wins

The part with $`(-1)^n`$ stays small, and the part with $`2^n`$ grows without end. So in the long run, only the first one counts: the number of snails doubles every year, and there are as many young as grown ones. It doesn't matter how you start.

> **In the long run, the eigenvalue with the largest size decides. Its eigenvector is the mix that you end up with.**

| Size of an eigenvalue | Its part |
|---|---|
| larger than 1 | grows without end |
| exactly 1 | stays |
| smaller than 1 | dies out |

This is how biologists find out whether a kind of animal will survive. If the largest eigenvalue is 1.02, there are 2% more every year. If it's 0.98, the animals will die out, even if there are still thousands of them today.

> [!PITFALL]
> "Largest" means the size without the sign. An eigenvalue of $`-3`$ beats one of 2. Then the numbers jump from one side to the other.

> [!TIP]
> `matpower([[0, 2], [1, 1]], n)` ([try it](/math#matpower%28%5B%5B0%2C%202%5D%2C%20%5B1%2C%201%5D%5D%2C%20n%29)) gives a formula for every year, and `[[0, 2], [1, 1]]^10` the matrix for ten.

## Practice

Four questions about the snails:

1. What are 6 young and 9 grown snails after one year? Write a pair.
2. How many snails are there after 5 years, if you start with 3 grown ones?
3. You start with 5 young and 5 grown ones. How many young ones are there after 4 years?
4. What does the ratio of young to grown snails get close to?

$`A = \begin{bmatrix}4 & 1 \\ 2 & 3\end{bmatrix}`$ stretches $`(1, 1)`$ by 5 and $`(1, -2)`$ by 2.

5. What's $`A^3`$ times $`(1, 1)`$?
6. By which number does $`A^{-1}`$ stretch $`(1, 1)`$?
7. $`(3, 0) = 2 \cdot (1, 1) + (1, -2)`$. What's $`A^2`$ times $`(3, 0)`$?

And in general:

8. The eigenvalues are 0.9 and 0.5. What happens to every start?
9. The eigenvalues are 1.02 and 0.7. By how many percent does everything grow per year in the long run?

:::solution Answers
1. $`(18, 15)`$
2. $`129`$, from 66 and 63.
3. $`80`$. This start points along the eigenvector, so it only doubles.
4. $`1`$
5. $`(125, 125)`$
6. $`\frac{1}{5}`$
7. $`(54, 42)`$, from $`50 \cdot (1, 1) + 4 \cdot (1, -2)`$.
8. It dies out. All parts shrink to zero.
9. $`2`$
:::

## Self-check

> [!CHECK]
> - Why do the inner factors of $`A^n`$ cancel?
> - Why do the snails end up with the same mix, whatever you start with?
> - Which eigenvalues make a part die out?

## Checkpoint

A very famous sequence hides in a matrix like this one, and with it a very famous number: [LA68](/tracks/linear-algebra/la68-rabbits-and-the-golden-ratio).
