---
title: "LA1: Add and stretch"
group: "Unit 1: Vectors and their combinations"
summary: Two simple moves, and all of linear algebra is built from them.
---
## What you'll learn

- how to add two vectors with any number of components
- how to multiply a vector by a number
- which rules you can rely on

## Two days in a café

A café writes down how many coffees, teas and cakes it sells. On Monday, that's $`\vec{u} = (12, 7, 3)`$, and on Tuesday $`\vec{v} = (8, 10, 4)`$. How many are that on both days?

Add coffees to coffees, teas to teas, and cakes to cakes:

```math
(12, 7, 3) + (8, 10, 4) = (20, 17, 7)
```

That's how you add vectors: **place by place**. Nobody would add the coffees to the cakes.

## Three days like that

If the café sells three times as much as on Monday, every number gets three times as large:

```math
3 \cdot (12, 7, 3) = (36, 21, 9)
```

> **Add two vectors place by place. Multiply a vector by a number by multiplying every component.**

That's all. These two moves are the whole tool box of linear algebra. Everything that follows in this track is made of them.

## Put them together

You subtract by adding $`-1`$ times the second vector, so that works place by place, too:

```math
(12, 7, 3) - (8, 10, 4) = (4, -3, -1)
```

On Monday, they sold 4 coffees more, 3 teas fewer and 1 cake fewer.

And the mean of two vectors? Add them, and take half:

```math
\frac{1}{2} \cdot \left( (12, 7, 3) + (8, 10, 4) \right) = (10, 8.5, 3.5)
```

It works with colors, too. Half of the orange $`(200, 120, 40)`$ is $`(100, 60, 20)`$, the same color in the shade. And the mean of two photos, dot by dot, is a photo in which both shine through. That's how one scene fades into the next one in a movie.

> [!PITFALL]
> Both vectors need the same dimension, and their places must have the same meaning. The sum of a color and a recipe is three numbers without any sense.

## Rules you already know

For all vectors $`\vec{u}`$, $`\vec{v}`$, $`\vec{w}`$ of the same dimension and all numbers $`a`$ and $`b`$:

| Rule | In words |
|---|---|
| $`\vec{u} + \vec{v} = \vec{v} + \vec{u}`$ | the order doesn't matter |
| $`(\vec{u} + \vec{v}) + \vec{w} = \vec{u} + (\vec{v} + \vec{w})`$ | the brackets don't matter |
| $`a(\vec{u} + \vec{v}) = a\vec{u} + a\vec{v}`$ | stretch the sum, or both parts |
| $`(a + b)\vec{u} = a\vec{u} + b\vec{u}`$ | 5 times is 2 times plus 3 times |
| $`a(b\vec{u}) = (ab)\vec{u}`$ | twice three times is six times |

Why are they true? Because in every single place, there are just plain numbers, and for those you've known these rules for a long time. So you can solve an equation with vectors just like one with numbers:

```math
\begin{aligned}
2\vec{x} + (1, 4) &= (7, 0) \\
2\vec{x} &= (6, -4) \\
\vec{x} &= (3, -2)
\end{aligned}
```

> [!TIP]
> The math tools can do this as well: `3*[12, 7, 3] - [8, 10, 4]` ([try it](/math#3%2A%5B12%2C%207%2C%203%5D%20-%20%5B8%2C%2010%2C%204%5D)).

## Practice

Work out the vector.

1. $`(1, 5, -2) + (4, -3, 6)`$
2. $`4 \cdot (2, 0, -1, 3)`$
3. $`(5, 1, 0) - (2, 6, -4)`$
4. $`2 \cdot (1, 2, 3) + 3 \cdot (1, 0, -1)`$
5. The mean of $`(2, 8)`$ and $`(6, -4)`$

Think it through.

6. Find $`\vec{x}`$ if $`3\vec{x} - (3, 6) = (9, 0)`$.
7. What's $`\vec{u} + (-1) \cdot \vec{u}`$ for $`\vec{u} = (4, -7)`$?
8. A recipe for 4 people is $`(200, 2, 300)`$. Write the one for 10 people.
9. Mix the colors $`(250, 0, 0)`$ and $`(50, 100, 200)`$ in equal parts. Which color do you get?

:::solution Answers
1. $`(5, 2, 4)`$
2. $`(8, 0, -4, 12)`$
3. $`(3, -5, 4)`$
4. $`(5, 4, 3)`$
5. $`(4, 2)`$
6. $`(4, 2)`$. First add $`(3, 6)`$ on both sides, and then divide by 3.
7. $`(0, 0)`$, the zero vector.
8. $`(500, 5, 750)`$, because $`\frac{10}{4} = 2.5`$.
9. $`(150, 50, 100)`$
:::

## Self-check

> [!CHECK]
> - How do you add two vectors with 100 components?
> - Which two moves does everything in linear algebra come from?
> - Why do the old rules for numbers also hold for vectors?

## Checkpoint

You've added lists. In the plane, you can watch what happens: [LA2](/tracks/linear-algebra/la02-arrows-again).
