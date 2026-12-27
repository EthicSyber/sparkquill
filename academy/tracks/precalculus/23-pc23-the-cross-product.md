---
title: "PC23: The cross product"
group: "Unit 2: Curves that move, points in space"
summary: Two arrows go in, and a third one comes out, perpendicular to both.
---
## What you'll learn

- how to find an arrow that is perpendicular to two others
- what its length tells you
- which of the two possible directions it takes

## A product that is an arrow

Lay two pencils on the table, with their ends at the same place. A third pencil can be perpendicular to both of them: straight up, or straight down. To find this direction with numbers, there's the **cross product**:

```math
\vec{a} \times \vec{b} = (a_y b_z - a_z b_y,\; a_z b_x - a_x b_z,\; a_x b_y - a_y b_x)
```

Don't learn it letter by letter. There's a pattern: **each component leaves out its own letter, and multiplies the other two crosswise.** The first one uses only $`y`$ and $`z`$, the second one $`z`$ and $`x`$, the third one $`x`$ and $`y`$.

*$`(1, 2, 3) \times (4, 5, 6)`$*

```math
(2 \cdot 6 - 3 \cdot 5,\; 3 \cdot 4 - 1 \cdot 6,\; 1 \cdot 5 - 2 \cdot 4) = (-3, 6, -3)
```

**Always check it** with two dot products. Both have to be 0:

```math
1 \cdot (-3) + 2 \cdot 6 + 3 \cdot (-3) = 0 \qquad 4 \cdot (-3) + 5 \cdot 6 + 6 \cdot (-3) = 0
```

> **The cross product is perpendicular to both arrows.** The dot product gives a number, and the cross product gives an arrow.

## Up or down?

Take your right hand. Your fingers point along $`\vec{a}`$, and you curl them toward $`\vec{b}`$. Then your thumb points along $`\vec{a} \times \vec{b}`$.

So the order matters. Swap the two, and the arrow turns around:

```math
\vec{b} \times \vec{a} = -(\vec{a} \times \vec{b})
```

```graph
alt: Three arrows in space from the origin: a = (2, 0, 0), b with the length 2 on the floor at an angle, and their cross product, which points straight up. A slider changes the angle between a and b. At 90 degrees the cross product is longest, and at 0 degrees it is 0.
title: Two arrows on the floor, one up
grid: none
x: -3..4
y: -2..4.5
slider w = 60 (0..180 step 5)
dashed segment (0, 0) (-1.5, -1.01) "x"
dashed segment (0, 0) (2.6, -0.59) "y"
vector (0, 0) (-1, -0.675) "a"
vector (0, 0) (-cos(w°) + 1.732*sin(w°), -0.675*cos(w°) - 0.39*sin(w°)) "b"
vector (0, 0) (0, 3.68*sin(w°)) "a × b"
dashed segment (-1, -0.675) (-1 - cos(w°) + 1.732*sin(w°), -0.675 - 0.675*cos(w°) - 0.39*sin(w°))
dashed segment (-cos(w°) + 1.732*sin(w°), -0.675*cos(w°) - 0.39*sin(w°)) (-1 - cos(w°) + 1.732*sin(w°), -0.675 - 0.675*cos(w°) - 0.39*sin(w°))
show "angle between a and b" = w
show "length of a × b" = 4*sin(w°)
```

## Its length is an area

```math
|\vec{a} \times \vec{b}| = |\vec{a}||\vec{b}|\sin\theta
```

You know this product. It's the area of the parallelogram between the two arrows: one side times the height, and the height is the other side times the sine ([GE53](/tracks/geometry/ge53-triangles-without-a-height)).

*What's the area of the triangle $`(1, 0, 0)`$, $`(0, 2, 0)`$, $`(0, 0, 2)`$?* Two of its sides are $`(-1, 2, 0)`$ and $`(-1, 0, 2)`$. Their cross product is $`(4, 2, 2)`$, and the triangle is half of the parallelogram:

```math
A = \frac{1}{2}\sqrt{4^2 + 2^2 + 2^2} = \frac{1}{2}\sqrt{24} = \sqrt{6}
```

No height, no angle, and no drawing.

If the two arrows point in the same direction, there's no area between them. So $`\vec{a} \times \vec{b} = (0, 0, 0)`$ means: **they're parallel**.

## Where it turns something

With a wrench, you loosen a bolt more easily if you hold it far out, and if you pull at a right angle. The turning effect, the **torque**, is the cross product of the wrench and the force. Its length is $`|\vec{r}||\vec{F}|\sin\theta`$, and its direction is the axis of the bolt.

> [!TIP]
> In the [math tools](/math#cross%28%5B1,%202,%203%5D,%20%5B4,%205,%206%5D%29), `cross([1, 2, 3], [4, 5, 6])` shows every product. `area((1, 0, 0), (0, 2, 0), (0, 0, 2))` finds the area of a triangle in space.

## Practice

1. What's $`(1, 0, 0) \times (0, 0, 1)`$?
2. What's $`(2, 1, 0) \times (1, 3, 0)`$?
3. What's $`(1, 2, 3) \times (2, 0, 1)`$?
4. What's $`(2, 0, 1) \times (1, 2, 3)`$?
5. What's the area of the parallelogram between $`(2, 1, 0)`$ and $`(1, 3, 0)`$?
6. What's the area of the triangle $`(0, 0, 0)`$, $`(1, 2, 2)`$, $`(2, -2, 1)`$?
7. What's $`(4, -2, 6) \times (2, -1, 3)`$?
8. Two arrows have the lengths 4 and 5, and the angle between them is 30°. How long is their cross product?
9. You pull at a wrench 0.25 m from the bolt, with 80 newtons and at a right angle. What's the torque, in newton meters?

:::solution Answers
1. $`(0, -1, 0)`$
2. $`(0, 0, 5)`$
3. $`(2, 5, -4)`$
4. $`(-2, -5, 4)`$. It's problem 3 turned around.
5. $`5`$, the length of the answer to problem 2.
6. $`\frac{9}{2}`$, because the cross product is $`(6, 3, -6)`$, and that's 9 long.
7. $`(0, 0, 0)`$. The first arrow is twice the second one, so they're parallel.
8. $`10`$, from $`4 \cdot 5 \cdot \sin 30^\circ`$.
9. $`20`$, from $`0.25 \cdot 80 \cdot \sin 90^\circ`$.
:::

## Self-check

> [!CHECK]
> - How do you check a cross product in a few seconds?
> - What happens if you swap the two arrows?
> - What does the length of the cross product tell you?

## Checkpoint

An arrow that is perpendicular to two others is exactly what you need for a flat surface: [PC24](/tracks/precalculus/pc24-planes).
