---
title: "TR59: Add arrows, stretch arrows"
group: "Unit 6: Vectors and polar form"
summary: First one move, then the other. What's the short way?
---
## What you'll learn

- how to add and subtract vectors, in a drawing and with numbers
- what a number does to a vector
- how to get an arrow of any length in a given direction

## One after the other

Walk $`\vec{a} = (4, 1)`$, and from there $`\vec{b} = (1, 3)`$. In total, you went 5 to the right and 4 up. That's the **sum**:

```math
(4, 1) + (1, 3) = (5, 4)
```

> **Add vectors part by part. In a drawing, put the start of the second arrow at the tip of the first one.**

```graph
alt: Two arrows a and b from the origin, and their sum. Dashed copies of both complete a parallelogram, and the sum is its diagonal. The tips A and B can be moved.
title: Two ways to the same corner
x: -4..8
y: -3..6
xstep: 1
ystep: 1
size: equal
point O = (0, 0)
drag A = (4, 1) step 1
drag B = (1, 3) step 1
vector O A "a"
vector O B "b"
vector O (A_x + B_x, A_y + B_y) "a + b"
dashed segment A (A_x + B_x, A_y + B_y)
dashed segment B (A_x + B_x, A_y + B_y)
show "length of a" = dist(O, A)
show "length of b" = dist(O, B)
show "length of a + b" = sqrt((A_x + B_x)^2 + (A_y + B_y)^2)
```

The drawing shows a **parallelogram**. First $`\vec{a}`$ and then $`\vec{b}`$, or the other way around, you end up at the same corner. So $`\vec{a} + \vec{b} = \vec{b} + \vec{a}`$.

> [!PITFALL]
> You can't add the lengths. Here they're about 4.12 and 3.16, but the sum is only 6.40 long. The lengths only add up if both arrows point in the same direction. Otherwise it's a detour, and the straight way is shorter.

## Longer, shorter, backwards

Three times the same move is one move, three times as long. A number in front of a vector multiplies **both** components:

```math
3 \cdot (2, -1) = (6, -3)
```

- A number larger than 1 makes the arrow longer, and one between 0 and 1 makes it shorter.
- A **negative** number turns it around: $`-\vec{a}`$ is the way back.

The length grows with the size of the number: $`|{-3}\vec{a}|`$ is three times $`|\vec{a}|`$. A length is never negative.

To subtract, add the way back:

```math
(4, 1) - (1, 3) = (3, -2)
```

In the drawing, $`\vec{a} - \vec{b}`$ is the arrow from the tip of $`\vec{b}`$ to the tip of $`\vec{a}`$. It's the same rule as before, end minus start.

## Length 1

Divide a vector by its own length, and the result has the length 1. It's the **unit vector** in this direction:

```math
\frac{1}{5} \cdot (3, 4) = \left(\frac{3}{5}, \frac{4}{5}\right)
```

That's handy, because now you can have any length you like. *Which vector has the direction of $`(3, 4)`$ and the length 20?* It's 20 times the unit vector:

```math
20 \cdot \left(\frac{3}{5}, \frac{4}{5}\right) = (12, 16)
```

## Part of the way

*What's a quarter of the way from $`A = (1, 1)`$ to $`B = (9, 5)`$?* The whole way is $`B - A = (8, 4)`$. Start at $`A`$, and go a quarter of it:

```math
(1, 1) + \frac{1}{4} \cdot (8, 4) = (3, 2)
```

Every moving thing in a video game works like that: a place, plus a little piece of a vector, many times in a second.

## Practice

For problems 1 to 5, $`\vec{a} = (2, -1)`$ and $`\vec{b} = (3, 5)`$.

1. What is $`\vec{a} + \vec{b}`$?
2. What is $`\vec{a} - \vec{b}`$?
3. What is $`4\vec{a}`$?
4. What is $`2\vec{a} - \vec{b}`$?
5. How long is $`\vec{a} + \vec{b}`$, exactly?
6. What is the unit vector in the direction of $`(6, 8)`$?
7. Which vector has the direction of $`(3, -4)`$ and the length 10?
8. $`\vec{v}`$ has the length 4. How long is $`-3\vec{v}`$?
9. You go a third of the way from $`(2, 10)`$ to $`(8, 1)`$. Where are you?

:::solution Answers
1. $`(5, 4)`$
2. $`(-1, -6)`$
3. $`(8, -4)`$
4. $`(1, -7)`$, from $`(4, -2) - (3, 5)`$.
5. $`\sqrt{41}`$, from $`\sqrt{5^2 + 4^2}`$.
6. $`\left(\frac{3}{5}, \frac{4}{5}\right)`$. The length is 10, so divide by 10.
7. $`(6, -8)`$
8. $`12`$. The minus only turns it around.
9. $`(4, 7)`$. The whole way is $`(6, -9)`$, and a third of it is $`(2, -3)`$.
:::

## Self-check

> [!CHECK]
> - When is the sum of two vectors as long as both lengths together?
> - What does a negative number do to an arrow?
> - How do you make a vector with the length 1?

## Checkpoint

That's enough to fly a plane in the wind: [TR60](/tracks/trigonometry/tr60-wind-current-and-ropes).
