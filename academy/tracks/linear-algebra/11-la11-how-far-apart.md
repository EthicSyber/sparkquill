---
title: "LA11: How far apart?"
group: "Unit 1: Vectors and their combinations"
summary: Pythagoras works in a hundred dimensions, too, and can recommend you a movie.
---
## What you'll learn

- how long a vector is in any dimension
- how far two of them are apart
- how a computer finds people like you

## Pythagoras, again and again

In the plane, the length of $`(3, 4)`$ is $`\sqrt{3^2 + 4^2} = 5`$. In space, you add one more square ([PC20](/tracks/precalculus/pc20-a-third-direction)). And it goes on like that, because every new direction is perpendicular to all the others, so you can use the theorem once more:

```math
|(1, 2, 2, 4)| = \sqrt{1^2 + 2^2 + 2^2 + 4^2} = \sqrt{25} = 5
```

> **Square all the components, add them, and take the root. That's the length of a vector, in every dimension.**

It's also called the **norm**, and many books write it with two bars on each side.

Stretch a vector, and its length gets stretched as well: $`-3 \cdot (1, 2, 2, 4)`$ has the length 15. And if you divide a vector by its own length, you get a **unit vector**, with the length 1 and the same direction:

```math
\frac{1}{5} \cdot (1, 2, 2, 4) = (0.2, 0.4, 0.4, 0.8)
```

## The distance

The way from one tip to the other is the difference. So the distance is the length of the difference:

```math
|\vec{u} - \vec{v}|
```

It doesn't matter which one comes first, because the squares swallow the sign.

## Who likes the same movies?

Three people gave stars to the same five movies:

| | Movie 1 | Movie 2 | Movie 3 | Movie 4 | Movie 5 |
|---|---|---|---|---|---|
| You | 5 | 1 | 4 | 2 | 5 |
| Ana | 4 | 1 | 5 | 2 | 4 |
| Ben | 1 | 5 | 2 | 5 | 3 |

Each row is a vector in $`\mathbb{R}^5`$. How far is it from you to Ana? The difference is $`(1, 0, -1, 0, 1)`$, so

```math
\sqrt{1 + 0 + 1 + 0 + 1} = \sqrt{3}
```

That's about 1.7. To Ben, the difference is $`(4, -4, 2, -3, 2)`$:

```math
\sqrt{16 + 16 + 4 + 9 + 4} = \sqrt{49} = 7
```

Ana is much closer to you. If she loves a sixth movie that you haven't seen, it's a good idea to recommend it to you. That's called the **nearest neighbor**, and many shops and music services have recommended things in this way, with millions of people.

## Large rooms are strange

A square with the side 1 has the diagonal $`\sqrt{2}`$, and a cube has $`\sqrt{3}`$. In 100 dimensions, the diagonal of a cube with the side 1 is $`\sqrt{100} = 10`$. All its sides are only 1 long, but its corners are up to 10 apart. In such large rooms, almost everything is far away from everything else. Whoever compares long vectors has to know that.

> [!PITFALL]
> The places should be on a similar scale. If one component is the age and another one the income in dollars, then only the income decides who's close. So people often change all of them to z-scores first ([ST13](/tracks/statistics/st13-how-unusual-is-that)).

> [!TIP]
> Type `norm(...)` for the length and `dist(...)` for the distance: `dist([5, 1, 4, 2, 5], [1, 5, 2, 5, 3])` ([try it](/math#dist%28%5B5%2C%201%2C%204%2C%202%2C%205%5D%2C%20%5B1%2C%205%2C%202%2C%205%2C%203%5D%29)).

## Practice

How long is the vector?

1. $`(2, 3, 6)`$
2. $`(1, 1, 1, 1)`$
3. $`(4, 0, -2, 2, 1)`$

How far apart are the two?

4. $`(1, 2, 3, 4)`$ and $`(2, 3, 4, 5)`$
5. $`(7, 0, 1)`$ and $`(4, 4, 1)`$
6. Ana and Ben from the table above. Give the exact distance.

Think it through.

7. A vector has the length 6. How long is $`-\frac{1}{2}`$ times this vector?
8. Which unit vector points in the direction of $`(2, -1, 2)`$?
9. How long is the diagonal of a cube with the side 3 in 4 dimensions?

:::solution Answers
1. $`7`$
2. $`2`$
3. $`5`$
4. $`2`$. Every place differs by 1, and there are 4 of them.
5. $`5`$
6. $`\sqrt{44}`$, or $`2\sqrt{11}`$. The difference is $`(3, -4, 3, -3, 1)`$.
7. $`3`$. A length is never negative.
8. $`(\frac{2}{3}, -\frac{1}{3}, \frac{2}{3})`$
9. $`6`$, because $`\sqrt{4 \cdot 3^2} = 6`$.
:::

## Self-check

> [!CHECK]
> - How do you get the length of a vector with 50 components?
> - How do you get the distance between two vectors?
> - Why should all places be on a similar scale before you compare?

## Checkpoint

Sometimes the distance is the wrong question. A long text and a short one can be about the same thing. Then the direction counts: [LA12](/tracks/linear-algebra/la12-how-alike).
