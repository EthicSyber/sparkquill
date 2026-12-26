---
title: "AT4: In pieces"
group: "Unit 1: Functions"
summary: One rule up to here, another one from there on. It's still one function, as long as each number has one rule.
---
## What you'll learn

- how to read a function that has several rules
- how to draw it, with filled and hollow ends
- that an absolute value is one of them

## Different rules for different numbers

A parking garage takes 3 dollars per hour for the first 4 hours. After that, you pay 12 dollars in total, however long you stay. That's one function with two rules:

```math
f(x) = \begin{cases} 3x & \text{for } 0 \le x \le 4 \\ 12 & \text{for } x > 4 \end{cases}
```

It's called a **piecewise** function. For each number, first find **the row it belongs to**. Then use only that rule.

- $`f(2) = 6`$. The number 2 belongs to the first row, so it's $`3 \cdot 2`$.
- $`f(9) = 12`$. The number 9 belongs to the second row.

No number may belong to two rows with different results. Otherwise, it wouldn't be a function.

## Filled and hollow ends

Here's a function that jumps:

```math
g(x) = \begin{cases} x + 3 & \text{for } x < 1 \\ -x + 2 & \text{for } x \ge 1 \end{cases}
```

```graph
alt: Two straight pieces. The left one rises to a hollow point at (1, 4). The right one starts at a filled point at (1, 1) and falls.
title: The graph of g
x: -5..6
y: -4..6
xstep: 1
ystep: 1
y = x + 3 for -5..1
y = -x + 2 for 1..6
hollow point (1, 4)
point (1, 1)
```

At 1, the second row counts, because it says $`x \ge 1`$. So $`g(1) = 1`$, and there's a **filled** point at $`(1, 1)`$. The left piece comes as close to $`(1, 4)`$ as you like, but never gets there. Its end is **hollow**.

> **A sign with a line ($`\le`$ or $`\ge`$) gives a filled end, and one without a line gives a hollow end.**

An upright line at 1 meets only one point that counts. So it's the graph of a function.

> [!PITFALL]
> At the border, don't use both rules. Look for the row with the line under its sign, and use that one.

## No jump

In the parking garage, both rules give 12 at $`x = 4`$. So the pieces meet, and the graph has no jump. You can check that for any piecewise function: put the border into **both** rules and compare.

## The absolute value

You know an old friend that works like this. The absolute value leaves a number alone when it's 0 or more, and turns its sign around when it's negative:

```math
|x| = \begin{cases} x & \text{for } x \ge 0 \\ -x & \text{for } x < 0 \end{cases}
```

That's why its graph is a V: two lines that meet at 0. So you can write $`|x - 3|`$ without the bars, too. It's $`x - 3`$ for $`x \ge 3`$, and $`3 - x`$ for $`x < 3`$.

## Solve with pieces

*When is $`g(x) = -2`$?* Ask every row, and check whether the answer **belongs** to it.

- First row: $`x + 3 = -2`$ gives $`x = -5`$. That's less than 1, so it counts.
- Second row: $`-x + 2 = -2`$ gives $`x = 4`$. That's at least 1, so it counts.

And for $`g(x) = 2`$, the second row would give $`x = 0`$. But 0 doesn't belong to the second row, so throw it out. Only $`x = -1`$ from the first row is left.

## Practice

This function belongs to 1 to 6:

```math
f(x) = \begin{cases} x^2 & \text{for } x < 0 \\ 2x + 1 & \text{for } 0 \le x \le 5 \\ 8 & \text{for } x > 5 \end{cases}
```

1. What is $`f(-3)`$?
2. What is $`f(0)`$?
3. What is $`f(5)`$?
4. What is $`f(100)`$?
5. Does the graph jump at 5?
6. For which $`x`$ is $`f(x) = 9`$?
7. Write $`|x + 2|`$ without bars, for $`x < -2`$.
8. A phone plan costs 10 dollars with 5 GB. Each GB more costs 4 dollars. What do 8 GB cost?
9. Which rule does that plan have for $`x > 5`$, simplified?
10. One rule is $`ax`$ for $`x < 2`$, and the other one is $`x + 4`$ for $`x \ge 2`$. For which $`a`$ is there no jump?

:::solution Answers
1. $`9`$, from the first row.
2. $`1`$. The number 0 belongs to the second row.
3. $`11`$. The second row still counts at 5.
4. $`8`$
5. Yes. The second row ends at 11, and the third one is at 8.
6. $`x = -3 \text{ or } x = 4`$. In the first row, $`x = 3`$ solves it as well, but 3 doesn't belong there.
7. $`-x - 2`$. What's inside is negative there, so its sign turns around.
8. $`22`$ dollars, from $`10 + 3 \cdot 4`$.
9. $`4x - 10`$, from $`10 + 4(x - 5)`$.
10. $`a = 3`$. At 2, both have to give 6: $`2a = 6`$.
:::

## Self-check

> [!CHECK]
> - How do you find the rule that counts for a number?
> - When is an end filled, and when is it hollow?
> - Why do you have to check each solution against its row?

## Checkpoint

You can draw a few graphs by now. The next lesson makes endlessly many out of each one, without calculating a single new point: [AT5](/tracks/algebra-2/at05-slide-a-graph).
