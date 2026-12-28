---
title: "LA13: Never more than"
group: "Unit 1: Vectors and their combinations"
summary: Two short rules that hold in every dimension, and one proof that you can follow.
---
## What you'll learn

- why a dot product is never larger than the lengths allow
- why a detour is never shorter
- how to find the largest value of a sum without calculus

## The first rule

In the last lesson, you divided the dot product by both lengths and called it a cosine. But a cosine is always between -1 and 1. How do you know that this fraction is, too, for lists with a million numbers?

> **The Cauchy-Schwarz inequality:** $`|\vec{u} \cdot \vec{v}| \le |\vec{u}| \cdot |\vec{v}|`$. **Both sides are equal only if the vectors are parallel.**

Try it: for $`(1, 2, 2)`$ and $`(4, 0, 3)`$, the dot product is 10. The lengths are 3 and 5, and their product is 15. And 10 is less than 15.

## Why it's always true

Take two vectors $`\vec{a}`$ and $`\vec{b}`$ with the length 1. Look at the square of their distance. It's a sum of squares, so it can't be negative:

```math
0 \le |\vec{a} - \vec{b}|^2 = |\vec{a}|^2 - 2\,\vec{a} \cdot \vec{b} + |\vec{b}|^2 = 2 - 2\,\vec{a} \cdot \vec{b}
```

So $`2\,\vec{a} \cdot \vec{b}`$ is at most 2, and $`\vec{a} \cdot \vec{b} \le 1`$. The same with $`\vec{a} + \vec{b}`$ shows that it's at least $`-1`$.

Any other vectors are just unit vectors that somebody has stretched. If $`\vec{u}`$ is $`|\vec{u}|`$ times as long as $`\vec{a}`$, and $`\vec{v}`$ is $`|\vec{v}|`$ times as long as $`\vec{b}`$, then the dot product is stretched by both factors, and so is the limit. That's the whole proof, and nowhere did it matter how many components there are.

## The second rule

> **The triangle inequality:** $`|\vec{u} + \vec{v}| \le |\vec{u}| + |\vec{v}|`$. **A detour is never shorter than the straight way.**

You've known it since [GE18](/tracks/geometry/ge18-the-longest-side) for triangles. With the first rule, it follows for all dimensions: the square of the left side is $`|\vec{u}|^2 + 2\,\vec{u} \cdot \vec{v} + |\vec{v}|^2`$, and the middle part is at most $`2 \cdot |\vec{u}| \cdot |\vec{v}|`$. So all of it is at most $`(|\vec{u}| + |\vec{v}|)^2`$.

Drag the tips, and try to make the sum longer than both parts together:

```graph
alt: Two arrows whose tips can be moved, and their sum. Below, the length of the sum and the sum of both lengths are shown.
title: The straight way and the detour
size: equal
x: -5..8
y: -3..6
xstep: 1
ystep: 1
point O = (0, 0)
drag U = (4, 1) step 1
drag V = (1, 3) step 1
vector O U "u"
vector O V "v"
vector O (U_x + V_x, U_y + V_y) "u + v"
dashed segment U (U_x + V_x, U_y + V_y)
show "|u + v|" = sqrt((U_x + V_x)^2 + (U_y + V_y)^2)
show "|u| + |v|" = dist(O, U) + dist(O, V)
```

## What it's good for

*A point lies on the circle* $`x^2 + y^2 = 1`$. *How large can* $`3x + 4y`$ *get?*

That's a dot product, $`(3, 4) \cdot (x, y)`$. The lengths are 5 and 1, so it's **at most 5**. It gets there if both are parallel, and that's at $`(0.6, 0.8)`$. No calculus, just one line.

It also works with sums of any numbers. Take $`(1, 1, 1)`$ as one of the vectors, and square both sides:

```math
(x + y + z)^2 \le 3 \cdot (x^2 + y^2 + z^2)
```

So if three numbers add up to 12, their squares add up to at least $`\frac{144}{3} = 48`$. The smallest value belongs to $`(4, 4, 4)`$, when all three are the same.

> [!PITFALL]
> The bars mean two things here. Around a number, as in $`|\vec{u} \cdot \vec{v}|`$, they take away the sign. Around a vector, they mean its length.

## Practice

1. $`|\vec{u}| = 4`$ and $`|\vec{v}| = 7`$. What's the largest value that the dot product can have?
2. And what's the smallest one?
3. $`|\vec{u}| = 4`$ and $`|\vec{v}| = 7`$. How long can $`\vec{u} + \vec{v}`$ be at most?
4. And how long is $`\vec{u} + \vec{v}`$ at least?
5. Somebody says that $`|\vec{u}| = 2`$, $`|\vec{v}| = 3`$ and $`\vec{u} \cdot \vec{v} = 7`$. Is that possible?
6. A point lies on the circle $`x^2 + y^2 = 1`$. How large can $`5x + 12y`$ get?
7. A point lies on the sphere $`x^2 + y^2 + z^2 = 4`$. How large can $`x + 2y + 2z`$ get?
8. Four numbers add up to 20. What's the smallest possible sum of their squares?
9. For which $`k`$ is $`|\vec{u} \cdot \vec{v}| = |\vec{u}| \cdot |\vec{v}|`$, if $`\vec{u} = (1, 3)`$ and $`\vec{v} = (4, k)`$?

:::solution Answers
1. $`28`$
2. $`-28`$
3. $`11`$
4. $`3`$, if they point in opposite directions.
5. No. It can be at most 6.
6. $`13`$, the length of $`(5, 12)`$.
7. $`6`$, because the lengths are 3 and 2.
8. $`100`$, for four times the number 5.
9. $`12`$. They have to be parallel.
:::

## Self-check

> [!CHECK]
> - When is the dot product as large as it can get?
> - Which fact starts the proof of the first rule?
> - How do you find the largest value of 3x + 4y on a circle?

## Checkpoint

Now mix again, but with a budget: the weights have to add up to 1. You'll get lines, triangles, and the curves in every letter you're reading: [LA14](/tracks/linear-algebra/la14-between-the-points).
