---
title: "LA29: Friends of friends"
group: "Unit 2: Matrices as machines"
summary: Write down who knows whom, multiply the table by itself, and it counts the ways.
---
## What you'll learn

- how to write a network as a matrix
- what its powers count
- how to find triangles in a network

## Who knows whom?

Four people, and a line between two of them means that they're friends:

```graph
alt: Four points, 1, 2, 3 and 4. Lines connect 1 and 2, 1 and 3, 2 and 3, and 3 and 4.
title: Four friends
grid: none
x: -1..6
y: -1..4
segment (0, 0) (0, 3)
segment (0, 0) (2.5, 1.5)
segment (0, 3) (2.5, 1.5)
segment (2.5, 1.5) (5, 1.5)
point (0, 3) "1"
point (0, 0) "2"
point (2.5, 1.5) "3"
point (5, 1.5) "4"
```

Write a 1 in row $`i`$ and column $`j`$ if person $`i`$ and person $`j`$ are friends, and a 0 if they aren't:

```math
A = \begin{bmatrix}0 & 1 & 1 & 0 \\ 1 & 0 & 1 & 0 \\ 1 & 1 & 0 & 1 \\ 0 & 0 & 1 & 0\end{bmatrix}
```

Friendship goes both ways, so the matrix is symmetric. The sum of a row is the number of friends: person 3 has three.

## Multiply it by itself

```math
A^2 = \begin{bmatrix}2 & 1 & 1 & 1 \\ 1 & 2 & 1 & 1 \\ 1 & 1 & 3 & 0 \\ 1 & 1 & 0 & 1\end{bmatrix}
```

What do these numbers mean? Look at row 1 and column 4. The product goes through all four people in between: is 1 a friend of person $`k`$, **and** is $`k`$ a friend of 4? Only if both are true, you get $`1 \cdot 1 = 1`$, and otherwise 0. Then all of it is added up. So the entry counts the **friends that 1 and 4 have in common**. It's one, person 3.

> **The entry of** $`A^n`$ **in row** $`i`$ **and column** $`j`$ **counts the ways from** $`i`$ **to** $`j`$ **in exactly** $`n`$ **steps.**

On the diagonal of $`A^2`$, there are the ways from a person to a friend and back. That's again the number of friends.

This is how a social network finds "people you may know". It looks for someone with a 0 in $`A`$, so not a friend yet, and with a large number in $`A^2`$, so many friends in common.

## Triangles

In $`A^3`$, the diagonal counts round trips with three steps. Such a trip is a triangle: three people who all know each other.

```math
A^3 = \begin{bmatrix}2 & 3 & 4 & 1 \\ 3 & 2 & 4 & 1 \\ 4 & 4 & 2 & 3 \\ 1 & 1 & 3 & 0\end{bmatrix}
```

The diagonal adds up to $`2 + 2 + 2 + 0 = 6`$. Each triangle gets counted 6 times, because you can start at 3 corners and walk in 2 directions. So there's exactly one triangle, and you can see it in the picture.

## One-way networks

Flights, links between websites, and "who follows whom" go in one direction. Then the row is where you start, the column is where you arrive, and the matrix usually isn't symmetric. Everything else stays the same. An airline has flights from city 1 to 2, from 1 to 3, from 2 to 3, and from 3 to 1:

```math
M = \begin{bmatrix}0 & 1 & 1 \\ 0 & 0 & 1 \\ 1 & 0 & 0\end{bmatrix}, \quad M^2 = \begin{bmatrix}1 & 0 & 1 \\ 1 & 0 & 0 \\ 0 & 1 & 1\end{bmatrix}
```

$`M + M^2`$ counts all trips with one or two flights. Where it still has a 0, you need at least three.

> [!PITFALL]
> $`A^n`$ counts walks, and a walk may use the same line twice. "1 to 2 to 1 to 2" is a walk with three steps.

> [!TIP]
> Type `[[0, 1, 1, 0], [1, 0, 1, 0], [1, 1, 0, 1], [0, 0, 1, 0]]^3` ([try it](/math#%5B%5B0%2C%201%2C%201%2C%200%5D%2C%20%5B1%2C%200%2C%201%2C%200%5D%2C%20%5B1%2C%201%2C%200%2C%201%5D%2C%20%5B0%2C%200%2C%201%2C%200%5D%5D%5E3)), and count the triangles yourself.

## Practice

Three stations lie on one line: 1 is connected to 2, and 2 to 3.

1. Write the matrix $`B`$ of this network.
2. Write $`B^2`$.
3. How many ways are there from 1 to 3 in exactly two steps?
4. How many ways are there from 1 to 3 in exactly three steps?

Now the friends and the airline from the lesson.

5. How many friends do persons 1 and 2 have in common?
6. In how many ways can you fly from city 1 to city 3 with exactly one stop in between?
7. From which city can't you get to city 2 with one or two flights?
8. Is the matrix of a network where friendship goes both ways always symmetric?
9. In a group of 5, everybody is friends with everybody else. How many friends do two of them have in common?

:::solution Answers
1. $`\begin{bmatrix}0 & 1 & 0 \\ 1 & 0 & 1 \\ 0 & 1 & 0\end{bmatrix}`$
2. $`\begin{bmatrix}1 & 0 & 1 \\ 0 & 2 & 0 \\ 1 & 0 & 1\end{bmatrix}`$
3. $`1`$
4. $`0`$. After an odd number of steps, you're always at station 2 if you start at 1.
5. $`1`$, person 3.
6. $`1`$, by way of city 2.
7. $`2`$. You can't even get from 2 back to 2: it takes three flights.
8. Yes
9. $`3`$, all the others.
:::

## Self-check

> [!CHECK]
> - What does an entry of the squared matrix count?
> - Why do you divide by 6 to count triangles?
> - When isn't the matrix of a network symmetric?

## Checkpoint

A network can also carry goods. To make steel, you need power, and to make power, you need steel. Where do you start? [LA30](/tracks/linear-algebra/la30-what-a-factory-needs).
