---
title: "DM53: Ring by ring"
group: "Unit 4: Graphs and networks"
summary: Go out from the start one step at a time, and you find the way with the fewest steps.
---
## What you'll learn

- how to find the way with the fewest steps
- why it can't be shorter
- how to solve a riddle with a network

## Like a wave

Throw a stone into the water, and a ring runs out from it. Do the same in a network. The start is ring 0. Its neighbors are ring 1. Everything new next to ring 1 is ring 2, and so on.

```graph
alt: Eight dots. The start s is linked to a and b, a to c, b to d, c to d and e, d to f, and e and f to the end t.
grid: none
x: -3.7..3.7
y: -1.8..1.8
segment (-2.98, 0.01) (-1.62, 1.09)
segment (-2.98, -0.01) (-1.62, -1.09)
segment (-1.58, 1.1) (-0.02, 1.1)
segment (-1.58, -1.1) (-0.02, -1.1)
segment (0, 1.08) (0, -1.08)
segment (0.02, 1.1) (1.58, 1.1)
segment (0.02, -1.1) (1.58, -1.1)
segment (1.62, 1.09) (2.98, 0.01)
segment (1.62, -1.09) (2.98, -0.01)
point (-3, 0) "s"
point (-1.6, 1.1) "a"
point (-1.6, -1.1) "b"
point (0, 1.1) "c"
point (0, -1.1) "d"
point (1.6, 1.1) "e"
point (1.6, -1.1) "f"
point (3, 0) "t"
```

From s, the rings are:

| Ring | Dots |
|---|---|
| 0 | s |
| 1 | a, b |
| 2 | c, d |
| 3 | e, f |
| 4 | t |

So t is 4 steps away. For the way itself, note for each dot where you came from, and go back from the end: t came from e, e from c, c from a, a from s. So it's s, a, c, e, t.

This is called **breadth-first search**, or BFS.

> [!NOTE]
> Ring $`k`$ holds exactly the dots with the distance $`k`$ from the start. So BFS finds a way with the fewest steps.

> *Why?* By induction. Ring 0 is right. A dot with the distance $`k + 1`$ has a neighbor with the distance $`k`$ on its shortest way, so it gets found from ring $`k`$ at the latest. And it can't be found earlier, because then it would be nearer. ∎

## A queue

In a program, the dots wait in a line, like people in a shop. Take the first one, and put its new neighbors at the end:

```python
from collections import deque

def distances(net, start):
    far = {start: 0}
    waiting = deque([start])
    while waiting:
        dot = waiting.popleft()
        for near in net[dot]:
            if near not in far:
                far[near] = far[dot] + 1
                waiting.append(near)
    return far
```

Each dot gets into the queue once, and each line is looked at twice. So even with millions of dots, it takes only seconds.

## Riddles are networks

A farmer has to cross a river with a wolf, a goat and a cabbage. The boat has room for the farmer and one more. Without the farmer, the wolf eats the goat, and the goat eats the cabbage.

What are the dots? Every **situation**: who's on which side. That's $`2^4 = 16`$ of them, and 10 are allowed. A line joins two situations if one crossing turns one into the other. And the question is: what's the shortest way from "all on the left" to "all on the right"? BFS answers it: 7 crossings.

1. Take the goat over.
2. Go back alone.
3. Take the wolf over.
4. Bring the goat **back**.
5. Take the cabbage over.
6. Go back alone.
7. Take the goat over.

Rubik's cube, a chess problem, the route of a robot: whenever there are situations and moves, there's a network, and BFS finds the shortest solution. The only trouble is the size. Rubik's cube has about $`4.3 \cdot 10^{19}`$ situations.

> [!PITFALL]
> BFS counts **steps**. If the lines have different lengths, the way with the fewest steps isn't always the shortest one. That's what [DM58](/tracks/discrete-math/dm58-the-shortest-way) is for.

> [!TIP]
> `hops({(s, a), (s, b), (a, c), (b, d), (c, d), (c, e), (d, f), (e, t), (f, t)}, s, t)` ([try it](/math#hops%28%7B%28s%2C%20a%29%2C%20%28s%2C%20b%29%2C%20%28a%2C%20c%29%2C%20%28b%2C%20d%29%2C%20%28c%2C%20d%29%2C%20%28c%2C%20e%29%2C%20%28d%2C%20f%29%2C%20%28e%2C%20t%29%2C%20%28f%2C%20t%29%7D%2C%20s%2C%20t%29)) shows the rings and the way. Without the end, you get all the distances.

## Practice

The network has the lines (a, b), (a, c), (b, d), (c, d), (d, e), (e, f), (c, f).

1. Which dots are in ring 1 around a?
2. Which are in ring 2?
3. How far is e from a?
4. How far is b from f?

How far apart are two dots at most?

5. In the ring $`C_8`$.
6. In the path $`P_{10}`$.
7. In the complete network $`K_{50}`$.
8. In the cube $`Q_6`$.

Think:

9. Each of your friends has 100 friends, and so do they. How many people are at most 2 steps away from you, at most?

:::solution Answers
1. $`b, c`$
2. $`d, f`$
3. $`3`$
4. $`3`$, for example over d and e.
5. $`4`$, to the other side.
6. $`9`$
7. $`1`$
8. $`6`$, if all the digits are different.
9. $`10000`$. You have 100 friends, too, and each of them has 99 others: $`100 + 100 \cdot 99 = 10000`$.
:::

## Self-check

> [!CHECK]
> - What's in ring $`k`$?
> - How do you find the way after you've found the end?
> - What are the dots and the lines in the riddle with the goat?

## Checkpoint

You've looked for the shortest way. In 1736, people in Königsberg looked for the opposite: a walk over **every** bridge. [DM54](/tracks/discrete-math/dm54-every-bridge-once) tells the story.
