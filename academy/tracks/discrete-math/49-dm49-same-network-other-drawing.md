---
title: "DM49: Same network, other drawing"
group: "Unit 4: Graphs and networks"
summary: Two drawings can look different and still be the same network with other names.
---
## What you'll learn

- when two networks are the same
- how to show that they are
- how to show that they aren't

## Star and ring

Here are two networks with five dots each:

```graph
alt: Five dots a to e in a circle. Each one is linked to the next one, and e is linked to a.
grid: none
x: -2.22..2.22
y: -1.99..2.3
segment (0.02, 1.59) (1.5, 0.5)
segment (1.51, 0.47) (0.95, -1.27)
segment (0.92, -1.29) (-0.92, -1.29)
segment (-0.95, -1.27) (-1.51, 0.47)
segment (-1.5, 0.5) (-0.02, 1.59)
point (0, 1.6) "a"
point (1.52, 0.49) "b"
point (0.94, -1.29) "c"
point (-0.94, -1.29) "d"
point (-1.52, 0.49) "e"
```

```graph
alt: Five dots 1 to 5 in a circle. There are lines from 1 to 3, 3 to 5, 5 to 2, 2 to 4 and 4 to 1, so it looks like a star.
grid: none
x: -2.22..2.22
y: -1.99..2.3
segment (0.01, 1.58) (0.93, -1.27)
segment (0.92, -1.28) (-1.5, 0.48)
segment (-1.5, 0.49) (1.5, 0.49)
segment (1.5, 0.48) (-0.92, -1.28)
segment (-0.93, -1.27) (-0.01, 1.58)
point (0, 1.6) "1"
point (1.52, 0.49) "2"
point (0.94, -1.29) "3"
point (-0.94, -1.29) "4"
point (-1.52, 0.49) "5"
```

One is a ring, and the other one is a star. They look very different. But walk along the lines of the star, from 1: 1, 3, 5, 2, 4, and back to 1. That's a ring, too! Give each dot of the first drawing a partner:

| First | a | b | c | d | e |
|---|---|---|---|---|---|
| Second | 1 | 3 | 5 | 2 | 4 |

There's a line from a to b, and there's one from 1 to 3. There's one from b to c, and one from 3 to 5. All five lines fit, and where there's no line on the left, there's none on the right.

> [!NOTE]
> Two networks are **isomorphic** if there's a bijective function $`f`$ from the dots of one to the dots of the other, so that $`u`$ and $`v`$ are linked exactly when $`f(u)`$ and $`f(v)`$ are linked. Then they're the same network with other names.

"Isomorphic" is Greek for "same shape". It's an equivalence relation, as in [DM26](/tracks/discrete-math/dm26-the-same-in-a-way): every network is like itself, the partners work in both directions, and you can do two of them after each other.

## How to show that they're different

You'd have to try all $`5! = 120`$ ways to give out partners. Usually there's a shortcut. Look for something that doesn't depend on names, an **invariant** as in [DM15](/tracks/discrete-math/dm15-what-never-changes):

- the number of dots
- the number of lines
- the list of degrees
- how many triangles there are
- whether everything hangs together

If one of them is different, the networks are different. Done.

## Same degrees, different network

But if they're all equal, you haven't proved anything yet. Look at these two:

```graph
alt: Six dots a to f in a circle. Each one is linked to the next one, and f is linked to a.
grid: none
x: -2.09..2.09
y: -2.3..2.3
segment (0.02, 1.59) (1.37, 0.81)
segment (1.39, 0.78) (1.39, -0.78)
segment (1.37, -0.81) (0.02, -1.59)
segment (-0.02, -1.59) (-1.37, -0.81)
segment (-1.39, -0.78) (-1.39, 0.78)
segment (-1.37, 0.81) (-0.02, 1.59)
point (0, 1.6) "a"
point (1.39, 0.8) "b"
point (1.39, -0.8) "c"
point (0, -1.6) "d"
point (-1.39, -0.8) "e"
point (-1.39, 0.8) "f"
```

