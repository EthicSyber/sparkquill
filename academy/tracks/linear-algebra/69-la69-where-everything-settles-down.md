---
title: "LA69: Where everything settles down"
group: "Unit 5: Eigenvalues"
summary: If things only move around, the shares get closer and closer to an eigenvector with the eigenvalue 1.
---
## What you'll learn

- how to describe moves with shares in a matrix
- how to find the state that doesn't change any more
- how fast everything gets there

## Bikes on the move

A town has 30 bikes for rent, and two stations. Every day, 10% of the bikes from station A end up at B, and 20% of the bikes from B end up at A. The rest stay.

```math
M = \begin{bmatrix}0.9 & 0.2 \\ 0.1 & 0.8\end{bmatrix}
```

The first column says where the bikes from A go, and the second one where those from B go. No bike gets lost, so **each column adds up to 1**. Such a matrix belongs to a **Markov chain**, named after Andrey Markov.

In the beginning, all the bikes are at A:

```math
(30, 0) \to (27, 3) \to (24.9, 5.1) \to (23.43, 6.57) \to \ldots
```

Where does this lead?

## The state that stays

You're looking for a vector that the machine leaves as it is, so $`M\vec{s} = 1 \cdot \vec{s}`$. That's an eigenvector with the eigenvalue 1! Take 1 away on the diagonal:

```math
M - I = \begin{bmatrix}-0.1 & 0.2 \\ 0.1 & -0.2\end{bmatrix}
```

It sends $`(2, 1)`$ to zero. So there are twice as many bikes at A as at B: 20 and 10. As shares, that's $`\left(\frac{2}{3}, \frac{1}{3}\right)`$, the **steady state**.

Is there always such a state? Yes. If each column of $`M`$ adds up to 1, then each column of $`M - I`$ adds up to 0. So its rows depend on each other, and it loses a direction.

In the steady state, bikes still move. But as many come as go: 10% of 20 and 20% of 10 are both 2.

## How fast?

The trace is 1.7, so the other eigenvalue is 0.7. Its direction is $`(1, -1)`$: what's too much at A is missing at B. Split the start:

```math
(30, 0) = (20, 10) + 10 \cdot (1, -1)
```

Each day, the second part shrinks to 70%, and the first part stays:

```math
(20, 10) + 10 \cdot 0.7^n \cdot (1, -1)
```

```graph
alt: Two curves over the days. The bikes at A fall from 30 towards 20, and the bikes at B rise from 0 towards 10.
title: The bikes at both stations, day by day
x: 0..14
y: 0..32
xstep: 2
ystep: 5
slider a = 30 (0..30 step 5)
y = 20 + (a - 20)*0.7^x for 0..14
y = 10 - (a - 20)*0.7^x for 0..14
dashed segment (0, 20) (14, 20)
dashed segment (0, 10) (14, 10)
text (12, 22) "station A"
text (12, 12) "station B"
```

Move the slider. Whatever you start with, it ends the same way. The machine forgets its beginning.

## When it doesn't settle down

- **Two islands**: if nothing ever moves between two groups, each has its own steady state, and the end depends on the start.
- **A clock**: $`\begin{bmatrix}0 & 1 \\ 1 & 0\end{bmatrix}`$ sends everything from A to B and back, for ever. Its eigenvalues are 1 and $`-1`$, and the part with $`-1`$ never gets smaller.

But if after some number of steps you can get from everywhere to everywhere, both problems are gone: all other eigenvalues are smaller than 1 in size.

> [!NOTE]
> Weather, board games, waiting lines, how genes change, the next word in a sentence: whenever the next step depends only on where you are now, there's a Markov chain. Markov himself counted vowels and consonants in a poem by Pushkin in 1913.

> [!PITFALL]
> Many books write the shares into the **rows**. Then the rows add up to 1, and the vector stands on the left. Look at which one adds up to 1 before you start.

> [!TIP]
> `steady([[0.9, 0.2], [0.1, 0.8]])` ([try it](/math#steady%28%5B%5B0.9%2C%200.2%5D%2C%20%5B0.1%2C%200.8%5D%5D%29)) finds the shares and says whether everything settles down.

## Practice

Use the bikes.

1. All 30 bikes are at B. How many are at each station one day later?
2. What does $`M`$ make of $`(20, 10)`$?
3. You start with 30 bikes at A. How many are at A after 3 days? Round to two decimals.

In a second town, $`M = \begin{bmatrix}0.7 & 0.2 \\ 0.3 & 0.8\end{bmatrix}`$.

4. What's the second eigenvalue?
5. What are the shares in the steady state?

And a few more:

6. After a sunny day, it's sunny again with a chance of 80%. After a rainy day, it's sunny with a chance of 40%. On which share of all days is the sun out?
7. The second column of such a matrix is $`(x, 0.5, 0.2)`$. What's $`x`$?
8. $`M = \begin{bmatrix}1 & 0.1 \\ 0 & 0.9\end{bmatrix}`$. What's the steady state?
9. Which matrix settles down faster, one with the second eigenvalue 0.9 or one with 0.2?

:::solution Answers
1. $`(6, 24)`$
2. $`(20, 10)`$, the same again.
3. $`23.43`$, from $`20 + 10 \cdot 0.7^3`$.
4. $`0.5`$, because the trace is 1.5.
5. $`(0.4, 0.6)`$
6. $`\frac{2}{3}`$, because $`0.2x = 0.4y`$.
7. $`0.3`$
8. $`(1, 0)`$. Whoever is at the first place never leaves.
9. The one with 0.2. Its rest shrinks to a fifth in each step.
:::

## Self-check

> [!CHECK]
> - What do the columns of such a matrix say?
> - Why is 1 always an eigenvalue?
> - What does the second eigenvalue tell you?

## Checkpoint

In 1998, two students used this idea to sort the whole web: [LA70](/tracks/linear-algebra/la70-sort-the-web).
