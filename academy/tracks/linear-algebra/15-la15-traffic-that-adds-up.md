---
title: "LA15: Traffic that adds up"
group: "Unit 1: Vectors and their combinations"
summary: Four one-way streets show what endlessly many solutions look like.
---
## What you'll learn

- how to turn a network into a system of equations
- what all solutions of a system look like
- how the parts of this unit fit together

## Four one-way streets

A block of houses has four corners, $`A`$, $`B`$, $`C`$ and $`D`$, and one-way streets lead around it: from $`A`$ to $`B`$ to $`C`$ to $`D`$ and back to $`A`$. Sensors on the outer roads count the cars per hour. At $`A`$, 300 cars come in. At $`B`$, 100 leave, at $`C`$, 250 leave, and at $`D`$, 50 come in.

```graph
alt: A square with the corners A at the bottom left, B at the bottom right, C at the top right and D at the top left. Arrows lead around it, with the letters w, x, y and z. 300 cars come in at A and 50 at D, and 100 leave at B and 250 at C.
title: Cars per hour
grid: none
x: -3.4..7.4
y: -1..5.2
vector (0, 0) (4, 0) "w"
vector (4, 0) (4, 4) "x"
vector (4, 4) (0, 4) "y"
vector (0, 4) (0, 0) "z"
vector (-3, 0) (-0.3, 0) "300"
vector (4.3, 0) (7, 0) "100"
vector (4.3, 4) (7, 4) "250"
vector (-3, 4) (-0.3, 4) "50"
text (0.4, 0.45) "A"
text (3.4, 0.45) "B"
text (3.4, 3.4) "C"
text (0.4, 3.4) "D"
```

How many cars drive on the four streets? Nobody counts them. But cars don't disappear, so at each corner, **what comes in goes out**:

```math
\begin{aligned}
z + 300 &= w \\
w &= x + 100 \\
x &= y + 250 \\
y + 50 &= z
\end{aligned}
```

## Solve it

Start with $`z`$. Then $`w = z + 300`$, $`x = w - 100 = z + 200`$ and $`y = x - 250 = z - 50`$. The last equation says $`z = z`$, so it's always true. One letter is free:

```math
(w, x, y, z) = (300, 200, -50, 0) + z \cdot (1, 1, 1, 1)
```

Look at the two parts.

- $`(300, 200, -50, 0)`$ is **one** solution, the one with $`z = 0`$.
- $`(1, 1, 1, 1)`$ is one car that drives around the block forever. It changes no count at any corner, so you can add it as often as you like.

> **All solutions of a system are one solution plus every mix that gives zero.**

This is true for every system, however large. If two solutions both hit the goal, their difference gives $`\vec{0}`$, so it's a relation between the columns. If the columns are independent, there's no such mix except the zeros, and there's only one solution.

As a picture, all solutions together form a line here. It has the direction $`(1, 1, 1, 1)`$, but it doesn't go through the origin. It's a span that somebody has moved away.

## What the formula tells the town

A negative number would mean that cars drive the wrong way down a one-way street. So $`y = z - 50`$ must not be negative, and $`z`$ is at least 50.

- The street $`z`$ always has at least 50 cars per hour. It can't be closed for repairs.
- The street $`w`$ always has 300 more than $`z`$, so at least 350. It's the busiest one.
- One more sensor is enough. As soon as you know one of the four numbers, you know all of them.

> [!NOTE]
> Water in pipes, electric current in wires and money between accounts work in the same way: what goes into a node comes out again. For currents, that's Kirchhoff's law.

> [!TIP]
> `gauss(z + 300 = w, w = x + 100, x = y + 250, y + 50 = z)` ([try it](/math#gauss%28z%20%2B%20300%20%3D%20w%2C%20w%20%3D%20x%20%2B%20100%2C%20x%20%3D%20y%20%2B%20250%2C%20y%20%2B%2050%20%3D%20z%29)) finds all solutions, and says which letter is free.

## The unit on one page

| Question | Test |
|---|---|
| Is a goal in the span? | no row says "0 = something else" |
| Are the vectors independent? | every column has a leading number |
| How many dimensions does the span have? | count the leading numbers |
| How far apart, how alike? | length of the difference, cosine |

## Practice

1. In the town, $`z = 120`$. Write $`(w, x, y, z)`$.
2. The sensor on the street $`x`$ counts 270 cars. How large is $`z`$?
3. How many cars are on the street $`w`$ if $`y = 0`$?
4. All solutions of a system are $`(1, 4, 0) + t \cdot (2, -1, 1)`$. Which one belongs to $`t = 3`$?
5. Is $`(5, 2, 2)`$ one of the solutions in problem 4?
6. Two solutions of a system are $`(3, 1, 5)`$ and $`(1, 1, 2)`$. Which mix that gives zero do you get from them? Subtract the second from the first.
7. The columns of a system are independent, and $`(2, 0, 7)`$ is a solution. How many other solutions are there?
8. At a crossing, 80 and 45 cars come in, and 60 and $`x`$ go out. What's $`x`$?
9. $`x + y = 10`$ has one solution $`(10, 0)`$. All of them are $`(10, 0) + t \cdot (1, k)`$. What's $`k`$?

:::solution Answers
1. $`(420, 320, 70, 120)`$
2. $`70`$
3. $`350`$, because then $`z = 50`$.
4. $`(7, 1, 3)`$
5. Yes. It belongs to $`t = 2`$.
6. $`(2, 0, 3)`$
7. $`0`$
8. $`65`$
9. $`-1`$. If $`x`$ gets larger by 1, then $`y`$ gets smaller by 1.
:::

## Self-check

> [!CHECK]
> - What are the two parts of the set of all solutions?
> - What does (1, 1, 1, 1) mean in the town?
> - Why is one more sensor enough?

## Checkpoint

That's unit 1. You can mix vectors, find the weights, see what can be reached, and compare lists of any length. The [practice deck](/decks/vectors-and-combinations) has more problems. In the next unit, matrices take vectors and turn them into others: machines that you can chain, take apart and run backwards. The first one works in a kitchen: [LA16](/tracks/linear-algebra/la16-a-machine-for-vectors).
