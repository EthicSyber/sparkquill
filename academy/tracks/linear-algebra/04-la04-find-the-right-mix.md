---
title: "LA4: Find the right mix"
group: "Unit 1: Vectors and their combinations"
summary: You know where you want to go. How much of each arrow takes you there?
---
## What you'll learn

- how to find the weights of a mix
- why this is a system of equations
- how to see the weights in a picture

## How many bars, how many shakes?

After a hard training, you want exactly 80 g of carbohydrates and 90 g of protein. A bar is $`(20, 10)`$, and a shake is $`(10, 30)`$. How many of each?

```math
a \cdot (20, 10) + b \cdot (10, 30) = (80, 90)
```

It's one equation between vectors, so it's one equation for each place:

```math
\begin{aligned}
20a + 10b &= 80 \\
10a + 30b &= 90
\end{aligned}
```

That's a system with two letters, and you've solved those since [AL18](/tracks/algebra/al18-substitution). The first equation, divided by 10, says $`2a + b = 8`$, so $`b = 8 - 2a`$. Put that into the second one, divided by 10:

```math
a + 3(8 - 2a) = 9
```

So $`24 - 5a = 9`$, and $`a = 3`$. Then $`b = 8 - 2 \cdot 3 = 2`$. You need 3 bars and 2 shakes.

> **Looking for the weights of a mix means solving a system of equations. Each place gives one equation, and each vector gives one letter.**

## See it

Divide everything by 10, and draw it. Take $`\vec{u} = (2, 1)`$, $`\vec{v} = (1, 3)`$ and the goal $`(8, 9)`$. Find out with the sliders how to get there:

```graph
alt: The grid of the arrows u to (2, 1) and v to (1, 3), and a goal at (8, 9). Sliders choose the weights a and b, and a dashed path shows where they lead.
title: Reach the goal
size: equal
x: -2..11
y: -1..11
xstep: 1
ystep: 1
slider a = 1 (-1..5 step 0.5)
slider b = 1 (-1..4 step 0.5)
lattice (2, 1) (1, 3)
vector (0, 0) (2, 1) "u"
vector (0, 0) (1, 3) "v"
dashed segment (0, 0) (2*a, a)
dashed segment (2*a, a) (2*a + b, a + 3*b)
point (2*a + b, a + 3*b)
point (8, 9) "goal"
```

In the tilted grid, the goal is 3 boxes along $`\vec{u}`$ and 2 boxes along $`\vec{v}`$. You can simply count them.

## With more places

It works the same way in space. Which mix of $`(1, 0, 1)`$, $`(0, 1, 1)`$ and $`(1, 1, 0)`$ gives $`(5, 4, 3)`$?

```math
\begin{aligned}
a + c &= 5 \\
b + c &= 4 \\
a + b &= 3
\end{aligned}
```

Write the numbers as a table, as in [PC28](/tracks/precalculus/pc28-only-the-numbers). Look closely: the vectors are the **columns** of the table, and the goal is the last column.

```math
\begin{bmatrix}1 & 0 & 1 & \mid & 5 \\ 0 & 1 & 1 & \mid & 4 \\ 1 & 1 & 0 & \mid & 3\end{bmatrix}
```

Take row 1 away from row 3, and then row 2 as well. That leaves $`-2c = -6`$, so $`c = 3`$. Then $`b = 1`$ and $`a = 2`$. Check it: $`2 \cdot (1, 0, 1) + 1 \cdot (0, 1, 1) + 3 \cdot (1, 1, 0) = (5, 4, 3)`$.

> **Put the vectors into the columns, and the goal into the last column. Then eliminate.**

> [!PITFALL]
> If you write the vectors as rows, you solve another problem. One letter belongs to one vector, so one vector is one column.

> [!TIP]
> `weights([80, 90], [[20, 10], [10, 30]])` ([try it](/math#weights%28%5B80%2C%2090%5D%2C%20%5B%5B20%2C%2010%5D%2C%20%5B10%2C%2030%5D%5D%29)) does it with all steps. The goal comes first.

## Practice

Find the weights $`(a, b)`$.

1. $`a \cdot (1, 0) + b \cdot (0, 1) = (6, -5)`$
2. $`a \cdot (1, 1) + b \cdot (1, -1) = (7, 3)`$
3. $`a \cdot (1, 2) + b \cdot (3, 1) = (9, 8)`$
4. $`a \cdot (2, 3) + b \cdot (1, 2) = (1, 0)`$
5. $`a \cdot (4, 1) + b \cdot (2, 3) = (3, 2)`$

And now with a story, or with one more vector.

6. Metal A is 90% copper and 10% zinc, and metal B is 60% copper and 40% zinc. You want 72 kg of copper and 28 kg of zinc. How many kilograms $`(a, b)`$ of each do you melt together?
7. Which weights $`(a, b, c)`$ mix $`(6, 5, 2)`$ from $`(1, 0, 0)`$, $`(1, 1, 0)`$ and $`(1, 1, 1)`$?
8. How many equations and how many letters does the search for the weights have, if there are 3 vectors with 5 components each? Write (equations, letters).

:::solution Answers
1. $`(6, -5)`$
2. $`(5, 2)`$
3. $`(3, 2)`$
4. $`(2, -3)`$
5. $`(\frac{1}{2}, \frac{1}{2})`$
6. $`(40, 60)`$, because $`0.9 \cdot 40 + 0.6 \cdot 60 = 72`$ and $`0.1 \cdot 40 + 0.4 \cdot 60 = 28`$.
7. $`(1, 3, 2)`$. The last place says $`c = 2`$, the middle one $`b = 3`$.
8. $`(5, 3)`$
:::

## Self-check

> [!CHECK]
> - What does each row of the table stand for, and what does each column stand for?
> - Where do the vectors go, into the rows or into the columns?
> - How can you see the weights in a drawing?

## Checkpoint

You've solved a system of equations, and at the same time you've looked for a mix of arrows. So there are two pictures of the same thing: [LA5](/tracks/linear-algebra/la05-two-pictures-of-one-system).
