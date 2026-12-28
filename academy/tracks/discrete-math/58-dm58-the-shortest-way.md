---
title: "DM58: The shortest way"
group: "Unit 4: Graphs and networks"
summary: Settle the nearest dot, look around from there, and repeat. That's how a map finds your route.
---
## What you'll learn

- how Dijkstra's method works
- how to write it down in a table
- when it fails

## When steps aren't equal

In [DM53](/tracks/discrete-math/dm53-ring-by-ring), every line counted as one step. On a map, one road is 2 km and another one is 9. What's the shortest way from a to f?

```graph
alt: Six towns a to f. The lengths are a to b 4, a to c 2, b to c 1, b to d 5, c to d 8, c to e 9, d to e 2, d to f 6 and e to f 3.
grid: none
x: -3.7..3.7
y: -2..2
segment (-2.98, 0.01) (-1.22, 1.29)
segment (-2.98, -0.01) (-1.22, -1.29)
segment (-1.2, 1.28) (-1.2, -1.28)
segment (-1.18, 1.3) (1.18, 1.3)
segment (-1.19, -1.29) (1.19, 1.29)
segment (-1.18, -1.3) (1.18, -1.3)
segment (1.2, 1.28) (1.2, -1.28)
segment (1.22, 1.29) (2.98, 0.01)
segment (1.22, -1.29) (2.98, -0.01)
text (-2.24, 0.84) "4"
text (-2.24, -0.84) "2"
text (-1.44, 0) "1"
text (0, 1.54) "5"
text (0.55, 0.35) "8"
text (0, -1.54) "9"
text (1.44, 0) "2"
text (2.24, 0.84) "6"
text (2.24, -0.84) "3"
point (-3, 0) "a"
point (-1.2, 1.3) "b"
point (-1.2, -1.3) "c"
point (1.2, 1.3) "d"
point (1.2, -1.3) "e"
point (3, 0) "f"
```

## Dijkstra's method

Edsger Dijkstra found it in 1956, in twenty minutes in a café, without pen and paper.

> [!NOTE]
> 1. The start has the distance 0. All the others are open, with the distance ∞.
> 2. Take the open dot with the **smallest** distance, and settle it.
> 3. For each open neighbor: is the way over this dot shorter than what you have? Then write down the new distance, and where you came from.
> 4. Go back to step 2, until the end is settled.

As a table, with each line after one dot is settled:

| Settled | a | b | c | d | e | f |
|---|---|---|---|---|---|---|
| a at 0 | **0** | 4 | 2 | ∞ | ∞ | ∞ |
| c at 2 | | 3 | **2** | 10 | 11 | ∞ |
| b at 3 | | **3** | | 8 | 11 | ∞ |
| d at 8 | | | | **8** | 10 | 14 |
| e at 10 | | | | | **10** | 13 |
| f at 13 | | | | | | **13** |

Look at b: first 4, directly from a. Then c is settled, and over c it's only $`2 + 1 = 3`$. The same happens to d, to e and to f.

For the way, go back: f came from e, e from d, d from b, b from c, c from a. So it's a, c, b, d, e, f, with a length of $`2 + 1 + 5 + 2 + 3 = 13`$. It goes through **all** the towns, and it's still shorter than a, c, e, f, which has only three roads and a length of 14.

## Why is a settled dot final?

> Say $`u`$ is the open dot with the smallest distance $`D`$. Could there be a shorter way to $`u`$? It would have to leave the settled dots at some point, and come to an open dot $`w`$. But the way to $`w`$ alone is at least $`D`$ long, because $`u`$ was the nearest open one. And from $`w`$ on, it only gets longer. So no. ∎

"It only gets longer" is the weak spot. If a line can have a **negative** length, the proof breaks, and so does the method. Lengths and times are never negative. But if the numbers are costs, and some lines earn money, you need another method (it's called Bellman-Ford).

## In a real map

A road network has tens of millions of dots. Dijkstra's method would settle everything around the start in a growing circle, also in the wrong direction. So navigation apps help it: they add a guess for the distance that's still left, such as the straight line. Then it looks toward the goal first. That's called **A star**. And they work out many ways between large junctions in advance.

The internet uses it, too: routers tell each other which lines there are, and each one works out the shortest ways with Dijkstra's method. The protocol is called OSPF.

> [!PITFALL]
> Don't settle a dot just because you've **seen** it. In the first line, b already has the distance 4. But it isn't the smallest one, and it does get better.

> [!TIP]
> `route({(a, b, 4), (a, c, 2), (b, c, 1), (b, d, 5), (c, d, 8), (c, e, 9), (d, e, 2), (d, f, 6), (e, f, 3)}, a, f)` ([try it](/math#route%28%7B%28a%2C%20b%2C%204%29%2C%20%28a%2C%20c%2C%202%29%2C%20%28b%2C%20c%2C%201%29%2C%20%28b%2C%20d%2C%205%29%2C%20%28c%2C%20d%2C%208%29%2C%20%28c%2C%20e%2C%209%29%2C%20%28d%2C%20e%2C%202%29%2C%20%28d%2C%20f%2C%206%29%2C%20%28e%2C%20f%2C%203%29%7D%2C%20a%2C%20f%29)) shows who's settled when.

## Practice

The network has the lines (s, a, 3), (s, b, 8), (a, b, 4), (a, c, 9), (b, c, 1), (b, t, 7), (c, t, 5).

1. Which dot is settled right after s?
2. What's the distance of b in the end?
3. What's the distance of c?
4. How long is the shortest way from s to t?
5. Which way is it?

Think:

6. All the lengths are 1. Which method from this unit does Dijkstra's method turn into?
7. All lengths are doubled. Does the shortest way change?
8. Every line gets 10 longer. Can the shortest way change?
9. A line has the length $`-5`$. Can you trust Dijkstra's method?

:::solution Answers
1. $`a`$, at 3.
2. $`7`$, because $`3 + 4 = 7`$ is shorter than 8.
3. $`8`$, because $`7 + 1 = 8`$.
4. $`13`$, because $`8 + 5 = 13`$. The way over (b, t) has the length 14.
5. s, a, b, c, t
6. BFS, ring by ring.
7. No. All the ways get twice as long, so the shortest one stays the shortest.
8. Yes. A way with many short lines grows more than one with few lines.
9. No. A settled dot could still get a shorter way.
:::

## Self-check

> [!CHECK]
> - Which open dot is settled next?
> - Why can't a settled dot get better?
> - How do you find the way itself at the end?

## Checkpoint

Enough of ways. Next, a question about people: can you split them into two teams, so that nobody is on a team with somebody they don't get along with? [DM59](/tracks/discrete-math/dm59-two-teams) finds out.
