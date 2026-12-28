---
title: "LA62: A picture in blocks"
group: "Unit 4: Lengths and right angles"
summary: Change the basis, throw the small numbers away, and hardly anybody sees a difference.
---
## What you'll learn

- how to describe a row of dots with means and differences
- why you can leave numbers out
- how to know the size of the error before you make it

## Neighbors are alike

Look at a photo of the sky. Each dot is nearly as bright as the one next to it. If you store each dot on its own, you say nearly the same thing again and again. It's better to store "this area is about so bright", and then only the small differences.

Take four dots in a row, $`\vec{w} = (9, 7, 3, 5)`$, and this basis:

| Vector | What it measures |
|---|---|
| $`(1, 1, 1, 1)`$ | how bright everything is |
| $`(1, 1, -1, -1)`$ | left half against right half |
| $`(1, -1, 0, 0)`$ | the first dot against the second |
| $`(0, 0, 1, -1)`$ | the third dot against the fourth |

They're all perpendicular to each other. Check two of them: $`1 + 1 - 1 - 1 = 0`$ and $`1 - 1 = 0`$. So the coordinates are four shadows:

```math
\frac{9 + 7 + 3 + 5}{4} = 6, \quad \frac{9 + 7 - 3 - 5}{4} = 2, \quad \frac{9 - 7}{2} = 1, \quad \frac{3 - 5}{2} = -1
```

Four numbers again, $`(6, 2, 1, -1)`$. But now they're sorted: the first ones say what's important, and the last ones are details.

## Leave the details out

Set the last two to 0 and mix again:

```math
6 \cdot (1, 1, 1, 1) + 2 \cdot (1, 1, -1, -1) = (8, 8, 4, 4)
```

That's close to $`(9, 7, 3, 5)`$, with half the numbers. And it's the **best** that you can do with these two directions, since it's a projection.

What did it cost? The gap is $`(1, -1, -1, 1)`$, and the square of its length is 4. You know that even without mixing. By Pythagoras, it's what you've left out: $`1^2 \cdot 2 + (-1)^2 \cdot 2 = 4`$.

> **In a basis with right angles, the error is exactly what you leave out.**

So keep the large coordinates and throw the small ones away. In a crooked basis, that would be dangerous, because small numbers there can belong to large changes.

This basis is called the **Haar** basis. Alfréd Haar found it in 1909, and today it's the simplest example of **wavelets**.

## How a photo gets small

The usual photo format, JPEG, works the same way:

1. Cut the picture into blocks of $`8 \cdot 8 = 64`$ dots. Each block is a vector in $`\mathbb{R}^{64}`$.
2. Change to a basis of 64 small patterns, all perpendicular to each other. They're made of cosine waves, from "all the same" to a fine checkerboard.
3. Round the coordinates, and the fine patterns more roughly. Most of them become 0.
4. Store what's left. Long rows of zeros take hardly any space.

To show the picture, mix the patterns again. If you've ever seen a photo with small squares in it, somebody has rounded too much. These were the blocks.

> [!NOTE]
> Nothing is lost by the change of basis itself. You can always go back. What's lost is lost by rounding, and you decide how much.

> [!PITFALL]
> These four vectors are orthogonal, but not orthonormal. So you have to divide by 4, 4, 2 and 2. If you compare which coordinate matters most, take that into account: a 1 in front of $`(1, 1, 1, 1)`$ changes four dots, and a 1 in front of $`(1, -1, 0, 0)`$ only two.

> [!TIP]
> `coords([9, 7, 3, 5], [[1, 1, 1, 1], [1, 1, -1, -1], [1, -1, 0, 0], [0, 0, 1, -1]])` ([try it](/math#coords%28%5B9%2C%207%2C%203%2C%205%5D%2C%20%5B%5B1%2C%201%2C%201%2C%201%5D%2C%20%5B1%2C%201%2C%20-1%2C%20-1%5D%2C%20%5B1%2C%20-1%2C%200%2C%200%5D%2C%20%5B0%2C%200%2C%201%2C%20-1%5D%5D%29)) finds the same numbers with a system.

## Practice

Use the basis from above. What are the coordinates of ...

1. $`(5, 5, 5, 5)`$
2. $`(8, 8, 2, 2)`$
3. $`(10, 6, 1, 3)`$

Which dots have these coordinates?

4. $`(4, 1, 0, 0)`$
5. $`(3, 0, 2, -1)`$

And the errors:

6. You leave the last two coordinates of $`(10, 6, 1, 3)`$ out. Which dots do you get?
7. What's the square of the length of the gap?
8. You have to leave out one of the coordinates $`(6, 2, 1, -3)`$. Which place costs the least?
9. A photo has blocks of 64 dots, and on average, 8 coordinates of each block aren't 0. How many times fewer numbers is that?

:::solution Answers
1. $`(5, 0, 0, 0)`$
2. $`(5, 3, 0, 0)`$
3. $`(5, 3, 2, -1)`$
4. $`(5, 5, 3, 3)`$
5. $`(5, 1, 2, 4)`$
6. $`(8, 8, 2, 2)`$
7. $`10`$, from $`4 \cdot 2 + 1 \cdot 2`$.
8. $`3`$. The costs are 144, 16, 2 and 18.
9. $`8`$
:::

## Self-check

> [!CHECK]
> - What do the four vectors of the basis measure?
> - Why do you know the error without mixing?
> - Where does a photo lose something, and where doesn't it?

## Checkpoint

Your phone uses least squares for something else, too. It finds out where you are: [LA63](/tracks/linear-algebra/la63-where-are-you).
