---
title: "DM55: Every town once"
group: "Unit 4: Graphs and networks"
summary: A round trip through all the towns is easy to check, and terribly hard to find.
---
## What you'll learn

- what a Hamilton circle is
- why the shortest round trip is so hard to find
- what "hard" means for a computer

## The other question

An Euler circle uses every **line** once. A **Hamilton circle** goes through every **dot** once and comes back to the start.

For Euler, you count degrees, and you know. For Hamilton, nobody has ever found such a simple test. You can only say a few things:

- **It works for sure** if every degree is at least half the number of dots, and there are at least 3 of them. (That's **Dirac's theorem**.)
- **It can't work** if there's a dot with only one line, or a bridge: you'd have to go back the same way.
- Otherwise: try it.

The two questions really are different. The house from [DM54](/tracks/discrete-math/dm54-every-bridge-once) has no Euler circle, but it has a Hamilton circle: a, b, c, e, d, a. And two triangles that share one dot have an Euler circle, but no Hamilton circle, because you'd have to pass the middle dot twice.

## The traveling salesperson

Now each line has a length. What's the **shortest** round trip through all the towns?

```graph
alt: Four towns a, b, c and d at the corners of a rectangle. The lengths are a to b 5, b to c 4, c to d 6, d to a 3, a to c 7 and b to d 8.
grid: none
x: -2.5..2.5
y: -1.9..1.9
segment (-1.78, 1.2) (1.78, 1.2)
segment (1.8, 1.18) (1.8, -1.18)
segment (1.78, -1.2) (-1.78, -1.2)
segment (-1.8, -1.18) (-1.8, 1.18)
segment (-1.78, 1.19) (1.78, -1.19)
segment (1.78, 1.19) (-1.78, -1.19)
text (0, 1.44) "5"
text (2.04, 0) "4"
text (0, -1.44) "6"
text (-2.04, 0) "3"
text (-0.75, 0.75) "7"
text (0.75, 0.75) "8"
point (-1.8, 1.2) "a"
point (1.8, 1.2) "b"
point (1.8, -1.2) "c"
point (-1.8, -1.2) "d"
```

There are 3 possible round trips:

| Round trip | Length |
|---|---|
| a, b, c, d, a | $`5 + 4 + 6 + 3 = 18`$ |
| a, b, d, c, a | $`5 + 8 + 6 + 7 = 26`$ |
| a, c, b, d, a | $`7 + 4 + 8 + 3 = 22`$ |

So the first one wins. How many round trips are there for $`n`$ towns? It's the round table from [DM35](/tracks/discrete-math/dm35-divide-by-the-doubles), and the direction doesn't matter either:

```math
\frac{(n - 1)!}{2}
```

For 4 towns, that's 3. For 10 towns, it's 181440. For 20 towns, it's about $`6 \cdot 10^{16}`$. A computer that checks a billion of them per second needs nearly 2 years. And with 25 towns, it needs 10 million years.

There are better methods than trying everything, and with a lot of cleverness, people have solved trips with 85900 stops. But no known method is quick for **every** network.

## Easy to check, hard to find

Is there a round trip with a length of at most 18? If somebody shows you one, you add up four numbers, and you're sure. Finding it is the hard part.

Questions like this are called **NP** problems. There's a famous group of them, the **NP-complete** ones, that all hang together: if you find a quick method for one of them, you have one for all. The round trip belongs to them, and so do coloring a network and a full timetable for a school.

Most people believe that there's no quick method. But nobody has proved it. "Is P equal to NP?" is one of the great open questions of mathematics, and there's a prize of a million dollars for the answer.

## Good enough

If the best trip is too hard to find, take a good one:

- **Nearest neighbor:** always go to the nearest town that's left. That's quick, but at the end you often have a long way home.
- **Swap:** take any trip, and look for two lines that you can replace with shorter ones. Repeat it until nothing helps.

In practice, that's usually only a few percent longer than the best trip.

> [!PITFALL]
> "Always take the nearest one" sounds right, and it isn't. Going for the best next step is called **greedy**. In [DM57](/tracks/discrete-math/dm57-the-cheapest-net), greedy really gives the best result. Here it doesn't.

> [!TIP]
> `roundtrip({(a, b, 5), (b, c, 4), (c, d, 6), (d, a, 3), (a, c, 7), (b, d, 8)})` ([try it](/math#roundtrip%28%7B%28a%2C%20b%2C%205%29%2C%20%28b%2C%20c%2C%204%29%2C%20%28c%2C%20d%2C%206%29%2C%20%28d%2C%20a%2C%203%29%2C%20%28a%2C%20c%2C%207%29%2C%20%28b%2C%20d%2C%208%29%7D%29)) finds the shortest round trip for up to 10 dots.

## Practice

Is there a Hamilton circle?

1. In $`K_6`$
2. In $`K_{2,3}`$
3. In a cube
4. In a path with 5 dots

Count:

5. How many round trips are there through 6 towns, if every two are linked?
6. How many times as many are there for 7 towns?
7. In a network with 12 dots, every degree is at least 6. Is there a Hamilton circle?

The lengths are: (a, b, 1), (b, c, 2), (c, d, 1), (d, a, 9), (a, c, 3), (b, d, 3).

8. Start at a, and always go to the nearest town that's left. How long is the round trip?
9. How long is the shortest round trip?

:::solution Answers
1. Yes. Every order works.
2. No. You'd have to change sides at every step, and the sides have different sizes.
3. Yes. For example 000, 100, 110, 010, 011, 111, 101, 001.
4. No. The ends have only one line.
5. $`60`$, because $`\frac{5!}{2} = 60`$.
6. $`6`$ times, because $`\frac{6!}{2} = 360`$.
7. Yes, by Dirac's theorem, because 6 is half of 12.
8. $`13`$, because $`1 + 2 + 1 + 9 = 13`$.
9. $`8`$, with a, b, d, c, a: $`1 + 3 + 1 + 3 = 8`$.
:::

## Self-check

> [!CHECK]
> - What's the difference between Euler and Hamilton?
> - Why is a solution easy to check?
> - What does "greedy" mean?

## Checkpoint

Circles make a network safe, but they also cost cables. What if there's no circle at all? Then it's a tree, and [DM56](/tracks/discrete-math/dm56-no-way-around) shows how much you know about it at once.
