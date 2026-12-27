---
title: "AT49: Numbers in a row"
group: "Unit 5: Sequences and series"
summary: A sequence is a row of numbers with a first, a second and a third one. A rule can tell you any of them.
---
## What you'll learn

- what a sequence is, and how to write one
- how to get any number of it from a rule
- why a few numbers alone never prove a rule

## A first, a second, a third

The rows of a theater have 20, 23, 26, 29, … seats. That's a **sequence**: numbers in a fixed order. Each number is a **term**, and every term has a place.

```math
a_1 = 20, \quad a_2 = 23, \quad a_3 = 26, \quad a_4 = 29
```

Read $`a_3`$ as "a three" or "a sub three". The small 3 isn't an exponent, and nothing gets multiplied. It's only the number of the place.

| Place $`n`$ | 1 | 2 | 3 | 4 |
|---|---|---|---|---|
| Term $`a_n`$ | 20 | 23 | 26 | 29 |

A sequence is a function ([AT0](/tracks/algebra-2/at00-what-a-function-is)). The place goes in, the term comes out. What's new is what may go in: only 1, 2, 3 and so on. There is no row number 2.5.

## A rule for every place

A formula with $`n`$ gives you every term at once. For the theater it's

```math
a_n = 3n + 17
```

Put the place in. Row 12 has $`a_{12} = 3 \cdot 12 + 17 = 53`$ seats, and you didn't have to go through the eleven rows before it.

Some more rules, and what they make:

| Rule | The first five terms |
|---|---|
| $`a_n = 2n`$ | 2, 4, 6, 8, 10 |
| $`a_n = n^2`$ | 1, 4, 9, 16, 25 |
| $`a_n = 2^n`$ | 2, 4, 8, 16, 32 |
| $`a_n = \frac{1}{n}`$ | 1, 1/2, 1/3, 1/4, 1/5 |
| $`a_n = (-1)^n`$ | -1, 1, -1, 1, -1 |

The last one is worth a note. An even power of -1 is 1, and an odd one is -1. So the factor $`(-1)^n`$ makes the signs take turns. It starts with a minus, and $`(-1)^{n+1}`$ starts with a plus.

## Draw it

Each term is a point. The place goes to the right, the term goes up.

```graph
alt: Six separate points. The one at place 1 is at height 6, and the others are at 3, 2, 1.5, 1.2 and 1. They get lower and lower, and no line connects them.
title: a_n = 6/n
x: 0..7
y: 0..7
xstep: 1
ystep: 1
point (1, 6)
point (2, 3)
point (3, 2)
point (4, 1.5)
point (5, 1.2)
point (6, 1)
```

Leave the points alone. A line between them would claim that there's a term at place 1.5.

## Is this number in it?

*Is 101 a term of $`a_n = 3n + 17`$?* Then some place $`n`$ has the term 101:

```math
\begin{aligned}
3n + 17 &= 101 && \text{subtract 17} \\
3n &= 84 && \text{divide by 3} \\
n &= 28
\end{aligned}
```

28 is a place, so yes: row 28 has 101 seats. For 100 you'd get $`n = \frac{83}{3}`$. That isn't a whole number, so no row has 100 seats.

> [!PITFALL]
> *1, 2, 4, 8, 16. What's next?* 32, if the rule is "double it". But draw dots on a circle, connect them all, and count the pieces: 1, 2, 4, 8, 16, and then **31**. The first terms never prove a rule. You need to know where the numbers come from.

> [!TIP]
> The [math tools](/math) can look for a rule: `sequence(20, 23, 26, 29)`. And `terms(3n + 17, n, 1, 6)` lists the terms.

## Practice

1. $`a_n = 5n - 2`$. What is $`a_4`$?
2. $`a_n = n^2 + 1`$. What is $`a_{10}`$?
3. List the first four terms of $`a_n = 3 \cdot 2^n`$.
4. List the first four terms of $`a_n = (-1)^{n+1} \cdot n`$.
5. At which place is 57 in $`a_n = 4n + 1`$?
6. Is 50 a term of $`a_n = 6n - 3`$?
7. Find a rule for 1/2, 2/3, 3/4, 4/5.
8. Find a rule for 7, 14, 21, 28.
9. Find a rule for -1, 4, -9, 16.
10. $`a_n = \frac{n}{n+1}`$. What is $`a_{99}`$?

:::solution Answers
1. $`18`$
2. $`101`$
3. $`6, 12, 24, 48`$
4. $`1, -2, 3, -4`$
5. $`14`$
6. No. $`6n - 3 = 50`$ gives $`n = \frac{53}{6}`$, and that's no whole number.
7. $`a_n = \frac{n}{n+1}`$
8. $`a_n = 7n`$
9. $`a_n = (-1)^n \cdot n^2`$
10. $`\frac{99}{100}`$
:::

## Self-check

> [!CHECK]
> - What does the small number in $`a_7`$ tell you?
> - Why don't you connect the points of a sequence?
> - How do you find out whether a number is a term?
