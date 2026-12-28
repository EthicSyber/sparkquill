---
title: "DM54: Every bridge once"
group: "Unit 4: Graphs and networks"
summary: The question that started it all: can you draw a figure without lifting the pencil?
---
## What you'll learn

- when you can walk along every line exactly once
- why odd dots are the trouble
- how to find the way

## Seven bridges

The city of Königsberg had four parts, separated by a river, and seven bridges. People asked: is there a walk over every bridge exactly once? In 1736, Leonhard Euler answered the question, and with it he invented the theory of networks.

```graph
alt: Four dots: the north N, the south S, the island I and the east E. Two bridges join N and I, two join S and I, and one each joins N and E, S and E, and I and E.
grid: none
x: -2.4..3
y: -2.3..2.3
curve (-1 - 0.35sin(t), 1.6 - 1.6t/pi) for t in 0..pi
curve (-1 + 0.35sin(t), 1.6 - 1.6t/pi) for t in 0..pi
curve (-1 - 0.35sin(t), -1.6 + 1.6t/pi) for t in 0..pi
curve (-1 + 0.35sin(t), -1.6 + 1.6t/pi) for t in 0..pi
segment (-1, 1.6) (2, 0)
segment (-1, -1.6) (2, 0)
segment (-1, 0) (2, 0)
point (-1, 1.6) "N"
point (-1, 0) "I"
point (-1, -1.6) "S"
point (2, 0) "E"
```

Here, two dots may have two lines between them. Euler's idea: look at how often you come to a part of the city and leave it again. Each visit uses up **two** bridges, one in and one out. So a part in the middle of your walk needs an **even** number of bridges. Only the start and the end can be odd.

The degrees are 5, 3, 3 and 3. That's four odd ones. So there's no such walk.

> [!NOTE]
> A connected network has a walk that uses every line exactly once
>
> - and comes back to the start, if **no** dot has an odd degree,
> - and ends somewhere else, if **exactly two** have an odd degree. These are the start and the end.
>
> With more odd dots, it's impossible.

Such a walk is called an **Euler path**, or an **Euler circle** if it comes back. Can there be exactly one odd dot? No, says [DM48](/tracks/discrete-math/dm48-dots-and-lines): their number is always even.

## The house

Children know this figure: draw the house in one stroke, without lifting the pencil.

```graph
alt: A house: a square with the corners a and b at the bottom, c above b and d above a, with both diagonals, and a roof with the top e above c and d.
grid: none
x: -1.7..1.7
y: -1.7..2.7
segment (-0.98, -1) (0.98, -1)
segment (1, -0.98) (1, 0.98)
segment (0.98, 1) (-0.98, 1)
segment (-1, 0.98) (-1, -0.98)
segment (-0.99, -0.99) (0.99, 0.99)
segment (0.99, -0.99) (-0.99, 0.99)
segment (0.99, 1.01) (0.01, 1.99)
segment (-0.01, 1.99) (-0.99, 1.01)
point (-1, -1) "a"
point (1, -1) "b"
point (1, 1) "c"
point (-1, 1) "d"
point (0, 2) "e"
```

The degrees are: a and b have 3, c and d have 4, and e has 2. So a and b are odd, the two at the bottom. You can do it, but only if you start at the bottom! One solution is a, b, c, a, d, c, e, d, b.

## Why does it always work?

The two rules say that nothing **forbids** the walk. But is there really one? Say all the degrees are even.

> Start anywhere and walk, and never use a line twice. Whenever you come to a dot, there's a line to leave it, because its degree is even. The only place where you can get stuck is the start. So you've walked a circle.
>
> If there are lines left, some dot of your circle has one of them, because the network is connected. Take away the circle: all the degrees are still even. So start at this dot, and walk another circle through the lines that are left. Put it into the first one. Go on until no line is left. ∎

And with two odd dots, add a line between them. Then all are even, so there's a circle. Take the line out again, and it's a walk from one to the other.

The proof is also a method, and it's quick: you never have to go back and try something else.

## Who needs it?

Everybody who has to pass every street: the mail, the garbage truck, the snowplow. If there are odd dots, some streets have to be used twice, and the art is to choose short ones.

Even biologists use it. A machine reads DNA in short pieces. Make a line for each piece, from its beginning to its end, and an Euler path puts them together again.

> [!PITFALL]
> Count the **lines** at each dot, not the dots at each line. And check that the network is connected: two separate triangles have only even degrees, but there's no way from one to the other.

> [!TIP]
> `onestroke({(a, b), (b, c), (c, d), (d, a), (a, c), (b, d), (c, e), (e, d)})` ([try it](/math#onestroke%28%7B%28a%2C%20b%29%2C%20%28b%2C%20c%29%2C%20%28c%2C%20d%29%2C%20%28d%2C%20a%29%2C%20%28a%2C%20c%29%2C%20%28b%2C%20d%29%2C%20%28c%2C%20e%29%2C%20%28e%2C%20d%29%7D%29)) finds a walk or tells you why there's none.

## Practice

Can you draw it in one stroke? If you can, do you end where you started?

1. The ring $`C_7`$
2. The complete network $`K_4`$
3. The complete network $`K_5`$
4. $`K_{2,3}`$
5. A cube

Think:

6. For which $`n`$ does $`K_n`$ have an Euler circle?
7. A network has 6 dots with an odd degree. How many lines do you have to add at least, so that there's an Euler circle?
8. How many bridges would Königsberg have to build at least, so that there's a walk over every bridge exactly once?
9. A network has the degrees 4, 4, 3, 2, 2 and 1, and it's connected. In how many places can you start?

:::solution Answers
1. Yes, and you end where you started.
2. No. All four dots have the degree 3.
3. Yes, and you end where you started. All the degrees are 4.
4. Yes, but you end somewhere else. The two dots with the degree 3 are the start and the end.
5. No. All 8 corners have the degree 3.
6. For all odd $`n`$, because the degree is $`n - 1`$.
7. $`3`$. Each new line repairs two dots.
8. $`1`$. Then only two odd parts are left.
9. $`2`$, at the dots with the degrees 3 and 1.
:::

## Self-check

> [!CHECK]
> - Why does a dot in the middle of the walk need an even degree?
> - What do you do if you're stuck and there are lines left?
> - Why can't there be exactly one odd dot?

## Checkpoint

Every **line** once is easy. Every **dot** once sounds like the same question, and it's one of the hardest there is. Go on with [DM55](/tracks/discrete-math/dm55-every-town-once).
