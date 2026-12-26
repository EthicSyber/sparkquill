---
title: "AL24: And, or, and in between"
group: "Unit 3: Inequalities"
summary: Join two inequalities. "And" keeps what they share, "or" keeps everything, and a chain solves both at the same time.
---
## What you'll learn

- the difference between "and" and "or"
- how to write "between" as a chain
- how to solve a chain in all three parts at once

## And: both have to be true

Water is liquid when it's warmer than 0 degrees **and** colder than 100. One of the two alone isn't enough. With "and", keep only the numbers that solve both parts: where the two drawings **overlap**.

Take $`x > -1 \text{ and } x \le 4`$. The first part starts at $`-1`$ and goes right, the second starts at 4 and goes left. They share what's in between:

```graph
alt: A number line. A thick line goes from -1 with a hollow end to 4 with a filled end.
title: x > -1 and x <= 4
number line: -5..8
mark -1 < x <= 4
```

There's a shorter way to write that, a **chain**: $`-1 < x \le 4`$. Read it from the middle: x is greater than $`-1`$ and at most 4.

## Or: one is enough

Children under 6 and people over 65 travel free. Nobody is both, and nobody has to be. With "or", keep every number that solves **at least one** part:

```graph
alt: A number line with two thick lines. One goes from 6 with a hollow end to the left, the other from 65 with a hollow end to the right.
title: x < 6 or x > 65
number line: -5..80
mark x < 6 or x > 65
```

> [!PITFALL]
> An "or" can't be written as a chain. $`65 < x < 6`$ would say that 65 is less than 6. In a chain, both signs point the same way and the outer numbers have to be in order.

## Solve a chain in all three parts

$`-3 \le 2x + 1 < 7`$ is two inequalities: $`-3 \le 2x + 1`$ and $`2x + 1 < 7`$. Both need the same moves, so do them together. Whatever you do, do it to **all three parts**:

```math
\begin{aligned}
-3 &\le 2x + 1 < 7 && \text{subtract 1 from all three parts} \\
-4 &\le 2x < 6 && \text{divide all three parts by 2} \\
-2 &\le x < 3
\end{aligned}
```

Test both ends: $`2 \cdot (-2) + 1 = -3`$ and $`2 \cdot 3 + 1 = 7`$. Test 0 from the middle: $`-3 \le 1`$ and $`1 < 7`$, both true.

When you divide by a negative number, **both** signs turn. Then read the chain from the other end, so that the smaller number is on the left again:

```math
\begin{aligned}
1 &< 5 - 2x \le 11 && \text{subtract 5 from all three parts} \\
-4 &< -2x \le 6 && \text{divide all three parts by } -2 \text{, turn both signs} \\
2 &> x \ge -3 && \text{read it from the other end} \\
-3 &\le x < 2
\end{aligned}
```

## Solve an "or" one part at a time

```math
\begin{aligned}
3x - 1 &< 5 \text{ or } 2x + 3 \ge 17 && \text{solve each part on its own} \\
3x &< 6 \text{ or } 2x \ge 14 \\
x &< 2 \text{ or } x \ge 7
\end{aligned}
```

## When they share nothing, or leave nothing out

Draw both parts, then look:

- $`x < 1 \text{ and } x > 4`$: no number is both. There's **no solution**.
- $`x > 1 \text{ or } x < 4`$: every number is at least one of the two, so **every number** is a solution.
- $`x > 2 \text{ and } x > 5`$: what's above 5 is also above 2. Together that's $`x > 5`$.

## Practice

Solve and draw.

1. $`x > 2 \text{ and } x < 9`$
2. $`x < -1 \text{ or } x \ge 3`$. Is 0 a solution? Is 3?
3. $`1 < x + 4 < 6`$
4. $`-5 \le 3x + 1 \le 10`$
5. $`-1 \le 7 - 2x < 9`$
6. $`2x - 1 \le 3 \text{ or } x - 4 > 1`$
7. $`x + 2 > 6 \text{ and } 3x < 9`$
8. $`2x > 4 \text{ or } x - 3 < 2`$
9. $`x \ge -2 \text{ and } 4x > 12`$
10. A fridge has to be warmer than 2 and at most 7 degrees. Write it as a chain, with $`t`$ for the temperature.

:::solution Answers
1. $`2 < x < 9`$, a line with two hollow ends.
2. $`x < -1 \text{ or } x \ge 3`$ is already solved. 0 is in the gap, so it isn't a solution. 3 is one.
3. $`-3 < x < 2`$
4. $`-2 \le x \le 3`$
5. $`-1 < x \le 4`$. From $`-8 \le -2x < 2`$ comes $`4 \ge x > -1`$.
6. $`x \le 2 \text{ or } x > 5`$
7. No solution. The parts are $`x > 4`$ and $`x < 3`$, and they share nothing.
8. Every number. The parts are $`x > 2`$ and $`x < 5`$, and together they cover the whole line.
9. $`x > 3`$. Whatever is above 3 is also above $`-2`$.
10. $`2 < t \le 7`$
:::

## Self-check

> [!CHECK]
> - Which word keeps the overlap, and which one keeps everything?
> - Why is $`5 < x < 2`$ never the way to write an "or"?
> - What do you do with the signs when you divide a chain by $`-3`$?

## Checkpoint

You can join conditions and solve them together. You'll need both words right away. Next: [AL25](/tracks/algebra/al25-absolute-value-equations), where one equation has two answers.
