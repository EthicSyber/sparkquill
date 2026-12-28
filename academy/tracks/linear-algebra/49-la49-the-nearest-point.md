---
title: "LA49: The nearest point"
group: "Unit 4: Lengths and right angles"
summary: The shortest way to a line meets it at a right angle, and a dot product finds the place.
---
## What you'll learn

- why the shadow is the nearest point
- how to find the distance from a point to a line
- how to do it for lines that miss the origin

## From the beach to the road

You're at $`(3, 4)`$, and a straight road runs from the origin along $`(2, 1)`$. Where do you meet it on the shortest way?

You feel it: walk so that you meet the road at a right angle. That's the shadow from [LA19](/tracks/linear-algebra/la19-a-gallery-of-machines):

```math
\vec{p} = \frac{\vec{w} \cdot \vec{a}}{\vec{a} \cdot \vec{a}} \vec{a} = \frac{10}{5} \cdot (2, 1) = (4, 2)
```

What's left is the way itself, $`(3, 4) - (4, 2) = (-1, 2)`$. Its length is $`\sqrt{5}`$, and it's perpendicular to the road: $`(-1, 2) \cdot (2, 1) = 0`$.

## Why nothing is nearer

Take any other point $`\vec{q}`$ on the road. The way from $`\vec{w}`$ to $`\vec{q}`$ is the long side of a right triangle, and the way to the shadow is one of the short sides:

```math
|\vec{w} - \vec{q}|^2 = |\vec{w} - \vec{p}|^2 + |\vec{p} - \vec{q}|^2
```

The last part is a square, so it's never negative. It's only 0 if $`\vec{q}`$ is the shadow itself.

> **The nearest point on a line is the shadow. What's left is perpendicular to the line.**

Move the point $`Q`$ along the road, and compare:

```graph
alt: A road along (2, 1), the point W at (3, 4) with its shadow P at (4, 2), and a point Q on the road that a slider moves.
title: The way to P is the shortest
size: equal
x: -3..9
y: -2..6
xstep: 1
ystep: 1
slider s = 0.5 (-1..4 step 0.25)
line (0, 0) (2, 1)
segment (3, 4) (4, 2)
dashed segment (3, 4) (2*s, s)
point (3, 4) "W"
point (4, 2) "P"
point (2*s, s) "Q"
```

## A line that misses the origin

Slide everything so that a point of the line becomes the origin, do the work, and slide back. That's the trick from [LA27](/tracks/linear-algebra/la27-slide-with-a-matrix).

*Which point on the line through* $`(1, 1)`$ *along* $`(3, 4)`$ *is nearest to* $`(0, 8)`$*?*

1. Slide: $`(0, 8) - (1, 1) = (-1, 7)`$.
2. Shadow: $`\frac{-3 + 28}{25} \cdot (3, 4) = (3, 4)`$.
3. Slide back: $`(3, 4) + (1, 1) = (4, 5)`$.

The distance is the length of $`(0, 8) - (4, 5) = (-4, 3)`$, so 5.

## In 300 dimensions

Nothing here needs a picture. A text can be a list of 300 numbers, and a topic can be a direction in this space. The shadow says how much of the topic is in the text, and what's left is everything that it doesn't cover. It's the same formula with longer sums.

> [!PITFALL]
> Divide by $`\vec{a} \cdot \vec{a}`$, the **square** of the length, and not by the length. You can check your result: what's left must have the dot product 0 with $`\vec{a}`$.

> [!TIP]
> `onto([3, 4], [[2, 1]])` ([try it](/math#onto%28%5B3%2C%204%5D%2C%20%5B%5B2%2C%201%5D%5D%29)) finds the nearest point, what's left, and the distance.

## Practice

What's the nearest point to $`\vec{w}`$ on the line through the origin along $`\vec{a}`$?

1. $`\vec{w} = (5, 5)`$, $`\vec{a} = (1, 3)`$
2. $`\vec{w} = (6, 2)`$, $`\vec{a} = (1, 1)`$
3. $`\vec{w} = (1, 2, 6)`$, $`\vec{a} = (1, 1, 1)`$

How far is it?

4. From $`(6, 2)`$ to the line along $`(1, 1)`$
5. From $`(0, 10)`$ to the line along $`(3, 4)`$
6. From $`(4, 2)`$ to the line along $`(2, 1)`$

And with a line that misses the origin:

7. Which point on the line through $`(2, 0)`$ along $`(1, 1)`$ is nearest to $`(2, 6)`$?
8. What's left of $`\vec{w} = (5, 5)`$ in problem 1?
9. The distance from $`\vec{w}`$ to the shadow is 3, and from the shadow to $`\vec{q}`$ it's 4. How far is it from $`\vec{w}`$ to $`\vec{q}`$?

:::solution Answers
1. $`(2, 6)`$, because $`\frac{20}{10} = 2`$.
2. $`(4, 4)`$
3. $`(3, 3, 3)`$
4. $`2\sqrt{2}`$, the length of $`(2, -2)`$.
5. $`6`$. The shadow is $`(4.8, 6.4)`$, and $`(-4.8, 3.6)`$ is left.
6. $`0`$. It's on the line.
7. $`(5, 3)`$
8. $`(3, -1)`$
9. $`5`$
:::

## Self-check

> [!CHECK]
> - Why is every other point on the line farther away?
> - What do you do if the line misses the origin?
> - How do you check your result?

## Checkpoint

A road has one direction. A floor has two, and that's hardly more work, if they're perpendicular: [LA50](/tracks/linear-algebra/la50-a-shadow-on-the-floor).
