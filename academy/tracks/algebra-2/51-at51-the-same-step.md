---
title: "AT51: The same step"
group: "Unit 5: Sequences and series"
summary: In an arithmetic sequence you add the same number every time. Its points lie on a line.
---
## What you'll learn

- how to spot an arithmetic sequence
- why its rule has $`n - 1`$ in it
- how to find the rule from any two terms

## Always plus d

$`7, 11, 15, 19`$: each term is 4 more than the one before it. A sequence with the same step every time is **arithmetic**, and the step is its **common difference** $`d`$. To find it, take a term away from the next one:

```math
d = a_2 - a_1 = 11 - 7 = 4
```

The step can be negative. In $`50, 44, 38, 32`$ it's $`d = -6`$.

## The rule

How many steps is it from the first term to the 10th? Not 10, but 9: the first term is already there.

```math
a_n = a_1 + (n - 1) \cdot d
```

> **The first term, plus one step less than the place.**

*Find the rule of 7, 11, 15, 19, and the 100th term.*

```math
\begin{aligned}
a_n &= 7 + (n - 1) \cdot 4 \\
&= 7 + 4n - 4 \\
&= 4n + 3
\end{aligned}
```

So $`a_{100} = 4 \cdot 100 + 3 = 403`$.

It's a linear function ([AL13](/tracks/algebra/al13-slope-and-start)): the step $`d`$ is the slope, and the points lie on a line. The number 3 at the end is what a term at place 0 would be: one step back from 7.

```graph
alt: Five points at the places 1 to 5 with the heights 7, 11, 15, 19 and 23. They lie on a dashed line that meets the vertical axis at 3.
title: a_n = 4n + 3
x: 0..6
y: 0..28
xstep: 1
ystep: 4
dashed segment (0, 3) (6, 27)
point (1, 7)
point (2, 11)
point (3, 15)
point (4, 19)
point (5, 23)
```

## From two terms

*The 3rd term is 14, the 8th term is 34.* From place 3 to place 8 there are 5 steps, and together they add 20:

```math
\begin{aligned}
5d &= 34 - 14 \\
5d &= 20 \\
d &= 4
\end{aligned}
```

Two steps back from $`a_3`$ is the start: $`a_1 = 14 - 2 \cdot 4 = 6`$. So the rule is $`a_n = 6 + (n-1) \cdot 4 = 4n + 2`$. Test it with the other term: $`4 \cdot 8 + 2 = 34`$.

## Count the terms

*How many numbers are in 5, 8, 11, …, 125?* Ask at which place the last one is:

```math
\begin{aligned}
5 + (n - 1) \cdot 3 &= 125 && \text{subtract 5} \\
(n - 1) \cdot 3 &= 120 && \text{divide by 3} \\
n - 1 &= 40 && \text{add 1} \\
n &= 41
\end{aligned}
```

> [!PITFALL]
> 40 is the number of **steps**, 41 the number of **terms**. A fence with 40 gaps has 41 posts.

> [!NOTE]
> The middle one of three neighbors is the mean of the other two: in $`11, 15, 19`$ it's $`\frac{11 + 19}{2} = 15`$. That's where the name comes from: the usual mean is called the arithmetic mean.

## Practice

1. Find the rule of 5, 8, 11, 14.
2. Find the rule of 20, 13, 6, -1.
3. $`a_1 = 9`$ and $`d = 5`$. What is $`a_{21}`$?
4. $`a_1 = 100`$ and $`d = -3`$. What is $`a_{40}`$?
5. $`a_4 = 11`$ and $`a_{10} = 35`$. Find the rule.
6. $`a_2 = 7`$ and $`a_6 = 9`$. What is $`d`$?
7. How many terms are in 4, 10, 16, …, 100?
8. At which place does 200, 193, 186, … become negative for the first time?
9. $`x`$ is the middle one of three neighbors: 13, $`x`$, 27. What is $`x`$?
10. A taxi costs 4.50 for the first kilometer and 2.10 for each one after it. What do 12 kilometers cost?

:::solution Answers
1. $`a_n = 3n + 2`$
2. $`a_n = 27 - 7n`$
3. $`109`$, because $`9 + 20 \cdot 5 = 109`$.
4. $`-17`$, because $`100 - 39 \cdot 3 = -17`$.
5. $`a_n = 4n - 5`$, because 6 steps add 24.
6. $`\frac{1}{2}`$
7. $`17`$, because $`96 / 6 = 16`$ steps.
8. $`30`$, because $`200 - 7 \cdot 29 = -3`$ and $`200 - 7 \cdot 28 = 4`$.
9. $`20`$
10. $`27.6`$, because $`4.5 + 11 \cdot 2.1 = 27.6`$.
:::

## Self-check

> [!CHECK]
> - Why is it $`n - 1`$, and not $`n`$?
> - What is the common difference on the graph?
> - How do you get $`d`$ from two terms that aren't neighbors?
