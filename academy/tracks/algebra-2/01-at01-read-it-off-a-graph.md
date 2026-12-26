---
title: "AT1: Read it off a graph"
group: "Unit 1: Functions"
summary: Across is what goes in, up is what comes out. A graph answers both questions at a glance.
---
## What you'll learn

- how to read $`f(2)`$ and $`f(x) = 2`$ off a graph
- how to see whether a curve belongs to a function
- the words for what a graph does

## The graph of a function

Put a number in, and take what comes out as the height above it. Do that for every number, and the points make a curve. So the **graph** of $`f`$ is made of all points $`(x, f(x))`$. It's the curve $`y = f(x)`$.

```graph
alt: A curve that comes from the upper left, falls to its lowest point at (2, -1), and rises again. A point on it can be moved with a slider, and its place and its height are shown.
title: f(x) = x² - 4x + 3
x: -2..6
y: -3..9
xstep: 1
ystep: 2
slider a = 4 (-1..5 step 0.5)
y = x^2 - 4x + 3
dashed segment (a, 0) (a, a^2 - 4a + 3)
point (a, a^2 - 4a + 3)
show "in" = a
show "out" = a^2 - 4a + 3
```

Move the slider. You go **across** to what goes in, then **up or down** to the curve, and read the height.

- *What is $`f(4)`$?* Go to 4, then up to the curve. The height is 3. And by calculating: $`f(4) = 16 - 16 + 3 = 3`$.
- *When is $`f(x) = 3`$?* Now start at the height 3 and go **across** to the curve. You meet it twice: at 0 and at 4.

> [!PITFALL]
> $`f(3)`$ starts on the x-axis, and $`f(x) = 3`$ starts on the y-axis. If you mix them up, you answer the other question.

## One height for each place

Is every curve the graph of a function? For each $`x`$, there may be only **one** height. So there's a simple test with an upright line:

> **If some upright line meets the curve more than once, it isn't the graph of a function.**

Try it with a circle:

```graph
alt: A circle around the origin with radius 3, and an upright dashed line that a slider moves. Between -3 and 3 the line meets the circle twice.
size: equal
x: -5..5
y: -4..4
xstep: 1
ystep: 1
slider a = 2 (-5..5 step 0.5)
circle (0, 0) 3
dashed line (a, 0) (a, 1)
```

At most places the line meets it twice, so a circle isn't the graph of any function. A level line may meet a graph as often as it likes. That only means that several numbers give the same result.

## What a graph does

Read a graph from left to right, like a text.

- A **zero** is a place where the graph meets the x-axis. There, $`f(x) = 0`$.
- The function is **increasing** where the graph goes up, and **decreasing** where it goes down.
- A top of a hill is a **local maximum**, and the bottom of a valley is a **local minimum**. "Local" means: compared with the points close by.

The curve above has its zeros at 1 and 3. It's decreasing for $`x < 2`$ and increasing for $`x > 2`$, so it has a minimum at 2, with the height -1.

> [!PITFALL]
> You say **where** something happens with $`x`$, and **how high** with $`y`$. "Decreasing for $`x < 2`$" tells you where. That the graph is below the x-axis at some of those places doesn't matter.

## Practice

This graph belongs to 1 to 7:

```graph
alt: A curve made of straight pieces. It goes from (-4, -2) up to (-1, 4), down to (3, -4) and up to (5, 0).
title: The graph of g
x: -5..6
y: -5..5
xstep: 1
ystep: 1
segment (-4, -2) (-1, 4)
segment (-1, 4) (3, -4)
segment (3, -4) (5, 0)
point (-4, -2)
point (-1, 4)
point (3, -4)
point (5, 0)
```

1. What is $`g(-1)`$?
2. What is $`g(2)`$?
3. At which places is $`g(x) = 0`$?
4. At how many places is $`g(x) = 2`$?
5. Where is $`g`$ decreasing?
6. Where is its local maximum, and how high is it?
7. For which $`x`$ is $`g(x)`$ smallest?
8. A curve goes through $`(2, 5)`$ and $`(2, -1)`$. Can it be the graph of a function?
9. Let $`f(x) = x^2 - 6x + 5`$. What are its zeros?
10. Let $`f(x) = x^2 - 6x + 5`$. Where is its minimum, and how high is it?

:::solution Answers
1. $`4`$
2. $`-2`$. From 4 at -1, it falls by 2 with each step.
3. At $`-3`$, at $`1`$ and at $`5`$.
4. At two: once on the way up, and once on the way down.
5. From $`-1`$ to $`3`$. You say where with x.
6. At $`x = -1`$, with the height 4.
7. $`x = 3`$. The height there is -4.
8. No. Two different heights stand above the same place, 2.
9. $`x = 1 \text{ or } x = 5`$, from $`(x - 1)(x - 5) = 0`$.
10. At $`x = 3`$, halfway between the zeros. The height is $`f(3) = 9 - 18 + 5 = -4`$.
:::

## Self-check

> [!CHECK]
> - On which axis do you start for $`f(2)`$? And for $`f(x) = 2`$?
> - Why does an upright line decide, and not a level one?
> - What does "local" mean for a maximum?

## Checkpoint

So far, every number could go in. That isn't always so: [AT2](/tracks/algebra-2/at02-what-may-go-in).
