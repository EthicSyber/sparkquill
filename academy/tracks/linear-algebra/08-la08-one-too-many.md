---
title: "LA8: One too many"
group: "Unit 1: Vectors and their combinations"
summary: If a vector can be mixed from the others, you don't need it.
---
## What you'll learn

- what it means that vectors depend on each other
- how one equation shows it without picking on anybody
- when two or three vectors are independent

## Who can go?

Three paints stand on the table: blue, yellow, and a green that was mixed from both. Which colors do you lose if you throw the green away? None. You can always mix it again.

With vectors, it's the same. Take these three:

```math
\vec{u} = (1, 2, 3), \quad \vec{v} = (2, 1, 0), \quad \vec{w} = (5, 4, 3)
```

Try $`\vec{u} + 2\vec{v}`$. It's $`(1, 2, 3) + (4, 2, 0) = (5, 4, 3)`$, and that's $`\vec{w}`$. So everything that you can mix with $`\vec{w}`$ can be mixed without it. The span stays the same.

> **Vectors are dependent if at least one of them is a mix of the others. If none is, they're independent.**

## Nobody is to blame

Is $`\vec{w}`$ the one that's too many? You could also say $`\vec{u} = \vec{w} - 2\vec{v}`$, so $`\vec{u}`$ is the one that can go. To be fair to all three, bring everything to one side:

```math
\vec{u} + 2\vec{v} - \vec{w} = \vec{0}
```

This is called a **relation**: a mix that gives the zero vector, with weights that aren't all 0. Every vector whose weight isn't 0 can go. Solve for it, and you see how the others replace it.

> **Vectors are dependent exactly when a mix of them gives the zero vector, and not all the weights are 0.**

As a picture, a relation is a closed walk: along $`\vec{u}`$, twice along $`\vec{v}`$, back along $`\vec{w}`$, and you're at home again.

```graph
alt: A closed triangle of arrows. From the origin along u to (3, 1), then along v to (4, 4), and then the arrow w leads back to the origin.
title: u + v + w = 0
size: equal
x: -1..6
y: -1..5
xstep: 1
ystep: 1
vector (0, 0) (3, 1) "u"
vector (3, 1) (4, 4) "v"
vector (4, 4) (0, 0) "w"
```

## Quick answers

You often see it without any calculation:

- **One vector** is dependent only if it's $`\vec{0}`$.
- **Two vectors** are dependent exactly when they're parallel.
- **As soon as** $`\vec{0}`$ **is among them**, they're dependent. $`5 \cdot \vec{0}`$ is $`\vec{0}`$, and 5 isn't 0.
- **Three vectors in the plane** are always dependent. If two of them aren't parallel, their grid covers everything, so the third one is a mix of them.
- **Three vectors in space** are dependent exactly when they lie in one plane through the origin.

> [!PITFALL]
> It isn't enough to compare the vectors in pairs. In the first example, no two of the three are parallel. Still, they're dependent, because all three lie in one plane.

## Why independent is good

If the vectors are independent, there's only **one** way to reach each goal. Why? Suppose there were two different ways to mix the same goal. Take one away from the other, and you get a mix of $`\vec{0}`$ with weights that aren't all 0. That's a relation, and independent vectors don't have one.

So this answers the second question from [LA5](/tracks/linear-algebra/la05-two-pictures-of-one-system): the columns are independent exactly when a system never has more than one solution.

## Practice

Are the vectors independent?

1. $`(2, 6)`$ and $`(3, 9)`$
2. $`(2, 6)`$ and $`(3, 8)`$
3. $`(1, 4)`$, $`(2, 2)`$ and $`(7, 5)`$
4. $`(1, 0, 0)`$, $`(0, 2, 0)`$ and $`(0, 0, 3)`$
5. $`(1, 2, 3)`$, $`(0, 0, 0)`$ and $`(4, 5, 7)`$

Find the numbers.

6. $`\vec{w} = (7, 4)`$ is a mix of $`\vec{u} = (1, 0)`$ and $`\vec{v} = (3, 2)`$. Find the weights $`(a, b)`$ in $`a\vec{u} + b\vec{v} = \vec{w}`$.
7. From $`3\vec{u} - \vec{v} + 2\vec{w} = \vec{0}`$, write $`\vec{v}`$ as a mix of the other two. What's the weight of $`\vec{w}`$?
8. For which $`k`$ are $`(4, k)`$ and $`(6, 9)`$ dependent?
9. From $`2\vec{u} + 0\vec{v} - 6\vec{w} = \vec{0}`$, which multiple of $`\vec{w}`$ is $`\vec{u}`$?

:::solution Answers
1. No. The second one is 1.5 times the first one.
2. Yes
3. No. There are three vectors in the plane, so that's always one too many.
4. Yes. Each one has a direction of its own.
5. No. The zero vector is among them.
6. $`(1, 2)`$
7. $`2`$, because $`\vec{v} = 3\vec{u} + 2\vec{w}`$.
8. $`6`$
9. $`3`$. Here, $`\vec{v}`$ has nothing to do with it.
:::

## Self-check

> [!CHECK]
> - When are vectors dependent?
> - Why isn't it enough to look for parallel pairs?
> - What do you get from independent vectors when you solve a system?

## Checkpoint

For four vectors with five components each, looking at them won't help. But the row moves do: [LA9](/tracks/linear-algebra/la09-only-zeros).