```graph
alt: Two triangles that aren't linked to each other: 1, 2, 3 and 4, 5, 6.
grid: none
x: -2.9..3.1
y: -1.5..1.5
segment (-2.19, -0.78) (-1.31, 0.78)
segment (-1.29, 0.78) (-0.41, -0.78)
segment (-0.42, -0.8) (-2.18, -0.8)
segment (0.61, -0.78) (1.49, 0.78)
segment (1.51, 0.78) (2.39, -0.78)
segment (2.38, -0.8) (0.62, -0.8)
point (-2.2, -0.8) "1"
point (-1.3, 0.8) "2"
point (-0.4, -0.8) "3"
point (0.6, -0.8) "4"
point (1.5, 0.8) "5"
point (2.4, -0.8) "6"
```

Both have 6 dots, 6 lines, and only the degree 2. But one of them has two triangles, and the other one has none. So they're different.

> [!PITFALL]
> "All the numbers I checked are equal" is no proof that two networks are the same. You need the partners. One difference is a proof that they aren't.

## A hard question

For 5 dots, a computer tries all 120 ways at once. For 60 dots, there are more ways than atoms in the universe. Nobody knows a method that's guaranteed to be quick for every network, and nobody has proved that there's none. In real life, clever programs do it for thousands of dots.

It matters: a molecule is a network of atoms, and a chemist wants to know whether it's in the database already.

> [!TIP]
> `samenet({(a, b), (b, c), (c, d), (d, e), (e, a)}, {(1, 3), (3, 5), (5, 2), (2, 4), (4, 1)})` ([try it](/math#samenet%28%7B%28a%2C%20b%29%2C%20%28b%2C%20c%29%2C%20%28c%2C%20d%29%2C%20%28d%2C%20e%29%2C%20%28e%2C%20a%29%7D%2C%20%7B%281%2C%203%29%2C%20%283%2C%205%29%2C%20%285%2C%202%29%2C%20%282%2C%204%29%2C%20%284%2C%201%29%7D%29)) finds the partners.

## Practice

Are the two networks the same?

1. One has the lines (a, b), (b, c), (c, d), the other one has (1, 2), (1, 3), (1, 4).
2. One has the lines (a, b), (b, c), (c, d), the other one has (1, 3), (3, 2), (2, 4).
3. One is a ring with 4 dots. The other one has the lines (1, 2), (2, 3), (3, 1), (3, 4).
4. One is a ring with 4 dots. The other one has the lines (1, 3), (3, 2), (2, 4), (4, 1).

Think:

5. How many different networks are there with 3 dots, if names don't count?
6. And with 4 dots and exactly 2 lines?
7. In a network, a has degree 3 and all the others have degree 1. Its partner in an isomorphic network is $`f(a)`$. What's the degree of $`f(a)`$?
8. Two networks have the same degrees. Are they isomorphic?
9. In how many ways can you give the dots of a triangle partners in another triangle, so that all lines fit?

:::solution Answers
1. No. The degree 3 is only in the second one.
2. Yes. Take a, b, c, d to 1, 3, 2, 4.
3. No. The second one has a triangle.
4. Yes. It's the ring 1, 3, 2, 4.
5. $`4`$: with 0, 1, 2 or 3 lines.
6. $`2`$. The two lines share a dot, or they don't.
7. $`3`$, because a degree doesn't depend on names.
8. Not always. A ring with 6 dots and two triangles have the same degrees.
9. $`6`$, because every order works: $`3! = 6`$.
:::

## Self-check

> [!CHECK]
> - What does an isomorphism keep?
> - How do you prove that two networks are different?
> - Why aren't equal degrees enough?

## Checkpoint

Some networks come up so often that they have names of their own. Meet them in [DM50](/tracks/discrete-math/dm50-famous-networks).
