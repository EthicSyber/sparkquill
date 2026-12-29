---
title: "AB33: Where can it go?"
group: "Unit 3: Groups at work"
summary: Follow one thing through all the moves. The places it reaches are its orbit, and the orbits cut the world into pieces.
---
## What you'll learn

- what an orbit is
- why orbits never overlap
- how orbits show what's impossible

## Follow one thing

Take six things and two moves: $`a = (1\;2\;3)`$ and $`b = (5\;6)`$. Where can 1 go? To 2 and 3, and nowhere else. 4 never moves. 5 and 6 swap places.

> [!NOTE]
> The **orbit** of $`x`$ is the set of all places $`g \cdot x`$ where the group can bring it.

So here are three orbits: $`\{1, 2, 3\}`$, $`\{4\}`$ and $`\{5, 6\}`$.

You don't need the whole group to find them. Follow the moves that make it, again and again, until nothing new comes up. It's the same search as in a network in [DM53](/tracks/discrete-math/dm53-ring-by-ring).

## No overlap

> If $`y`$ is in the orbit of $`x`$, then $`x`$ is in the orbit of $`y`$: go back with $`g^{-1}`$. And if two orbits share a member, you can go from one to the other through it. So they're the same orbit. ∎

Each thing is in exactly one orbit. You've seen that twice already: loops are the orbits of a single permutation, and the classes of conjugates in [AB25](/tracks/abstract-algebra/ab25-sort-them-into-classes) are the orbits of a group that acts on itself.

## What the orbits tell you

If there's only one orbit, everything can go everywhere. Such an action is called **transitive**. The corners of a square are one orbit: every corner can go to every place.

If there are more, there are walls. Look at Rubik's cube. It has $`6 \cdot 8 = 48`$ stickers that can move, because the six in the middle of each face only turn in place. The 48 stickers have **two** orbits: 24 stickers at the corners, and 24 at the edges. No series of turns ever brings a sticker from a corner to an edge.

If you turn only the right side and the top of the cube, there are more walls. The corner stickers that move are one orbit of 18, but the edge stickers fall into two orbits of 7. So an edge that starts the right way up can never come back flipped, no matter how long you turn these two faces.

> [!PITFALL]
> An orbit says where **one** thing can go. It doesn't say that you can send two things where you want at the same time. On the square, 1 can go to 3 and 2 can go to 4. But 1 can't stay while 2 goes to 3.

> [!TIP]
> `orbits({R, U})` ([try it](/math#orbits%28%7BR%2C%20U%7D%29)) shows the orbits of the 48 stickers when only two faces turn.

## Practice

How many orbits are there?

1. $`(1\;2)`$ and $`(2\;3)`$ on the things 1 to 5
2. $`(1\;2\;3)(4\;5)`$ on 1 to 6
3. $`(1\;3\;5)`$ and $`(2\;4)`$ on 1 to 5
4. $`D_4`$ on the four sides and the two diagonals together
5. The turns by 0°, 120° and 240° on the 6 corners of a hexagon
6. $`S_3`$ on its own members, with $`g`$ sending $`x`$ to $`gxg^{-1}`$

And now:

7. How many places can a corner sticker of the cube reach, its own included?
8. How large is the orbit of 1 for $`(1\;2)(3\;4)`$ and $`(1\;3)(2\;4)`$?
9. A group acts on its own members, and $`g`$ sends $`x`$ to $`gx`$. How many orbits are there?

:::solution Answers
1. $`3`$. $`\{1, 2, 3\}`$, $`\{4\}`$ and $`\{5\}`$.
2. $`3`$. $`\{1, 2, 3\}`$, $`\{4, 5\}`$ and $`\{6\}`$.
3. $`2`$. The odd numbers and the even ones.
4. $`2`$. A side never becomes a diagonal.
5. $`2`$. Every second corner is in the same orbit.
6. $`3`$. The classes: $`e`$, the swaps, and the loops of 3.
7. $`24`$. All places of corner stickers.
8. $`4`$. To 2 with the first, to 3 with the second, and to 4 with both.
9. $`1`$. From $`x`$ to $`y`$, take $`g = yx^{-1}`$.
:::

## Self-check

> [!CHECK]
> - What's the orbit of a thing?
> - Why can't two orbits share only a few things?
> - Which stickers of the cube can never swap places?
