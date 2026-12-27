---
title: "AT50: From one to the next"
group: "Unit 5: Sequences and series"
summary: A recursive rule makes each term from the one before it. You need a place to start.
---
## What you'll learn

- how to read and use a recursive rule
- why the start matters as much as the rule
- what the Fibonacci numbers are

## Two ways to say it

"The first row has 20 seats, and every row has 3 more than the one in front of it." That's how people describe a theater. As a rule:

```math
a_1 = 20, \qquad a_n = a_{n-1} + 3
```

$`a_{n-1}`$ is the term at the place before $`n`$. So the second part says: *each term is the one before it, plus 3*. A rule that uses earlier terms is **recursive**. A rule such as $`a_n = 3n + 17`$, which needs only the place, is **explicit**.

| | Recursive | Explicit |
|---|---|---|
| Rule | $`a_1 = 20, \; a_n = a_{n-1} + 3`$ | $`a_n = 3n + 17`$ |
| To get $`a_{50}`$ | you need the 49 terms before it | put in 50 |
| Good for | saying how something changes | jumping to any place |

## Step by step

*Find the first five terms of $`a_1 = 2`$, $`a_n = 3a_{n-1} - 1`$.*

```math
\begin{aligned}
a_1 &= 2 \\
a_2 &= 3 \cdot 2 - 1 = 5 \\
a_3 &= 3 \cdot 5 - 1 = 14 \\
a_4 &= 3 \cdot 14 - 1 = 41 \\
a_5 &= 3 \cdot 41 - 1 = 122
\end{aligned}
```

Always take the term you've just found, and put it into the rule again. It's the same as $`f(f(f(2)))`$ with $`f(x) = 3x - 1`$, a function used on its own result ([AT9](/tracks/algebra-2/at09-one-after-another)).

> [!PITFALL]
> Without a start, a recursive rule is worth nothing. $`a_n = 3a_{n-1} - 1`$ with $`a_1 = \frac{1}{2}`$ gives 1/2, 1/2, 1/2, and so on forever. Same rule, another start, another sequence.

## The place can be in it, too

Stack cans in a triangle. A new bottom row at level $`n`$ has $`n`$ cans:

```math
a_1 = 1, \qquad a_n = a_{n-1} + n
```

That gives $`1, 3, 6, 10, 15`$, the **triangular numbers**. In [AT55](/tracks/algebra-2/at55-first-plus-last) you'll find a rule that jumps to any place.

## Two terms back

Leonardo of Pisa, called Fibonacci, asked in 1202 about pairs of rabbits. Every month there are the pairs of last month, and the pairs that are old enough have new ones: as many as there were two months ago.

```math
a_1 = 1, \quad a_2 = 1, \qquad a_n = a_{n-1} + a_{n-2}
```

Each number is the sum of the two before it: $`1, 1, 2, 3, 5, 8, 13, 21, 34, 55`$. This rule needs **two** numbers to start.

Divide neighbors: $`\frac{8}{5} = 1.6`$, $`\frac{21}{13} \approx 1.615`$, $`\frac{55}{34} \approx 1.618`$. The quotients get close to $`\frac{1 + \sqrt{5}}{2} \approx 1.618`$, the golden ratio.

> [!TIP]
> In the [math tools](/math): `iterate(3a - 1, a, 2, 5)` starts with 2 and gives five terms. For two terms back it's `iterate(a + b, [a, b], [1, 1], 10)`.

## Practice

1. $`a_1 = 4`$, $`a_n = a_{n-1} + 6`$. What is $`a_4`$?
2. $`a_1 = 3`$, $`a_n = 2a_{n-1}`$. What is $`a_5`$?
3. $`a_1 = 10`$, $`a_n = 2a_{n-1} - 5`$. What is $`a_4`$?
4. $`a_1 = 80`$, $`a_n = \frac{a_{n-1}}{2} + 10`$. What is $`a_4`$?
5. $`a_1 = 1`$, $`a_n = n \cdot a_{n-1}`$. What is $`a_5`$?
6. $`a_1 = 2`$, $`a_2 = 5`$, $`a_n = a_{n-1} + a_{n-2}`$. What is $`a_6`$?
7. $`a_1 = 1`$, $`a_2 = 3`$, $`a_n = a_{n-1} - a_{n-2}`$. What is $`a_7`$?
8. $`a_1 = 0`$, $`a_n = a_{n-1} + 2n`$. What is $`a_4`$?
9. Which start makes $`a_n = 2a_{n-1} - 7`$ stay the same forever?
10. Find a recursive rule for 5, 9, 13, 17.

:::solution Answers
1. $`22`$
2. $`48`$
3. $`45`$, because the terms are $`10, 15, 25, 45`$.
4. $`\frac{55}{2}`$, because the terms are $`80, 50, 35, 27.5`$.
5. $`120`$, because $`1 \cdot 2 \cdot 3 \cdot 4 \cdot 5 = 120`$.
6. $`31`$, because the terms are $`2, 5, 7, 12, 19, 31`$.
7. $`1`$, because the terms are $`1, 3, 2, -1, -3, -2, 1`$.
8. $`18`$, because the terms are $`0, 4, 10, 18`$.
9. $`7`$, because $`2 \cdot 7 - 7 = 7`$.
10. $`a_1 = 5`$, $`a_n = a_{n-1} + 4`$
:::

## Self-check

> [!CHECK]
> - What does $`a_{n-1}`$ mean, and how is it different from $`a_n - 1`$?
> - When is an explicit rule better?
> - Why does the Fibonacci rule need two numbers to start?
