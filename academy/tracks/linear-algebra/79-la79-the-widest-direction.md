---
title: "LA79: The widest direction"
group: "Unit 5: Eigenvalues"
summary: Find the direction in which your data differs most, and hundreds of columns become two or three.
---
## What you'll learn

- how to find the directions that matter in a table of data
- how to draw something with a hundred dimensions
- what you've learned in this track

## Look from the right side

Hold a flat hand in front of a lamp. From one side, its shadow is a hand, and from another one, it's only a line. If you may choose one shadow of your data, choose the one in which it's **widest**, because that's where you can tell things apart.

Four students have these results in math and physics, as points:

```math
(1, 1), \quad (2, 3), \quad (3, 2), \quad (4, 4)
```

```graph
alt: Four points, (1, 1), (2, 3), (3, 2) and (4, 4), and two perpendicular arrows from their mean at (2.5, 2.5). The long one points along (1, 1), the short one along (1, -1).
title: Where are the points widest?
size: equal
x: 0..6
y: 0..5
xstep: 1
ystep: 1
scatter (1, 1) (2, 3) (3, 2) (4, 4)
vector (2.5, 2.5) (2.5 + sqrt(3/2), 2.5 + sqrt(3/2)) "first"
vector (2.5, 2.5) (2.5 + sqrt(1/6), 2.5 - sqrt(1/6)) "second"
```

## Three steps

1. **Take away the mean** $`(2.5, 2.5)`$ from each point. Write what's left into the rows of a matrix $`X`$.
2. **Find the covariances.** For $`n`$ points, that's

```math
C = \frac{1}{n - 1} X^T X = \begin{bmatrix}\frac{5}{3} & \frac{4}{3} \\ \frac{4}{3} & \frac{5}{3}\end{bmatrix}
```

3. **Find the eigenvectors of** $`C`$. It's symmetric, so they're perpendicular.

Why? The variance of the shadows on a unit vector $`\vec{w}`$ is $`\vec{w}^T C \vec{w}`$. That's a quadratic form, and in [LA73](/tracks/linear-algebra/la73-bowls-and-saddles), you saw that it's largest in the direction of the largest eigenvalue. Here the eigenvalues are 3 for $`(1, 1)`$ and $`\frac{1}{3}`$ for $`(1, -1)`$.

The first direction says "good at both", and it holds

```math
\frac{3}{3 + \frac{1}{3}} = 0.9
```

so 90% of all the differences. The second one says "better at math than at physics", and it holds only 10%. If you want to keep one number for each student instead of two, you know which one.

This is **principal component analysis**, or PCA.

## With a hundred columns

With two columns, you could have seen it in the picture. But with a hundred, nobody can draw the points. PCA finds the two widest directions, and then you can:

- From 3000 Europeans, half a million places in their genes were measured. The two widest directions, drawn as a picture, look like a **map of Europe**.
- 64 × 64 dots of a face are 4096 numbers. About a hundred directions are enough to tell people apart.
- From the inside of a language model, PCA draws pictures in which words with a similar meaning are close together.

> [!PITFALL]
> PCA looks at the size of the numbers. If one column is in millimeters and another one in kilometers, the millimeters win, and it means nothing. So divide each column by its standard deviation first, if the units are different.

> [!NOTE]
> The first direction isn't the best line from [LA55](/tracks/linear-algebra/la55-the-best-line). That one measures the gaps straight up, because it wants to predict $`y`$. PCA measures them perpendicular to the line, and it treats all the columns the same.

> [!TIP]
> `pca([1, 1], [2, 3], [3, 2], [4, 4])` ([try it](/math#pca%28%5B1%2C%201%5D%2C%20%5B2%2C%203%5D%2C%20%5B3%2C%202%5D%2C%20%5B4%2C%204%5D%29)) does all the steps and says how much each direction holds.

## What this unit was about

| Question | Answer |
|---|---|
| Which directions doesn't a machine turn? | the eigenvectors |
| How do you find them? | $`\det(A - \lambda I) = 0`$ |
| What happens after many steps? | the largest eigenvalue wins |
| Where does everything settle down? | at the eigenvector for 1 |
| What if there are no real ones? | then it turns |
| Which matrices are always fine? | the symmetric ones |
| What works for every matrix? | $`A = USV^T`$ |

And the whole track in five lines:

1. **Vectors** can be added and stretched, and that's all you need to mix anything.
2. **Matrices** are machines that respect these mixes.
3. **Spaces and bases** say what gets lost, what can come out, and which words describe it best.
4. **Right angles** make everything short: shadows, best answers, sounds and pictures.
5. **Eigenvalues** show what a machine really does, when it runs again and again.

## Practice

Take the points $`(0, 1)`$, $`(2, 3)`$ and $`(4, 2)`$.

1. What's their mean?
2. What's the variance of the first column? Divide by $`n - 1`$.
3. What's the covariance of the two columns?

The covariance matrix of some data is $`\begin{bmatrix}5 & 2 \\ 2 & 2\end{bmatrix}`$.

4. What's the first direction?
5. What's the variance along it?
6. How many percent does it hold? Round to one decimal.

And a few more:

7. The eigenvalues of a covariance matrix are 8, 1.5 and 0.5. How many percent do the first two hold together?
8. All the points are on one line. What's the variance along the second direction?
9. A table has 1000 rows and 50 columns. You keep 3 directions. How many coordinates do you keep for all the rows together?

:::solution Answers
1. $`(2, 2)`$
2. $`4`$, from $`\frac{4 + 0 + 4}{2}`$.
3. $`1`$, from $`\frac{2 + 0 + 0}{2}`$.
4. $`(2, 1)`$ or any multiple of it.
5. $`6`$
6. $`85.7`$, from $`\frac{6}{7}`$.
7. $`95`$
8. $`0`$
9. $`3000`$ instead of 50,000.
:::

## Self-check

> [!CHECK]
> - Why do you take away the mean first?
> - Why is the widest direction an eigenvector?
> - When should you change the units of the columns?

## Checkpoint

That's the end of the track. You started with a list of numbers, and now you know how the web is sorted, why bridges swing, how a phone knows where it is, and how to squeeze a photo. The [practice deck](/decks/eigenvalues) and the [endless practice](/decks/generate:eigenvalues) have more problems for this unit, and in the [Linear algebra quiz](/decks/linear-algebra-quiz), you can test yourself on everything.
