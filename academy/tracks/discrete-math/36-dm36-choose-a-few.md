---
title: "DM36: Choose a few"
group: "Unit 3: Counting"
summary: A choice without an order is a subset, and the number of subsets of one size is behind half of all counting.
---
## What you'll learn

- how to choose without an order
- how to recognize a choice in disguise
- how to count the ways through a city

## Teams

From 7 people, you need a team of 3. How many teams are there?

With an order, there are $`7 \cdot 6 \cdot 5 = 210`$. But a team has no first and no last. Each team was counted once for each of its $`3! = 6`$ orders. So divide: $`\frac{210}{6} = 35`$.

> [!NOTE]
> The number of ways to choose $`k`$ of $`n`$ things is written $`\binom{n}{k}`$, read "$`n`$ choose $`k`$":
>
> ```math
> \binom{n}{k} = \frac{n!}{k! \cdot (n - k)!}
> ```

For the calculation, write $`k`$ factors on top, going down from $`n`$, and $`k!`$ below:

```math
\binom{9}{4} = \frac{9 \cdot 8 \cdot 7 \cdot 6}{4 \cdot 3 \cdot 2 \cdot 1} = 126
```

In the language of sets, $`\binom{n}{k}`$ is the number of subsets with $`k`$ members of a set with $`n`$ members. So $`\binom{n}{0} = 1`$ and $`\binom{n}{n} = 1`$, for the empty set and the whole set. And if you choose who comes along, you also choose who stays at home:

```math
\binom{n}{k} = \binom{n}{n - k}
```

## Choices in disguise

Many questions don't look like a team, but they are one. Ask yourself: **what do I choose, and out of what?**

- *How many rows of 8 digits, each 0 or 1, have exactly three 1s?* Choose the 3 **places** for the 1s: $`\binom{8}{3} = 56`$.
- *10 points lie on a circle. How many lines join two of them?* Choose 2 points: $`\binom{10}{2} = 45`$.
- *How many numbers have 4 digits that get smaller and smaller, like 9520?* Choose any 4 of the 10 digits. There's only one way to put them in order: $`\binom{10}{4} = 210`$.

## Ways through a city

You want to go 4 blocks to the right and 3 blocks up, and never back. How many ways are there?

```graph
alt: A grid of streets, 4 blocks wide and 3 blocks high. One way from the lower left corner to the upper right corner is marked: right, right, up, right, up, up, right.
x: -0.4..4.4
y: -0.4..3.4
xstep: 1
ystep: 1
grid: none
dashed segment (0, 0) (4, 0)
dashed segment (0, 1) (4, 1)
dashed segment (0, 2) (4, 2)
dashed segment (0, 3) (4, 3)
dashed segment (0, 0) (0, 3)
dashed segment (1, 0) (1, 3)
dashed segment (2, 0) (2, 3)
dashed segment (3, 0) (3, 3)
dashed segment (4, 0) (4, 3)
vector (0, 0) (1, 0)
vector (1, 0) (2, 0)
vector (2, 0) (2, 1)
vector (2, 1) (3, 1)
vector (3, 1) (3, 2)
vector (3, 2) (3, 3)
vector (3, 3) (4, 3)
```

Write a way as a word: this one is RRURUUR. Each way is a word with four R and three U, and each such word is a way. So choose the 3 places for the U among 7: $`\binom{7}{3} = 35`$.

That's a **bijective** function between ways and words. You count the easy side, and get the other one for free. This idea will come up again and again.

## Several choices

A committee needs 2 of 5 teachers **and** 3 of 8 students. Two steps, so multiply:

```math
\binom{5}{2} \cdot \binom{8}{3} = 10 \cdot 56 = 560
```

> [!PITFALL]
> *At least one teacher in a team of 3 out of 5 teachers and 8 students.* It's tempting to choose one teacher first, then 2 of the other 12: $`5 \cdot \binom{12}{2} = 330`$. But a team with two teachers is counted twice, once for each of them as "the first". Count the rest: $`\binom{13}{3} - \binom{8}{3} = 286 - 56 = 230`$.

> [!TIP]
> `comb(9, 4)` ([try it](/math#comb%289%2C%204%29)) shows the steps, and `choices({a, b, c, d}, 2)` ([try it](/math#choices%28%7Ba%2C%20b%2C%20c%2C%20d%7D%2C%202%29)) writes down all the choices of a small set.

## Practice

1. $`\binom{6}{2}`$
2. $`\binom{11}{9}`$
3. A pizza place has 12 toppings, and you want 3 different ones. How many pizzas are there?
4. How many rows of ten 0s and 1s have exactly four 1s?
5. 8 points lie on a circle. How many triangles have their corners at three of them?
6. You go 5 blocks to the right and 2 blocks up. How many ways are there?
7. You go 4 blocks to the right and 3 up, and you have to pass the corner that's 2 to the right and 1 up. How many ways are there?
8. A team has 2 of 6 women and 2 of 5 men. How many teams are there?
9. How many hands of 5 cards out of 52 have at least one ace?

:::solution Answers
1. $`15`$
2. $`55`$. It's the same as $`\binom{11}{2}`$.
3. $`220`$, because $`\frac{12 \cdot 11 \cdot 10}{6} = 220`$.
4. $`210`$, because you choose 4 of 10 places.
5. $`56`$, because $`\binom{8}{3} = 56`$.
6. $`21`$, because $`\binom{7}{2} = 21`$.
7. $`18`$. There are $`\binom{3}{1} = 3`$ ways to the corner and $`\binom{4}{2} = 6`$ from there.
8. $`150`$, because $`15 \cdot 10 = 150`$.
9. $`886656`$, because $`\binom{52}{5} - \binom{48}{5} = 2598960 - 1712304`$.
:::

## Self-check

> [!CHECK]
> - What does $`\binom{n}{k}`$ count, in the language of sets?
> - Why does "choose one first, then the rest" count too much?
> - How does a way through a city turn into a word?

## Checkpoint

Put all these numbers into one picture, and you get a triangle in which each number is the sum of two others. [DM37](/tracks/discrete-math/dm37-the-sum-of-two) explains why.
