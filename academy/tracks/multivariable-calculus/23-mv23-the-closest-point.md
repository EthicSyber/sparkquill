---
title: "MV23: The closest point"
group: "Unit 2: Peaks and valleys"
summary: Shortest distances, and a trick that gets rid of the root.
---
## What you'll learn

- how to find the point of a surface that's closest to you
- why you can leave out the square root
- how to save a letter with the rule for the surface

## How far is the plane?

A drone starts at the origin and wants to reach the plane $`x + 2y + 2z = 9`$ on the shortest way. Where does it touch the plane?

```graph
alt: The plane x + 2y + 2z = 9 above the origin. The shortest way from the origin to the plane ends at (1, 2, 2).
slider a = 35 (0..360 step 5)
view: a, 25
x: -5.6..5.6
y: -3.3..5.6
surface (9 - x - 2y)/2 for x in -0.5..3.5, y in -0.5..3.5
axes 4, 4, 5
vector (0, 0, 0) (1, 2, 2)
point P = (1, 2, 2) "P"
point (0, 0, 0)
```

The distance from the origin to $`(x, y, z)`$ is $`\sqrt{x^2 + y^2 + z^2}`$. That should be as small as possible. Two ideas make it easy.

**First: drop the root.** If the distance is as small as possible, its square is, too. So look for the lowest value of

```math
d^2 = x^2 + y^2 + z^2
```

> **The smallest distance and the smallest square of the distance are at the same point.** The square has much nicer derivatives.

**Second: use the rule.** The point has to be on the plane, so $`x = 9 - 2y - 2z`$. Put that in, and only two letters are left, without any rule:

```math
g(y, z) = (9 - 2y - 2z)^2 + y^2 + z^2
```

Now it's a normal valley:

```math
\begin{aligned}
g_y &= -4(9 - 2y - 2z) + 2y = 0 \quad\Rightarrow\quad 10y + 8z = 36 \\
g_z &= -4(9 - 2y - 2z) + 2z = 0 \quad\Rightarrow\quad 8y + 10z = 36
\end{aligned}
```

So $`y = z = 2`$, and $`x = 9 - 4 - 4 = 1`$. The closest point is $`(1, 2, 2)`$, and the distance is $`\sqrt{1 + 4 + 4} = 3`$.

## Look at the answer

$`(1, 2, 2)`$ are exactly the numbers in front of the letters in $`x + 2y + 2z = 9`$. That's the arrow that's perpendicular to the plane ([PC24](/tracks/precalculus/pc24-planes)). Of course: **the shortest way to a plane is straight into it, at a right angle.** The calculus has found that all by itself.

That gives a shortcut for planes: walk from your point in the direction of this arrow until you hit the plane.

## It works for curved surfaces, too

Which points of the surface $`z^2 = xy + 4`$ are closest to the origin? Put in $`z^2`$ directly, there's no need to solve for $`z`$:

```math
d^2 = x^2 + y^2 + xy + 4
```

Both slopes are 0 only at $`x = y = 0`$. There $`z^2 = 4`$, so there are two closest points: $`(0, 0, 2)`$ and $`(0, 0, -2)`$, both with the distance 2.

> [!PITFALL]
> At the end, don't forget the root. $`d^2 = 9`$ means that the distance is 3. And to a point that isn't the origin, the square is $`(x - a)^2 + (y - b)^2 + (z - c)^2`$.

> [!TIP]
> `critical((9 - 2y - 2z)^2 + y^2 + z^2)` ([try it](/math#critical%28%289%20-%202y%20-%202z%29%5E2%20%2B%20y%5E2%20%2B%20z%5E2%29)) finds $`y`$ and $`z`$, and `distance((0, 0), (3, 4))` ([try it](/math#distance%28%280%2C%200%29%2C%20%283%2C%204%29%29)) gives a distance.

## Practice

1. Which point of the line $`x + 2y = 5`$ is closest to the origin?
2. How far away is it?
3. Which point of the plane $`x + 2y + z = 6`$ is closest to the origin?
4. How far away is it?
5. A well should be dug for three houses at $`(0, 0)`$, $`(6, 0)`$ and $`(0, 3)`$. The sum of the **squares** of the distances should be as small as possible. Where?
6. How large is this sum?
7. How far is the surface $`z^2 = xy + 9`$ from the origin?
8. Which point of the plane $`x + y + z = 12`$ is closest to $`(1, 2, 3)`$?
9. What's the square of that distance?

:::solution Answers
1. $`(1, 2)`$. $`(5 - 2y)^2 + y^2`$ is lowest at $`y = 2`$.
2. $`\sqrt{5}`$. $`\sqrt{1 + 4}`$
3. $`(1, 2, 1)`$. The arrow $`(1, 2, 1)`$ gives $`1 + 4 + 1 = 6`$, so it hits the plane right at its tip.
4. $`\sqrt{6}`$
5. $`(2, 1)`$. The mean of the x's and the mean of the y's
6. $`30`$. $`5 + 17 + 8`$
7. $`3`$. At $`(0, 0, 3)`$ and $`(0, 0, -3)`$
8. $`(3, 4, 5)`$. 6 is missing, and the arrow $`(1, 1, 1)`$ brings 3 with each step. So take two steps.
9. $`12`$. $`4 + 4 + 4`$
:::

## Self-check

> [!CHECK]
> - Why can you leave out the root?
> - What do you do with the equation of the plane?
> - At which angle does the shortest way meet a plane?

## Checkpoint

You've used a rule to get rid of a letter. The same trick builds the cheapest box in the world: [MV24](/tracks/multivariable-calculus/mv24-the-best-box).
