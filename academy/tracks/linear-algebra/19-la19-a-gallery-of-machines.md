---
title: "LA19: A gallery of machines"
group: "Unit 2: Matrices as machines"
summary: Stretch, turn, lean, mirror and drop a shadow: five machines that you'll meet everywhere.
---
## What you'll learn

- the matrices of the most important machines
- how to drop a shadow onto any line
- how to mirror in any line through the origin

## Three that you can read off

Look at the columns, and you see where the unit vectors land.

| Machine | Matrix | What happens |
|---|---|---|
| Stretch | $`\begin{bmatrix}a & 0 \\ 0 & b\end{bmatrix}`$ | $`a`$ times as wide, $`b`$ times as high |
| Turn by $`\theta`$ | $`\begin{bmatrix}\cos\theta & -\sin\theta \\ \sin\theta & \cos\theta\end{bmatrix}`$ | everything turns to the left |
| Shear | $`\begin{bmatrix}1 & k \\ 0 & 1\end{bmatrix}`$ | the higher up, the further to the side |

A **shear** is what happens to a stack of paper when you push it from the side. The bottom sheet stays, and the others slide. Italic letters are made like that:

```graph
alt: A small dashed flag, and the same flag after a shear. A slider chooses how far (0, 1) slides to the side.
title: A shear
size: equal
x: -5..6
y: -1..4
xstep: 1
ystep: 1
slider k = 0.5 (-2..2 step 0.25)
lattice (1, 0) (k, 1)
dashed flag (1, 0) (0, 1)
flag (1, 0) (k, 1)
```

## A shadow on a line

The sun shines straight down onto a line, and every point drops its shadow there. In [TR62](/tracks/trigonometry/tr62-shadows-and-work), you found the shadow of $`\vec{u}`$ on the direction $`\vec{a}`$:

```math
\frac{\vec{u} \cdot \vec{a}}{|\vec{a}|^2} \cdot \vec{a}
```

Take the direction $`\vec{a} = (2, 1)`$, and send both unit vectors through this formula. $`(1, 0)`$ lands at $`\frac{2}{5} \cdot (2, 1)`$, and $`(0, 1)`$ at $`\frac{1}{5} \cdot (2, 1)`$. So the matrix is

```math
P = \frac{1}{5} \begin{bmatrix}4 & 2 \\ 2 & 1\end{bmatrix}
```

For any direction $`(a, b)`$, you multiply each of its numbers by each one, and divide by the square of the length:

```math
\frac{1}{a^2 + b^2} \begin{bmatrix}a^2 & ab \\ ab & b^2\end{bmatrix}
```

A shadow of a shadow is the same shadow, so $`P \cdot P = P`$.

## A mirror in any line

To get to the mirror image, walk to the shadow, and then the same way once more. The way to the shadow is $`P\vec{u} - \vec{u}`$, so you end at

```math
\vec{u} + 2 \cdot (P\vec{u} - \vec{u}) = 2P\vec{u} - \vec{u}
```

> **The mirror is twice the shadow less the identity:** $`2P - I`$.

For the line along $`(2, 1)`$:

```math
2 \cdot \frac{1}{5} \begin{bmatrix}4 & 2 \\ 2 & 1\end{bmatrix} - \begin{bmatrix}1 & 0 \\ 0 & 1\end{bmatrix} = \frac{1}{5} \begin{bmatrix}3 & 4 \\ 4 & -3\end{bmatrix}
```

*Where do* $`(3, 4)`$ *and its shadow go?* The shadow is $`(4, 2)`$, and the mirror image is $`(5, 0)`$. It's 5 long, just like $`(3, 4)`$. Drag the point:

```graph
alt: The line along (2, 1), a point U that can be moved, its shadow on the line, and its mirror image on the other side.
title: The shadow and the mirror image
size: equal
x: -5..7
y: -4..5
xstep: 1
ystep: 1
drag U = (3, 4) step 0.5
line (0, 0) (2, 1)
dashed segment U ((3*U_x + 4*U_y)/5, (4*U_x - 3*U_y)/5)
point ((4*U_x + 2*U_y)/5, (2*U_x + U_y)/5) "shadow"
point ((3*U_x + 4*U_y)/5, (4*U_x - 3*U_y)/5) "mirror image"
```

> [!PITFALL]
> All these lines go through the origin. A line that passes by the origin would move $`\vec{0}`$, and that isn't linear. There's a trick for it in [LA27](/tracks/linear-algebra/la27-slide-with-a-matrix).

> [!TIP]
> `mirror([2, 1])` ([try it](/math#mirror%28%5B2%2C%201%5D%29)), `shadow([2, 1])` and `turn(60°)` build the matrix for you, and "Draw the graph" shows what it does with a flag.

## Practice

1. Write the matrix for a turn by 180°.
2. A turn by 90° to the left: where does $`(5, 2)`$ go?
3. Where does the shear $`\begin{bmatrix}1 & 2 \\ 0 & 1\end{bmatrix}`$ send $`(1, 3)`$?
4. Write the matrix for the shadow on the line along $`(1, 1)`$.
5. Where's the shadow of $`(1, 7)`$ on this line?
6. Write the matrix for the mirror in the line along $`(1, 1)`$.
7. Write the matrix for the shadow on the line along $`(3, 4)`$.
8. Where's the mirror image of $`(5, 0)`$ in the line along $`(1, 2)`$?
9. $`P`$ is the shadow on the line along $`(2, 1)`$. What's $`P^{10}`$ times $`(3, 4)`$?

:::solution Answers
1. $`\begin{bmatrix}-1 & 0 \\ 0 & -1\end{bmatrix}`$
2. $`(-2, 5)`$
3. $`(7, 3)`$
4. $`\begin{bmatrix}\frac{1}{2} & \frac{1}{2} \\ \frac{1}{2} & \frac{1}{2}\end{bmatrix}`$
5. $`(4, 4)`$
6. $`\begin{bmatrix}0 & 1 \\ 1 & 0\end{bmatrix}`$. It swaps both numbers.
7. $`\frac{1}{25} \begin{bmatrix}9 & 12 \\ 12 & 16\end{bmatrix}`$
8. $`(-3, 4)`$. The shadow is $`(1, 2)`$, and $`2 \cdot (1, 2) - (5, 0) = (-3, 4)`$.
9. $`(4, 2)`$. After the first time, nothing changes any more.
:::

## Self-check

> [!CHECK]
> - What does a shear do with the points on the x-axis?
> - Why is a shadow of a shadow the same shadow?
> - How do you get the mirror from the shadow?

## Checkpoint

One machine is nice. Two in a row are better, and together they're one machine again: [LA20](/tracks/linear-algebra/la20-one-after-the-other).
