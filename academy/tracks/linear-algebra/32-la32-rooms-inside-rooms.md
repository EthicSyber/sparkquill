---
title: "LA32: Rooms inside rooms"
group: "Unit 3: Spaces and bases"
summary: A line or a plane through the origin is a small world of its own. Adding and stretching never leads out of it.
---
## What you'll learn

- what a subspace is
- how to test it with three questions
- why every span and every solution of $`A\vec{x} = \vec{0}`$ is one

## You can't get out

Stand on a flat floor that goes on forever, with the origin at your feet. Take any two arrows that lie on the floor and add them: the sum lies on the floor. Stretch an arrow, turn it around: it's still on the floor. With the two moves of linear algebra, you never get off it.

A set of vectors like that is called a **subspace**. It's a small room inside a larger one, and everything that you've learned works inside of it, too.

> **A subspace contains the zero vector, and adding and stretching never leads out of it.**

## Three questions

Ask them about any set of vectors:

1. Is $`\vec{0}`$ in it?
2. If $`\vec{u}`$ and $`\vec{v}`$ are in it, is $`\vec{u} + \vec{v}`$ in it, too?
3. If $`\vec{u}`$ is in it, is every multiple $`c\vec{u}`$ in it, too?

*Is the line* $`y = 2x`$ *a subspace of the plane?* $`(0, 0)`$ is on it. A point on it looks like $`(a, 2a)`$. Add two of them:

```math
(a, 2a) + (b, 2b) = (a + b, 2(a + b))
```

That's on the line again. And $`c \cdot (a, 2a) = (ca, 2ca)`$ is, too. So yes.

*What about* $`y = 2x + 1`$*?* No. $`(0, 0)`$ isn't on it, and the first question already ends the test.

*What about all points with* $`x \ge 0`$ *and* $`y \ge 0`$*?* The sum of two of them is fine. But $`-1`$ times $`(1, 1)`$ is $`(-1, -1)`$, and that's outside. No.

```graph
alt: The line y = 2x, which goes through the origin, and the dashed line y = 2x + 1, which doesn't. Two points A and B can be moved, and the sum of both is drawn.
title: Only one of these lines is a subspace
size: equal
x: -5..5
y: -5..5
xstep: 1
ystep: 1
slider a = 1 (-2..2 step 0.5)
slider b = -1.5 (-2..2 step 0.5)
line (0, 0) (1, 2)
dashed line (0, 1) (1, 3)
vector (0, 0) (a, 2*a + 1) "u"
vector (0, 0) (b, 2*b + 1) "v"
point (a + b, 2*a + 2*b + 2) "u + v"
```

The two arrows end on the dashed line, but their sum never does. It misses the line by 1, whatever you choose.

## Where they come from

You've met subspaces in two ways already, and these are the two that matter.

**A span is a subspace.** The mixes of $`\vec{u}`$ and $`\vec{v}`$ stay mixes when you add them or stretch them ([LA6](/tracks/linear-algebra/la06-everything-you-can-reach)).

**The solutions of** $`A\vec{x} = \vec{0}`$ **are a subspace.** If $`A`$ sends $`\vec{u}`$ and $`\vec{v}`$ to zero, then it sends their sum to zero as well, because $`A`$ is linear:

```math
A(\vec{u} + \vec{v}) = A\vec{u} + A\vec{v}
```

Zero plus zero is zero. The same goes for $`c\vec{u}`$. So the plane $`x + y + z = 0`$ is a subspace of space, and you can see it without any test: it's the solutions of one equation with a 0 on the right.

## All of them

In the plane, there are only three kinds of subspaces: the origin alone, a line through the origin, and the whole plane. In space, there's one more kind, planes through the origin. In 100 dimensions, there are 101 kinds, and nobody can draw most of them. But the three questions stay the same.

> [!PITFALL]
> The solutions of $`A\vec{x} = \vec{b}`$ with another $`\vec{b}`$ are **not** a subspace. They're a subspace that has been moved away from the origin, as in [LA15](/tracks/linear-algebra/la15-traffic-that-adds-up).

> [!TIP]
> "Equal to 0" is a good sign, and "equal to 1" a bad one. So is a square or a product of letters.

## Practice

Is it a subspace?

1. All $`(x, y)`$ with $`y = -3x`$
2. All $`(x, y)`$ with $`x + y = 4`$
3. All $`(x, y, z)`$ with $`2x - y + z = 0`$
4. All $`(x, y)`$ with $`xy = 0`$
5. Only the zero vector
6. All $`(x, y)`$ with whole numbers $`x`$ and $`y`$

Now some numbers.

7. $`(2, 5, k)`$ lies in the subspace $`x + y + z = 0`$. What's $`k`$?
8. A subspace of $`\mathbb{R}^3`$ contains $`(1, 2, 0)`$ and $`(0, 1, 1)`$. Then it also contains $`(3, 5, k)`$ for one number $`k`$. Which one do you get from these two alone?
9. A subspace of the plane contains $`(1, 0)`$ and $`(1, 1)`$. Does it have to contain $`(7, -3)`$?

:::solution Answers
1. Yes
2. No. $`(0, 0)`$ isn't in it.
3. Yes
4. No. $`(1, 0)`$ and $`(0, 1)`$ are in it, but their sum $`(1, 1)`$ isn't.
5. Yes, it's the smallest one.
6. No. Half of $`(1, 0)`$ isn't in it.
7. $`-7`$
8. $`-1`$, because $`3 \cdot (1, 2, 0) - (0, 1, 1) = (3, 5, -1)`$.
9. Yes. These two aren't parallel, so it's the whole plane.
:::

## Self-check

> [!CHECK]
> - Which three questions do you ask?
> - Why isn't the line y = 2x + 1 a subspace?
> - Which two kinds of sets are always subspaces?

## Checkpoint

Each matrix comes with a few subspaces of its own. The first one holds everything that disappears: [LA33](/tracks/linear-algebra/la33-what-gets-lost).
