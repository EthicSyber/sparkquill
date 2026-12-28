---
title: "DM59: Two teams"
group: "Unit 4: Graphs and networks"
summary: Some networks split into two sides, and one small circle is enough to make it impossible.
---
## What you'll learn

- what a two-sided network is
- how to test it in one go
- why only odd circles are in the way

## Who doesn't get along?

Seven kids go on a trip in two buses. A line means: these two always fight, so they can't be on the same bus.

```graph
alt: Four dots 1 to 4 on the left and three dots a, b and c on the right. There are lines from 1 to a, 1 to b, 2 to a, 3 to b, 3 to c and 4 to c.
grid: none
x: -2.7..2.7
y: -2.2..2.2
segment (-1.98, 1.5) (1.98, 1)
segment (-1.98, 1.49) (1.98, 0.01)
segment (-1.98, 0.5) (1.98, 1)
segment (-1.98, -0.5) (1.98, 0)
segment (-1.98, -0.5) (1.98, -1)
segment (-1.98, -1.5) (1.98, -1)
point (-2, 1.5) "1"
point (-2, 0.5) "2"
point (-2, -0.5) "3"
point (-2, -1.5) "4"
point (2, 1) "a"
point (2, 0) "b"
point (2, -1) "c"
```

This one is easy, because it's already drawn with two sides. Every line goes from the left to the right.

> [!NOTE]
> A network is **bipartite** if you can split its dots into two teams, so that every line goes from one team to the other.

"Bi" is two, as in bicycle. All the $`K_{m,n}`$ from [DM50](/tracks/discrete-math/dm50-famous-networks) are bipartite. In real life, there are usually two **kinds** of things: people and jobs, students and courses, movies and viewers.

## Just try

If the network isn't drawn so nicely, how do you find the teams? You don't have to try all the $`2^n`$ ways to split them. Put any dot into team 1. Then its neighbors **have** to go into team 2, their neighbors into team 1, and so on. There's never a choice. Either it works out, or two dots of the same team have a line between them.

That's BFS from [DM53](/tracks/discrete-math/dm53-ring-by-ring): even rings are team 1, odd rings are team 2. If there are several parts, do it for each one.

## Odd circles

Try it with a triangle. a is in team 1, b in team 2, and c is next to both. It doesn't work. With a ring of 4, it does: 1, 2, 1, 2. In a ring of 5, it goes 1, 2, 1, 2, 1, and the last one is next to the first one.

> [!NOTE]
> A network is bipartite exactly when it has **no circle with an odd length**.

> *One direction:* on a circle, you change the team at every step. To be back in your own team, you need an even number of steps. So a bipartite network has no odd circle.
>
> *The other direction:* say the method fails, and two dots $`u`$ and $`v`$ of the same team have a line between them. Both have a shortest way from the start. Go back on both ways to the last dot they share. From there to $`u`$ and to $`v`$, the lengths are both even or both odd, so their sum is even. With the line from $`u`$ to $`v`$, it's an odd circle. ∎

So there's a short proof in both cases. If it works, show the teams. If it doesn't, show an odd circle. Nobody has to believe you.

## Where you've seen it

- **Trees** have no circles at all, so they're always bipartite: even and odd levels.
- **Cubes** are bipartite: one team has an even number of ones, the other one an odd number. Each step changes one digit.
- A **chessboard** with the moves of a knight: every move goes from white to black or back. That's the invariant from [DM15](/tracks/discrete-math/dm15-what-never-changes). So a knight can't come back to its square after 7 moves.

## At most

How many lines can a bipartite network with 10 dots have? If the teams have $`k`$ and $`10 - k`$ dots, it's at most $`k(10 - k)`$. That's largest in the middle: $`5 \cdot 5 = 25`$. In general, it's at most $`\frac{n^2}{4}`$.

And here's a surprise: with more than $`\frac{n^2}{4}`$ lines, there isn't just some odd circle, there's always a **triangle**. That's Mantel's theorem.

> [!PITFALL]
> No **triangle** isn't enough. The ring $`C_5`$ has no triangle, and it isn't bipartite.

> [!TIP]
> `twoteams({(a, b), (b, c), (c, d), (d, e), (e, f), (f, a), (a, d)})` ([try it](/math#twoteams%28%7B%28a%2C%20b%29%2C%20%28b%2C%20c%29%2C%20%28c%2C%20d%29%2C%20%28d%2C%20e%29%2C%20%28e%2C%20f%29%2C%20%28f%2C%20a%29%2C%20%28a%2C%20d%29%7D%29)) finds the teams, or an odd circle.

## Practice

Is it bipartite?

1. $`C_8`$
2. $`C_9`$
3. $`K_4`$
4. A tree with 100 dots
5. The network with the lines (a, b), (b, c), (c, d), (d, a), (b, d)

Think:

6. How many lines can a bipartite network with 12 dots have at most?
7. And one with 7 dots?
8. A connected network is bipartite. In how many ways can you split it into team 1 and team 2?
9. It has 3 parts and is bipartite. In how many ways can you do it now?

:::solution Answers
1. Yes. Its length is even.
2. No. Its length is odd.
3. No. It has triangles.
4. Yes. A tree has no circles.
5. No. a, b, d is a triangle.
6. $`36`$, because $`6 \cdot 6 = 36`$.
7. $`12`$, because $`3 \cdot 4 = 12`$.
8. $`2`$. Choose the team of one dot, and the rest follows.
9. $`8`$, because $`2^3 = 8`$.
:::

## Self-check

> [!CHECK]
> - Why is there never a choice after the first dot?
> - How do you prove that a network isn't bipartite?
> - Why is every tree bipartite?

## Checkpoint

Two teams are like two colors. If two aren't enough, how many do you need? That's [DM60](/tracks/discrete-math/dm60-how-many-colors), and it makes timetables.
