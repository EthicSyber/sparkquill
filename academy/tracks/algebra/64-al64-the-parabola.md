---
title: "AL64: The parabola and its vertex"
group: "Unit 7: Quadratic equations"
summary: Every quadratic draws the same kind of curve. Three numbers say how wide it is and where it stands.
---
## What you'll learn

- what the graph of a quadratic looks like
- how a number in front changes its shape
- how to read the vertex off a square

## The curve of a square

The graph of $`y = x^2`$ is called a **parabola**. You know its table: 0 gives 0, and 1 and -1 both give 1, and 2 and -2 both give 4. So the left half is the mirror image of the right half.

The mirror line is the **axis of symmetry**, and the point where the curve turns back is the **vertex**.

You see parabolas in the path of a ball, in the jet of a fountain, and in the dish of a satellite antenna.

## The number in front

What does $`a`$ do in $`y = ax^2`$? It multiplies every height:

- $`a`$ **positive:** the curve opens upward, and the vertex is its **lowest** point.
- $`a`$ **negative:** it opens downward, and the vertex is its **highest** point.
- **Far from 0**, such as 3 or -3: narrow. The heights grow faster.
- **Close to 0**, such as $`\frac{1}{4}`$: wide.

```graph
alt: Three parabolas with the vertex at the origin. 3x^2 is narrow and opens upward, x^2/4 is wide and opens upward, and -x^2 opens downward.
title: Narrow, wide, upside down
x: -4..4
y: -5..6
xstep: 1
ystep: 1
y = 3x^2
y = x^2/4
y = -x^2
```

## Moving it

You can push the curve anywhere without changing its shape. This is the **vertex form**:

```math
y = a(x - h)^2 + k
```

The vertex is at $`(h, k)`$. Why? The square is 0 when $`x = h`$, and there $`y = k`$. Everywhere else the square is positive, so the curve goes up from there, or down if $`a`$ is negative.

Move the sliders, and watch the vertex:

```graph
alt: A parabola with its vertex marked. Three sliders change a, h and k. At the start it opens upward with the vertex at (1, -2).
title: y = a(x - h)^2 + k
x: -6..6
y: -6..6
xstep: 1
ystep: 1
slider a = 1 (-3..3 step 0.5)
slider h = 1 (-4..4 step 0.5)
slider k = -2 (-4..4 step 0.5)
y = a*(x - h)^2 + k
point (h, k) "vertex"
```

| Equation | Vertex | Opens |
|---|---|---|
| $`y = (x - 3)^2 + 2`$ | (3, 2) | upward |
| $`y = -2(x + 1)^2 + 5`$ | (-1, 5) | downward |
| $`y = x^2 - 4`$ | (0, -4) | upward |

> [!PITFALL]
> The sign inside the parentheses is turned around. $`(x + 1)^2`$ is $`(x - (-1))^2`$, so the curve moves to the **left**, to -1. Ask which $`x`$ makes the square 0, and you can't go wrong. The $`k`$ outside keeps its sign.

> [!NOTE]
> Now you can see the solutions too. $`(x - 3)^2 + 2 = 0`$ can't have any: the lowest point is at the height 2, and the curve opens upward.

## Practice

1. What is the vertex of $`y = (x - 5)^2 + 1`$?
2. What is the vertex of $`y = (x + 5)^2 - 1`$?
3. What is the vertex of $`y = -2(x - 1)^2 + 8`$?
4. What is the vertex of $`y = x^2 - 6`$?
5. What is the vertex of $`y = 3(x + 2)^2`$?
6. Which way does $`y = -(x + 4)^2 + 1`$ open?
7. Which one is narrower, $`y = \frac{1}{3} x^2`$ or $`y = 2x^2`$?
8. The curve $`y = x^2`$ is moved 4 to the right and 7 down. What's its equation?
9. What are the zeros of $`(x - 1)^2 - 9`$?

:::solution Answers
1. $`(5, 1)`$
2. $`(-5, -1)`$
3. $`(1, 8)`$. It's the highest point.
4. $`(0, -6)`$
5. $`(-2, 0)`$. It touches the x-axis there.
6. Downward, because the number in front is negative.
7. $`y = 2x^2`$, because its heights grow faster.
8. $`y = (x - 4)^2 - 7`$
9. $`x = 4 \text{ or } x = -2`$
:::

## Self-check

> [!CHECK]
> - What do you call the point where the curve turns?
> - Where's the vertex of $`y = (x + 6)^2`$?
> - How can you tell from the equation that the vertex is the highest point?

## Checkpoint

In vertex form you can read off everything. But most equations come as $`ax^2 + bx + c`$. How to find the vertex there, and how to sketch the curve, is in [AL65](/tracks/algebra/al65-draw-a-parabola).
