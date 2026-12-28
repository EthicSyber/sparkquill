---
title: "LA7: In or out?"
group: "Unit 1: Vectors and their combinations"
summary: A few row moves tell you if a vector can be mixed from others.
---
## What you'll learn

- how to test if a vector is in a span
- what the last row of the table tells you
- how to describe a whole span with an equation

## Two goals, one test

The vectors are $`\vec{u} = (1, 1, 2)`$ and $`\vec{v} = (1, -1, 0)`$. Can you mix $`(5, 1, 6)`$ from them? And $`(5, 1, 7)`$?

Put $`\vec{u}`$ and $`\vec{v}`$ into the columns and the goal at the end. First with 6:

```math
\begin{bmatrix}1 & 1 & \mid & 5 \\ 1 & -1 & \mid & 1 \\ 2 & 0 & \mid & 6\end{bmatrix}
```

Take row 1 away from row 2, and twice from row 3. Then take row 2 away from row 3:

```math
\begin{bmatrix}1 & 1 & \mid & 5 \\ 0 & -2 & \mid & -4 \\ 0 & 0 & \mid & 0\end{bmatrix}
```

The last row says $`0 = 0`$. That's fine, so there's a solution. Row 2 says $`b = 2`$, and row 1 says $`a = 3`$. Yes: $`3 \cdot (1, 1, 2) + 2 \cdot (1, -1, 0) = (5, 1, 6)`$.

Now with 7 at the end. The same moves lead to:

```math
\begin{bmatrix}1 & 1 & \mid & 5 \\ 0 & -2 & \mid & -4 \\ 0 & 0 & \mid & 1\end{bmatrix}
```

The last row says $`0 = 1`$, and that's never true. So $`(5, 1, 7)`$ isn't in the span.

> **Eliminate. If a row says "0 = something else", the goal is out of reach. If no row does, it's in the span.**

## One test for all goals

You don't have to do this again for every goal. Take $`(x, y, z)`$ at the end, and make the same moves:

```math
\begin{bmatrix}1 & 1 & \mid & x \\ 0 & -2 & \mid & y - x \\ 0 & 0 & \mid & z - x - y\end{bmatrix}
```

The last row is $`0`$ on the left, so it has to be 0 on the right as well:

```math
z = x + y
```

That's the equation of the span. $`(5, 1, 6)`$ fits, because $`5 + 1 = 6`$, and $`(5, 1, 7)`$ doesn't. You can see it without any table now.

## More vectors than you need

Is $`(3, 3)`$ in the span of $`(1, 1)`$, $`(2, 2)`$ and $`(1, 0)`$? Yes, and there's more than one way: 3 times the first one, or once the first one and once the second one. The test still works. It just doesn't end with a single solution. For "in or out", that doesn't matter: one way is enough.

> [!PITFALL]
> A row of zeros is no bad sign. $`0 = 0`$ says nothing at all. Only a zero on the left with something else on the right is bad.

> [!TIP]
> `weights([5, 1, 7], [[1, 1, 2], [1, -1, 0]])` ([try it](/math#weights%28%5B5%2C%201%2C%207%5D%2C%20%5B%5B1%2C%201%2C%202%5D%2C%20%5B1%2C%20-1%2C%200%5D%5D%29)) answers "none" if a goal is out of reach, and shows you the row that says so.

## Practice

Is the vector in the span of the others?

1. $`(4, 6)`$, with $`(2, 3)`$
2. $`(4, 7)`$, with $`(2, 3)`$
3. $`(1, 2, 3)`$, with $`(1, 0, 1)`$ and $`(0, 1, 1)`$
4. $`(1, 2, 4)`$, with $`(1, 0, 1)`$ and $`(0, 1, 1)`$
5. $`(2, 1, 0)`$, with $`(1, 1, 1)`$ and $`(0, 1, 2)`$

Now it's a bit harder.

6. For which $`k`$ is $`(3, 4, k)`$ in the span of $`(1, 0, 2)`$ and $`(0, 1, 5)`$?
7. For which $`k`$ is $`(1, k, 5)`$ in the span of $`(1, 1, 2)`$ and $`(1, -1, 0)`$?
8. The table ends with the row $`0, 0, 0 \mid 0`$. Can the goal still be reached, if no other row is bad?
9. $`(2, 3, 13)`$ is a mix of $`(1, 0, 2)`$ and $`(0, 1, 3)`$. What are the weights $`(a, b)`$?

:::solution Answers
1. Yes. It's 2 times that vector.
2. No. Twice the first place would need a 6.
3. Yes. With the weights 1 and 2, the last place is $`1 + 2 = 3`$.
4. No. The first two places need the weights 1 and 2, but then the last one is 3.
5. Yes. The weights are 2 and $`-1`$.
6. $`26`$, because the weights are 3 and 4, and $`3 \cdot 2 + 4 \cdot 5 = 26`$.
7. $`4`$, because $`z = x + y`$ has to be true.
8. Yes. $`0 = 0`$ is always true.
9. $`(2, 3)`$
:::

## Self-check

> [!CHECK]
> - Which row tells you that a goal can't be reached?
> - What does a row full of zeros tell you?
> - How do you find the equation of a span?

## Checkpoint

Sometimes one of the vectors isn't needed at all, because the others can do its job. How do you notice? [LA8](/tracks/linear-algebra/la08-one-too-many).
