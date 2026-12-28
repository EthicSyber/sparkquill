---
title: "LA58: The shortest answer"
group: "Unit 4: Lengths and right angles"
summary: If many answers are right, one of them wastes nothing.
---
## What you'll learn

- how to choose one of endlessly many solutions
- why the shortest one is a mix of the rows
- what a robot arm has to do with it

## Many ways to be right

$`x + 2y + 2z = 9`$ is one equation with three letters. $`(9, 0, 0)`$ solves it, and $`(1, 4, 0)`$, and endlessly many others. They form a plane. If all of them are right, which one do you take?

Often, the shortest one. Say the three letters are the forces of three motors that move an arm together. Each of the solutions does the job, but large forces need energy. The one with the smallest sum of squares wastes the least.

And you know where it is: the point of the plane that's nearest to the origin. The way there is perpendicular to the plane, so it points along $`(1, 2, 2)`$. Which multiple solves the equation?

```math
t \cdot (1 + 4 + 4) = 9
```

So $`t = 1`$, and the shortest solution is $`(1, 2, 2)`$. Its length is 3. The others are longer: $`(9, 0, 0)`$ has the length 9, and $`(1, 4, 0)`$ has $`\sqrt{17}`$.

## Look at the rows

Remember the four rooms from [LA38](/tracks/linear-algebra/la38-four-rooms). Each vector splits into a part in the row space and a part in the nullspace, and the two are perpendicular. The machine only sees the first part. The second one changes nothing about the result, and it only makes the vector longer.

> **The shortest solution is the one in the row space. It has no part in the nullspace.**

So look for a mix of the rows. A mix of the rows is $`A^T \vec{t}`$, with a weight in $`\vec{t}`$ for each row. Put that in:

```math
A A^T \vec{t} = \vec{b}, \quad \vec{x} = A^T \vec{t}
```

*Find the shortest solution of* $`x + y = 3`$ *and* $`y + z = 3`$. The dot products of the rows give

```math
A A^T = \begin{bmatrix}1 & 1 & 0 \\ 0 & 1 & 1\end{bmatrix} \begin{bmatrix}1 & 0 \\ 1 & 1 \\ 0 & 1\end{bmatrix} = \begin{bmatrix}2 & 1 \\ 1 & 2\end{bmatrix}
```

From $`2s + t = 3`$ and $`s + 2t = 3`$, you get $`s = t = 1`$. So $`\vec{x} = (1, 1, 0) + (0, 1, 1) = (1, 2, 1)`$.

Check it with the nullspace. It's spanned by $`(1, -1, 1)`$, and $`1 - 2 + 1 = 0`$. That's a right angle.

## Compare the two worlds

| | Too many equations | Too few equations |
|---|---|---|
| Exact solutions | usually none | endlessly many |
| What gets small | the gap | the answer itself |
| Where you drop | $`\vec{b}`$ onto the columns | $`\vec{x}`$ onto the rows |
| What you solve | $`A^T A \vec{x} = A^T \vec{b}`$ | $`A A^T \vec{t} = \vec{b}`$ |

## Both at once

Some systems have no exact solution **and** many best ones, because their columns depend on each other. Then do both: first find the smallest gap, and among all the answers with this gap, take the shortest one. That's always exactly one vector. The machine that finds it for every $`\vec{b}`$ is called the **pseudoinverse** of $`A`$. If $`A`$ has an inverse, it's just that.

*Take* $`x + 2y = 1`$ *and* $`2x + 4y = 1`$. They contradict each other. The best that $`x + 2y`$ can be is 0.6: then the gaps are $`0.4`$ and $`-0.2`$. And the shortest way to get $`x + 2y = 0.6`$ is a multiple of $`(1, 2)`$, so $`0.12 \cdot (1, 2) = (0.12, 0.24)`$.

> [!PITFALL]
> "Shortest" means the smallest sum of **squares**. It spreads the work over all the letters. If you'd rather have as many zeros as possible, you need another method.

> [!TIP]
> `shortest([[1, 2, 2]], [9])` ([try it](/math#shortest%28%5B%5B1%2C%202%2C%202%5D%5D%2C%20%5B9%5D%29)) works for every matrix, whether there are too many equations or too few.

## Practice

What's the shortest solution?

1. $`x + y = 6`$
2. $`3x + 4y = 50`$
3. $`2x - y + 2z = 18`$
4. $`x + y + z + w = 20`$

And then:

5. How long is the shortest solution of $`3x + 4y = 50`$?
6. $`(5, 1, 0)`$ solves a system, and $`(1, -1, 0)`$ spans the nullspace. What's the shortest solution?
7. What's the shortest solution of $`x + z = 4`$ and $`y = 3`$?
8. The columns of $`A`$ are independent. How many solutions of $`A\vec{x} = \vec{b}`$ can there be, at most?
9. Is $`(2, 2, 2)`$ the shortest solution of $`x + 2y + 3z = 12`$?

:::solution Answers
1. $`(3, 3)`$
2. $`(6, 8)`$, because $`t \cdot 25 = 50`$.
3. $`(4, -2, 4)`$
4. $`(5, 5, 5, 5)`$
5. $`10`$
6. $`(3, 3, 0)`$. Take the shadow on $`(1, -1, 0)`$ away.
7. $`(2, 3, 2)`$
8. $`1`$
9. No. It isn't a multiple of $`(1, 2, 3)`$.
:::

## Self-check

> [!CHECK]
> - Why does the shortest solution have no part in the nullspace?
> - What gets small in a system with too many equations, and what in one with too few?
> - What does the pseudoinverse do?

## Checkpoint

Computers don't like to take shadows away. They prefer mirrors: [LA59](/tracks/linear-algebra/la59-one-mirror-for-a-column).
