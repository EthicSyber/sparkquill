---
title: "GE34: The theorem of Pythagoras"
group: "Unit 5: Right triangles"
summary: Two short lines of algebra, and you have the most famous formula in mathematics.
---
## What you'll learn

- the theorem of Pythagoras, and why it's true
- how to find the third side of a right triangle
- a second proof, with a picture

## Add two equations

From the last lesson you know that $`a^2 = c \cdot p`$ and $`b^2 = c \cdot q`$, where $`p`$ and $`q`$ are the pieces of the hypotenuse. Add the two equations. On the left you get $`a^2 + b^2`$, and on the right you can take out the common factor:

```math
c \cdot p + c \cdot q = c \cdot (p + q)
```

But $`p + q`$ is the whole hypotenuse $`c`$. So:

> **In a right triangle, $`a^2 + b^2 = c^2`$.** The squares of the legs add up to the square of the hypotenuse.

That's the **theorem of Pythagoras**.

## As a picture

$`a^2`$ is the area of a square with the side $`a`$. So the theorem says: the squares on the two legs together cover as much as the square on the hypotenuse.

```graph
alt: A right triangle with the legs 3 and 4 and the hypotenuse 5. On each side stands a square. The two smaller squares hold 9 and 16, and the large one holds 25.
title: 9 + 16 = 25
grid: none
x: -4.6..8.4
y: -4.6..7.6
polygon (0, 0) (4, 0) (0, 3)
polygon (0, 0) (4, 0) (4, -4) (0, -4)
polygon (0, 0) (0, 3) (-3, 3) (-3, 0)
polygon (4, 0) (0, 3) (3, 7) (7, 4)
angle (4, 0) (0, 0) (0, 3)
text (2, -2) "16"
text (-1.5, 1.5) "9"
text (3.5, 3.5) "25"
```

## Find the hypotenuse

*The legs are 5 and 12 long. How long is the hypotenuse?*

```math
\begin{aligned}
c^2 &= 5^2 + 12^2 && \text{compute the squares} \\
c^2 &= 169
\end{aligned}
```

So $`c = \sqrt{169} = 13`$. The equation has the solution -13 as well, but no side is -13 long.

## Find a leg

*The hypotenuse is 10, and one leg is 6 long.* Put in what you know, and solve:

```math
\begin{aligned}
6^2 + b^2 &= 10^2 && \text{subtract } 6^2 \\
b^2 &= 100 - 36 && \text{subtract} \\
b^2 &= 64
\end{aligned}
```

$`b = \sqrt{64} = 8`$.

> [!PITFALL]
> $`\sqrt{a^2 + b^2}`$ isn't $`a + b`$. With 3 and 4 you'd get 7, but the hypotenuse is 5. A shortcut across a corner is always shorter than the way around ([GE18](/tracks/geometry/ge18-the-longest-side)).

> [!TIP]
> First ask: am I looking for the hypotenuse? Then **add** the squares. If it's a leg, **subtract**. Then check that the hypotenuse is the longest side.

## Roots are fine

Most right triangles don't come out even. *The legs are 2 and 6 long:* $`c = \sqrt{4 + 36} = \sqrt{40} = 2\sqrt{10}`$, about 6.32. Leave the root when you go on calculating, and round at the end ([AL35](/tracks/algebra/al35-simplify-roots)).

## A second proof

There are hundreds of them. Here's one you can see. Put four copies of the triangle into a large square with the side $`a + b`$, so that a tilted square is left in the middle:

```graph
alt: A large square with a right triangle in each corner. The hypotenuses of the four triangles form a tilted square in the middle.
title: Four triangles and a square
grid: none
x: -0.8..7.8
y: -0.7..7.7
polygon (0, 0) (2.6, 0) (0, 4.4)
polygon (2.6, 0) (7, 0) (7, 2.6)
polygon (7, 2.6) (7, 7) (4.4, 7)
polygon (4.4, 7) (0, 7) (0, 4.4)
text (1.3, -0.4) "a"
text (4.8, -0.4) "b"
text (-0.4, 2.2) "b"
text (-0.4, 5.7) "a"
text (3.5, 3.5) "c²"
```

Two of the triangles together make a rectangle with the sides $`a`$ and $`b`$, so all four cover $`2ab`$. The large square covers $`(a + b)^2`$. What's left for the tilted one?

```math
\begin{aligned}
c^2 &= (a + b)^2 - 2ab && \text{multiply out} \\
c^2 &= a^2 + 2ab + b^2 - 2ab && \text{add like terms} \\
c^2 &= a^2 + b^2
\end{aligned}
```

And the tilted shape really is a square: its sides are equal, and at each of its corners the two sharp angles of the triangle take 90° of the 180°.

## Practice

$`a`$ and $`b`$ are the legs, and $`c`$ is the hypotenuse.

1. $`a = 6`$ and $`b = 8`$. How long is $`c`$?
2. $`a = 8`$ and $`b = 15`$. How long is $`c`$?
3. $`c = 13`$ and $`a = 12`$. How long is $`b`$?
4. $`c = 25`$ and $`b = 7`$. How long is $`a`$?
5. $`a = 1.5`$ and $`b = 2`$. How long is $`c`$?
6. $`a = 3`$ and $`b = 6`$. Find $`c`$ as a simplified root.
7. $`c = 9`$ and $`a = 7`$. Find $`b`$ as a simplified root.
8. One leg is 7 longer than the other, and the hypotenuse is 17. How long is the shorter leg?
9. The squares on the legs cover 20 and 29. How long is the hypotenuse?

:::solution Answers
1. 10, because $`\sqrt{6^2 + 8^2} = 10`$.
2. 17, because $`\sqrt{8^2 + 15^2} = 17`$.
3. 5, because $`\sqrt{13^2 - 12^2} = 5`$.
4. 24, because $`\sqrt{25^2 - 7^2} = 24`$.
5. 2.5, because $`\sqrt{1.5^2 + 2^2} = 2.5`$.
6. $`3\sqrt{5}`$, because $`\sqrt{9 + 36} = \sqrt{45} = 3\sqrt{5}`$.
7. $`4\sqrt{2}`$, because $`\sqrt{81 - 49} = \sqrt{32} = 4\sqrt{2}`$.
8. 8. $`x^2 + (x + 7)^2 = 289`$ has the solutions 8 and -15, and a length is positive.
9. 7, because $`\sqrt{20 + 29} = 7`$.
:::

## Self-check

> [!CHECK]
> - What does the theorem need before you may use it?
> - When do you add the squares, and when do you subtract?
> - Which triangles in the first proof are similar?

## Checkpoint

Right triangles hide everywhere, in rectangles, in boxes and between any two points: [GE35](/tracks/geometry/ge35-find-the-right-triangle).
