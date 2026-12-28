---
title: "LA68: Rabbits and the golden ratio"
group: "Unit 5: Eigenvalues"
summary: A matrix turns the Fibonacci numbers into a formula, and the golden ratio is its eigenvalue.
---
## What you'll learn

- how to write a sequence as a matrix
- where the golden ratio comes from
- how to find a formula for other sequences like this

## Each one is the sum of two

```math
0, \; 1, \; 1, \; 2, \; 3, \; 5, \; 8, \; 13, \; 21, \; 34, \; 55, \ldots
```

In the **Fibonacci sequence**, each number is the sum of the two before it. Leonardo of Pisa, who was called Fibonacci, wrote about it in 1202, in a puzzle with rabbits. In India, it had been known for much longer, from counting rhythms.

What's the 100th number? You'd need all the ones before it. Or a matrix.

## Two numbers at a time

You need two neighbors to go on. So put them into a vector, and look for the machine that moves one step forward:

```math
\begin{bmatrix}0 & 1 \\ 1 & 1\end{bmatrix} \begin{bmatrix}5 \\ 8\end{bmatrix} = \begin{bmatrix}8 \\ 13\end{bmatrix}
```

The first row says "the second one moves up", and the second row says "add both". Its characteristic equation is

```math
\lambda^2 - \lambda - 1 = 0
```

The two solutions are

```math
\varphi = \frac{1 + \sqrt{5}}{2} \approx 1.618, \quad \psi = \frac{1 - \sqrt{5}}{2} \approx -0.618
```

$`\varphi`$ is the **golden ratio**, the number that you know from the regular pentagon. The eigenvector for it is $`(1, \varphi)`$, because in this direction, the next number is $`\varphi`$ times the one before.

```graph
alt: Pairs of neighbors in the Fibonacci sequence as points: (1, 1), (1, 2), (2, 3), (3, 5), (5, 8) and (8, 13). They get closer and closer to the line y = 1.618x.
title: Neighbors on their way to the golden direction
x: 0..9
y: 0..14
xstep: 1
ystep: 2
y = (1 + sqrt(5))/2*x
point (1, 1)
point (1, 2)
point (2, 3)
point (3, 5)
point (5, 8)
point (8, 13)
```

## The formula

The start $`(0, 1)`$ is a mix of both directions, and its weights are $`\frac{1}{\sqrt{5}}`$ and $`-\frac{1}{\sqrt{5}}`$. So for every $`n`$:

```math
F_n = \dfrac{\varphi^n - \psi^n}{\sqrt{5}}
```

Whole numbers, made from roots! All the roots cancel in the end.

$`\psi`$ is smaller than 1 in size, so its part dies out. It's so small that you can just leave it out and round:

```math
\dfrac{\varphi^{10}}{\sqrt{5}} \approx 55.0036
```

And $`F_{10} = 55`$.

## Other sequences

The same thing works whenever each number is a mix of the two before it. Take $`a_{n+1} = a_n + 2a_{n-1}`$ with $`a_0 = 0`$ and $`a_1 = 1`$:

```math
0, \; 1, \; 1, \; 3, \; 5, \; 11, \; 21, \; 43, \ldots
```

The matrix is $`\begin{bmatrix}0 & 1 \\ 2 & 1\end{bmatrix}`$, and $`\lambda^2 - \lambda - 2 = 0`$ gives 2 and $`-1`$. So the formula has the form $`a_n = p \cdot 2^n + q \cdot (-1)^n`$. From $`p + q = 0`$ and $`2p - q = 1`$, you get

```math
a_n = \frac{2^n - (-1)^n}{3}
```

You don't even have to write the matrix. $`a_{n+1} = b a_n + c a_{n-1}`$ always leads to $`\lambda^2 = b\lambda + c`$.

> [!NOTE]
> The golden ratio is said to be everywhere: in shells, in temples, in beautiful faces. Most of that isn't true when you measure it. But in sunflowers and pine cones, you can really count spirals that are Fibonacci numbers, because each new seed grows in the largest gap.

> [!PITFALL]
> A sequence with $`a_{n+1} = 2a_n - a_{n-1}`$ gives $`\lambda^2 - 2\lambda + 1 = 0`$, so 1 comes twice. There's only one direction then, and the formula is different: $`a_n = p + qn`$.

> [!TIP]
> `matpower([[0, 1], [2, 1]], n)` ([try it](/math#matpower%28%5B%5B0%2C%201%5D%2C%20%5B2%2C%201%5D%5D%2C%20n%29)) finds the formula for the second sequence. It's the number at the top right. And `iterate(a + b, [a, b], [0, 1], 10)` ([try it](/math#iterate%28a%20%2B%20b%2C%20%5Ba%2C%20b%5D%2C%20%5B0%2C%201%5D%2C%2010%29)) lists the Fibonacci numbers.

## Practice

1. What does $`\begin{bmatrix}0 & 1 \\ 1 & 1\end{bmatrix}`$ make of $`(13, 21)`$?
2. What's the sum of $`\varphi`$ and $`\psi`$?
3. What's their product?
4. What's $`\varphi^2`$, rounded to three decimals?
5. $`\frac{\varphi^{12}}{\sqrt{5}} \approx 144.001`$. What's $`F_{12}`$?

A sequence starts with $`a_0 = 0`$ and $`a_1 = 1`$, and $`a_{n+1} = 3a_n - 2a_{n-1}`$.

6. What's $`a_3`$?
7. What's the larger eigenvalue?
8. What's the formula for $`a_n`$?

And one more:

9. $`a_{n+1} = a_n + 6a_{n-1}`$. By which factor does the sequence grow in the long run?

:::solution Answers
1. $`(21, 34)`$
2. $`1`$, the trace.
3. $`-1`$, the determinant.
4. $`2.618`$. It's exactly $`\varphi + 1`$.
5. $`144`$
6. $`7`$, from 0, 1, 3, 7.
7. $`2`$. The other one is 1.
8. $`2^n - 1`$
9. $`3`$, because $`\lambda^2 - \lambda - 6 = (\lambda - 3)(\lambda + 2)`$.
:::

## Self-check

> [!CHECK]
> - Why does the vector need two numbers of the sequence?
> - Why can you leave out $`\psi^n`$ and round?
> - How do you get from the rule of a sequence to its eigenvalues?

## Checkpoint

Rabbits and snails grow without end. But often nothing is added and nothing gets lost, it only moves around. Where does it end up? [LA69](/tracks/linear-algebra/la69-where-everything-settles-down)
