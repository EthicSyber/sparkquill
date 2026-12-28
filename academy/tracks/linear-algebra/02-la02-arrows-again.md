---
title: "LA2: Arrows again"
group: "Unit 1: Vectors and their combinations"
summary: Two numbers make an arrow, and then you can see what adding means.
---
## What you'll learn

- how to see a vector as a move or as a place
- what a sum, a difference and a multiple look like
- why pictures in the plane help you in 100 dimensions

## A move or a place

Draw $`\vec{u} = (3, 1)`$ as an arrow: 3 to the right and 1 up. It's a **move**, so you can start it anywhere. If you start it at the origin, its tip is the point with the same numbers. So a vector can also stand for a **place**.

In this track, arrows start at the origin, if nothing else is said. Then every vector belongs to exactly one point, and the other way around.

## Four pictures

```graph
alt: Two arrows from the origin, u to (3, 1) and v to (-1, 2). Their sum is the diagonal of a parallelogram, and a dashed arrow from the tip of v to the tip of u shows the difference. The tips of u and v can be moved.
title: The sum and the difference
size: equal
x: -5..7
y: -3..6
xstep: 1
ystep: 1
drag U = (3, 1) step 1
drag V = (-1, 2) step 1
vector (0, 0) U "u"
vector (0, 0) V "v"
vector (0, 0) (U_x + V_x, U_y + V_y) "u + v"
dashed segment U (U_x + V_x, U_y + V_y)
dashed segment V (U_x + V_x, U_y + V_y)
vector V U "u - v"
```

- **The sum.** Start the second arrow at the tip of the first one. $`(3, 1) + (-1, 2) = (2, 3)`$. Both ways around the parallelogram lead to the same corner.
- **The difference.** $`\vec{u} - \vec{v}`$ leads **from the tip of** $`\vec{v}`$ **to the tip of** $`\vec{u}`$. Here that's $`(3, 1) - (-1, 2) = (4, -1)`$. You can check it: $`\vec{v}`$ plus this arrow gives $`\vec{u}`$.
- **A multiple.** $`2\vec{u}`$ is twice as long, $`\frac{1}{2}\vec{u}`$ is half as long, and $`-\vec{u}`$ points the other way.
- **All multiples together** fill the whole line through the origin and the tip of $`\vec{u}`$. Remember that one. It comes back in [LA6](/tracks/linear-algebra/la06-everything-you-can-reach).

> **From A to B, the vector is B minus A: the end minus the start.**

*A drone is at* $`(2, 5, 30)`$ *and has to fly to* $`(8, 1, 45)`$. *Which way is that?* It's $`(8, 1, 45) - (2, 5, 30) = (6, -4, 15)`$.

## Parallel or not?

Two arrows are **parallel** if one is a multiple of the other. Look at $`(4, -6)`$ and $`(-6, 9)`$. From 4 to -6, it's times $`-1.5`$, and $`-6 \cdot (-1.5) = 9`$. So they're parallel, and point in opposite directions.

It works in every dimension: $`(1, 2, 3, 4)`$ and $`(2, 4, 6, 8)`$ are parallel, and $`(1, 2, 3, 4)`$ and $`(2, 4, 6, 9)`$ aren't, because the last places need another number than the first ones.

> [!PITFALL]
> The zero vector is a multiple of every vector, because $`0 \cdot \vec{u} = \vec{0}`$. It has no direction of its own.

## Why draw at all?

Nobody can draw 100 dimensions. But the rules are the same in every dimension, so a picture in the plane often shows you what's going on. Two arrows from the origin always lie in one plane, even in 100 dimensions. So the parallelogram is right for **any** two vectors. You just have to imagine the plane tilted somehow in a large room.

> [!NOTE]
> Mathematicians do the same. When they think about 100 dimensions, most of them see two or three in front of them, and say "one hundred" quietly.

## Practice

1. Which vector leads from $`(1, 2)`$ to $`(6, -1)`$?
2. You start at $`(4, 4)`$ and go $`(-6, 1)`$. Where do you end?
3. Which vector leads from the tip of $`(1, 0, 2)`$ to the tip of $`(3, 3, 3)`$?
4. Are $`(2, -4)`$ and $`(-3, 6)`$ parallel?
5. Are $`(1, 2, 3)`$ and $`(3, 6, 8)`$ parallel?
6. For which $`k`$ are $`(6, k)`$ and $`(2, 5)`$ parallel?
7. Three corners of a parallelogram are $`(0, 0)`$, $`(5, 1)`$ and $`(2, 4)`$. The fourth one lies opposite of $`(0, 0)`$. Where is it?
8. What's the middle between the tips of $`(1, 7)`$ and $`(5, -3)`$?
9. You go $`(3, 1)`$, then $`(-5, 2)`$, and then back to where you started. Which vector is the last move?

:::solution Answers
1. $`(5, -3)`$
2. $`(-2, 5)`$
3. $`(2, 3, 1)`$
4. Yes. The second one is $`-1.5`$ times the first one.
5. No. The first two places need the factor 3, but $`3 \cdot 3 = 9`$ isn't 8.
6. $`15`$, because $`3 \cdot 5 = 15`$.
7. $`(7, 5)`$, the sum of the other two.
8. $`(3, 2)`$, half of the sum.
9. $`(2, -3)`$. All three moves add up to $`(0, 0)`$.
:::

## Self-check

> [!CHECK]
> - Where does the arrow of u - v start, and where does it end?
> - How do you find out if two vectors are parallel?
> - What do all multiples of one arrow make together?

## Checkpoint

Stretch one arrow, stretch another one, and add both. It sounds harmless, but it's the most important move of the whole track: [LA3](/tracks/linear-algebra/la03-mix-it).
