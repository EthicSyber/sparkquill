---
title: "DM57: The cheapest net"
group: "Unit 4: Graphs and networks"
summary: Always take the cheapest line that closes no circle. It sounds too simple, and it's the best you can do.
---
## What you'll learn

- how to connect everything for the lowest price
- why the greedy way is right this time
- where the method is used

## Cables between towns

Six towns need fast internet. The numbers say what a cable costs:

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

All of them have to be connected, and it should be as cheap as possible. A circle would be a waste: you could leave out one of its lines. So the answer is a spanning tree, the one with the smallest sum. It's called the **minimum spanning tree**.

## Kruskal's method

> [!NOTE]
> Go through the lines from the cheapest to the most expensive. Take each one, unless it closes a circle. Stop when you have $`n - 1`$ of them.

| Line | Price | |
|---|---|---|
| (b, c) | 1 | take it |
| (a, c) | 2 | take it |
| (d, e) | 2 | take it |
| (e, f) | 3 | take it |
| (a, b) | 4 | leave it: a, c, b would be a circle |
| (b, d) | 5 | take it, and that's the fifth one |

```graph
alt: Six towns a to f. The lengths are a to b 4, a to c 2, b to c 1, b to d 5, c to d 8, c to e 9, d to e 2, d to f 6 and e to f 3. The lines b c, a c, d e, e f and b d are solid, and the others are dashed.
grid: none
x: -3.7..3.7
y: -2..2
dashed segment (-2.98, 0.01) (-1.22, 1.29)
segment (-2.98, -0.01) (-1.22, -1.29)
segment (-1.2, 1.28) (-1.2, -1.28)
segment (-1.18, 1.3) (1.18, 1.3)
dashed segment (-1.19, -1.29) (1.19, 1.29)
dashed segment (-1.18, -1.3) (1.18, -1.3)
segment (1.2, 1.28) (1.2, -1.28)
dashed segment (1.22, 1.29) (2.98, 0.01)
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

The sum is $`1 + 2 + 2 + 3 + 5 = 13`$.

## Why is that the best?

In [DM55](/tracks/discrete-math/dm55-every-town-once), greedy went wrong. Here it can't, and that needs a proof. The key is this:

> [!NOTE]
> Split the dots into two groups in any way. If one line is the cheapest of all those that go from one group to the other, then there's a minimum spanning tree that has this line in it.

> *Why?* Take a minimum spanning tree $`T`$ without the line. Add the line, and there's a circle. The circle goes over to the other group on this line, so it has to come back on another one. Take away that other one. It's still a spanning tree, and it isn't more expensive. ∎

Whenever Kruskal takes a line, it joins two parts. Let one group be one of these parts, and the other group everything else. There was no cheaper line between them, because it would have been taken earlier. So each step is right.

## From one town

There's a second method, by Prim. Start in one town, and always add the cheapest line that leads **out** of what you have. From a: (a, c) for 2, (c, b) for 1, (b, d) for 5, (d, e) for 2, (e, f) for 3. It's the same tree. On paper, Kruskal is nicer. In a program with a great many lines, Prim is often quicker.

If all the prices are different, there's only one minimum spanning tree. With equal prices, there may be several, but they all cost the same.

## What it's good for

- Networks for power, water and data
- Groups in data: leave out the most expensive lines of the tree, and it falls apart into parts of things that are close to each other.
- Round trips: walk around the tree, and you have a trip through all the towns that's at most twice as long as the best one, if a detour is never shorter.

> [!PITFALL]
> The minimum spanning tree doesn't contain the **shortest ways**. From a to b, it goes over c. That's 3 here and shorter than 4, but it can also be a long detour. The tree is cheap to build, not quick to travel.

> [!TIP]
> `spantree({(a, b, 4), (a, c, 2), (b, c, 1), (b, d, 5), (c, d, 8), (c, e, 9), (d, e, 2), (d, f, 6), (e, f, 3)})` ([try it](/math#spantree%28%7B%28a%2C%20b%2C%204%29%2C%20%28a%2C%20c%2C%202%29%2C%20%28b%2C%20c%2C%201%29%2C%20%28b%2C%20d%2C%205%29%2C%20%28c%2C%20d%2C%208%29%2C%20%28c%2C%20e%2C%209%29%2C%20%28d%2C%20e%2C%202%29%2C%20%28d%2C%20f%2C%206%29%2C%20%28e%2C%20f%2C%203%29%7D%29)) shows every decision.

## Practice

The network has the lines (a, b, 7), (a, c, 3), (b, c, 4), (b, d, 2), (c, d, 6), (c, e, 8), (d, e, 5).

1. Which line does Kruskal take first?
2. And second?
3. Is the line (c, d) in the tree?
4. What's the sum of the minimum spanning tree?

Think:

5. A network has 9 towns. How many cables do you need at least?
6. Every line costs 1 more than before. The network has 6 dots. By how much does the sum of the minimum spanning tree grow?
7. Every price is doubled. Is the old minimum spanning tree still one?
8. Is the cheapest line of all always in some minimum spanning tree?
9. Can the most expensive line be in the minimum spanning tree?

:::solution Answers
1. $`(b, d)`$ for 2.
2. $`(a, c)`$ for 3.
3. No. After (b, c) for 4 and (d, e) for 5, the tree is full.
4. $`14`$, because $`2 + 3 + 4 + 5 = 14`$.
5. $`8`$
6. $`5`$, because every spanning tree has 5 lines.
7. Yes. All the sums are doubled, so the order stays the same.
8. Yes. Kruskal starts with it.
9. Yes, if it's a bridge.
:::

## Self-check

> [!CHECK]
> - When does Kruskal leave a line out?
> - Why isn't the greedy way a mistake here?
> - What does the minimum spanning tree not tell you?

## Checkpoint

Now the towns are connected, and you want to drive from one to another. The shortest way needs a different method, and it runs in every navigation app: [DM58](/tracks/discrete-math/dm58-the-shortest-way).
