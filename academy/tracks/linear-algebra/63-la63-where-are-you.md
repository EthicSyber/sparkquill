---
title: "LA63: Where are you?"
group: "Unit 4: Lengths and right angles"
summary: A few distances, a little algebra and one shadow find your place on the map.
---
## What you'll learn

- how distances turn into a linear system
- why a phone uses more satellites than it needs
- how the parts of this unit fit together

## Four towers

You're somewhere in a square field, 10 km on each side, and there's a radio tower at each corner. Your phone measures how long the signals take, and so it knows the distances. The squares of the distances are

| Tower | Square of the distance |
|---|---|
| $`(0, 0)`$ | 25 |
| $`(10, 0)`$ | 65 |
| $`(0, 10)`$ | 45 |
| $`(10, 10)`$ | 91 |

Each one is a circle:

```math
\begin{aligned}
x^2 + y^2 &= 25 \\
(x - 10)^2 + y^2 &= 65
\end{aligned}
```

That isn't linear. But take the first equation away from the second one, and the squares disappear:

```math
-20x + 100 = 40
```

So $`x = 3`$. The same with the third tower gives $`-20y + 100 = 20`$, so $`y = 4`$. And the fourth one gives $`-20x - 20y + 200 = 66`$, so $`x + y = 6.7`$.

But $`3 + 4`$ is 7, and not 6.7. The measurements aren't exact.

```graph
alt: Four towers at the corners of a square, three circles around them that almost meet in one point, and the best point (2.9, 3.9).
title: The circles nearly meet
size: equal
x: -3..13
y: -2..12
xstep: 2
ystep: 2
circle (0, 0) 5
circle (10, 0) sqrt(65)
circle (0, 10) sqrt(45)
circle (10, 10) sqrt(91)
point (0, 0)
point (10, 0)
point (0, 10)
point (10, 10)
point (2.9, 3.9) "you"
```

## You've solved this already

```math
\begin{bmatrix}1 & 0 \\ 0 & 1 \\ 1 & 1\end{bmatrix} \begin{bmatrix}x \\ y\end{bmatrix} = \begin{bmatrix}3 \\ 4 \\ 6.7\end{bmatrix}
```

That's the matrix with the two letters on a scale from [LA54](/tracks/linear-algebra/la54-no-exact-answer)! So $`2x + y = 9.7`$ and $`x + 2y = 10.7`$, and the best answer is $`x = 2.9`$ and $`y = 3.9`$. The three gaps are $`0.1`$, $`0.1`$ and $`-0.1`$.

Letters on a scale and towers in a field: the same matrix, and so the same answer. That's what makes linear algebra so useful.

## Satellites

Your phone does this with satellites. There are a few differences:

- It happens in space, so there are three letters for the place.
- Your phone's clock isn't exact enough. An error of a millionth of a second would be 300 meters. So the error of the clock becomes a **fourth letter**, and the phone needs at least four satellites.
- It usually sees ten or more. It could take four of them and ignore the rest. But with least squares, all of them help, and the errors shrink.

With 10 satellites, there are 9 linear equations for 4 letters. $`A^T A`$ is a small 4 × 4 matrix, and the phone solves it many times on your way to school.

## What this unit was about

| Question | Answer |
|---|---|
| How do you find one coordinate alone? | with right angles and a dot product |
| What's the nearest point of a space? | the projection |
| How do you get right angles? | straighten, or use mirrors |
| Which machines keep lengths? | those with $`Q^T Q = I`$ |
| What if there's no exact answer? | $`A^T A \vec{x} = A^T \vec{b}`$ |
| What if there are too many answers? | take the shortest, in the row space |
| What else can be perpendicular? | functions, sounds, pictures |

> [!PITFALL]
> If all the towers stand in one line, you can't tell which side of the line you're on. The columns of the matrix depend on each other then. A good system needs different directions, not only many measurements.

> [!TIP]
> `leastsquares([[1, 0], [0, 1], [1, 1]], [3, 4, 6.7])` ([try it](/math#leastsquares%28%5B%5B1%2C%200%5D%2C%20%5B0%2C%201%5D%2C%20%5B1%2C%201%5D%5D%2C%20%5B3%2C%204%2C%206.7%5D%29)) finds the place.

## Practice

The towers are at $`(0, 0)`$, $`(10, 0)`$ and $`(0, 10)`$.

1. The squares of the distances are 50, 90 and 30. What's $`x`$?
2. And what's $`y`$?
3. Is this exact? Does $`x^2 + y^2`$ fit the first distance?

Now towers at $`(0, 0)`$, $`(6, 0)`$ and $`(0, 8)`$.

4. The distances are 5, 5 and 5. Where are you?
5. Which linear equation do you get from $`(0, 0)`$ and $`(6, 0)`$, if the squares of the distances are 20 and 8? Solve it for $`x`$.

And the summary:

6. You use 12 satellites, and take the first equation away from the others. How many linear equations do you get?
7. How many rows does $`A^T A`$ have for the place in space and the clock?
8. $`x = 5`$, $`y = 1`$ and $`x + y = 9`$ are measured. What's the best place?
9. How many towers do you need in a plane to get two linear equations, if your clock is exact?

:::solution Answers
1. $`3`$, because $`-20x + 100 = 40`$.
2. $`6`$
3. No. $`9 + 36 = 45`$, and the first tower says 50.
4. $`(3, 4)`$
5. $`4`$, because $`-12x + 36 = 8 - 20`$.
6. $`11`$
7. $`4`$
8. $`(6, 2)`$. There are 3 too many, so 1 for each measurement.
9. $`3`$
:::

## Self-check

> [!CHECK]
> - How do the squares disappear from the equations?
> - Why does a phone need a fourth satellite?
> - Why does it help to see more satellites than you need?

## Checkpoint

That's unit 4. You can find the nearest point of any space, give a basis right angles, and answer questions that have no exact answer. The [practice deck](/decks/lengths-and-right-angles) has more problems. In the last unit, you'll look for the directions that a machine doesn't turn at all. They explain how search engines sort the web, why bridges swing, and how to find the best picture of low rank: [LA64](/tracks/linear-algebra/la64-directions-that-dont-turn).
