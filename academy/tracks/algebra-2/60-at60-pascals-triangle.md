---
title: "AT60: Pascal's triangle"
group: "Unit 5: Sequences and series"
summary: The numbers in a power such as (a + b)⁵ stand in a triangle in which each number is the sum of the two above it.
---
## What you'll learn

- how to build Pascal's triangle
- how to multiply out $`(a + b)^n`$ without multiplying
- what the numbers count, and how to get one of them directly

## Look at the powers

You know the first one ([AL42](/tracks/algebra/al42-the-square-of-a-sum)):

```math
\begin{aligned}
(a + b)^2 &= a^2 + 2ab + b^2 \\
(a + b)^3 &= a^3 + 3a^2 b + 3a b^2 + b^3 \\
(a + b)^4 &= a^4 + 4a^3 b + 6a^2 b^2 + 4a b^3 + b^4
\end{aligned}
```

Two patterns are in there. The powers of $`a`$ go down by one, while those of $`b`$ go up. Together the exponents always make $`n`$. And the numbers in front are:

```text
row 0               1
row 1             1   1
row 2           1   2   1
row 3         1   3   3   1
row 4       1   4   6   4   1
row 5     1   5  10  10   5   1
row 6   1   6  15  20  15   6   1
```

> **Each number is the sum of the two above it, and each row starts and ends with 1.**

That's **Pascal's triangle**. It was known in Persia, India and China long before Blaise Pascal wrote about it in the 17th century.

Why the sum of two? Multiply $`(a+b)^3`$ once more by $`a + b`$. A term $`a^2 b^2`$ comes about in two ways: from $`3a b^2`$ times $`a`$, and from $`3a^2 b`$ times $`b`$. So its number is $`3 + 3 = 6`$.

## Use it

*Multiply out $`(x + 2)^5`$.* Take row 5. The powers of $`x`$ go down, the powers of 2 go up:

```math
\begin{aligned}
(x + 2)^5 &= x^5 + 5x^4 \cdot 2 + 10x^3 \cdot 4 + 10x^2 \cdot 8 + 5x \cdot 16 + 32 \\
&= x^5 + 10x^4 + 40x^3 + 80x^2 + 80x + 32
\end{aligned}
```

*Multiply out $`(2x - 1)^4`$.* Here $`a = 2x`$ and $`b = -1`$. Keep the brackets, and the signs take turns by themselves:

```math
\begin{aligned}
(2x - 1)^4 &= (2x)^4 - 4(2x)^3 + 6(2x)^2 - 4(2x) + 1 \\
&= 16x^4 - 32x^3 + 24x^2 - 8x + 1
\end{aligned}
```

> [!PITFALL]
> $`(2x)^3`$ is $`8x^3`$, not $`2x^3`$. The power goes to the 2 as well.

## What the numbers count

$`(a+b)^5`$ is five brackets. To get a term, choose $`a`$ or $`b`$ from every bracket. You get $`a^3 b^2`$ whenever you choose $`b`$ from exactly two of the five. In how many ways can you pick 2 of 5? In 10, and that's the number in the triangle.

The number of ways to choose $`k`$ things out of $`n`$ is written $`\binom{n}{k}`$ and read "$`n`$ choose $`k`$". It's the number in row $`n`$ at place $`k`$, where both counts start at **0**.

There's a formula that doesn't need the rows above:

```math
\binom{n}{k} = \frac{n!}{k! \cdot (n - k)!}
```

$`n!`$ is $`n`$ factorial, the product of all whole numbers from 1 to $`n`$, and $`0! = 1`$. Most of it cancels, so work with this: $`k`$ factors from $`n`$ down, over $`k`$ factors from 1 up.

```math
\binom{10}{3} = \frac{10 \cdot 9 \cdot 8}{1 \cdot 2 \cdot 3} = 120
```

So a team of 3 out of 10 people can be put together in 120 ways.

## The binomial theorem

All of it in one line:

```math
(a + b)^n = \sum_{k=0}^{n} \binom{n}{k} a^{n-k} b^k
```

*What stands in front of $`x^7`$ in $`(x + 3)^{10}`$?* For $`x^7`$ you need $`k = 3`$: $`\binom{10}{3} \cdot 3^3 = 120 \cdot 27 = 3240`$. One term, without the other ten.

> [!NOTE]
> Put in $`a = b = 1`$. Then $`2^n`$ is the sum of row $`n`$: $`1 + 4 + 6 + 4 + 1 = 16`$. Each of $`n`$ things is in or out, so a set of $`n`$ things has $`2^n`$ subsets.

> [!TIP]
> In the [math tools](/math), `pascal(5)` is a row, `comb(10, 3)` is one number, and `expand((x + 2)^5)` shows the steps.

## Practice

1. Which numbers are in row 7 of Pascal's triangle?
2. Multiply out $`(x + 1)^5`$.
3. Multiply out $`(x + 3)^4`$.
4. Multiply out $`(x - 2)^4`$.
5. Multiply out $`(2x + 1)^5`$.
6. What is $`\binom{8}{2}`$?
7. What is $`\binom{12}{9}`$?
8. What's the number in front of $`x^5`$ in $`(x + 2)^8`$?
9. What's the sum of all numbers in row 10?
10. A pizzeria has 9 toppings. How many pizzas with 4 different toppings are possible?

:::solution Answers
1. $`1, 7, 21, 35, 35, 21, 7, 1`$
2. $`x^5 + 5x^4 + 10x^3 + 10x^2 + 5x + 1`$
3. $`x^4 + 12x^3 + 54x^2 + 108x + 81`$
4. $`x^4 - 8x^3 + 24x^2 - 32x + 16`$
5. $`32x^5 + 80x^4 + 80x^3 + 40x^2 + 10x + 1`$
6. $`28`$
7. $`220`$. Choosing 9 to take is the same as choosing 3 to leave: $`\binom{12}{9} = \binom{12}{3}`$.
8. $`448`$, because $`\binom{8}{3} \cdot 2^3 = 56 \cdot 8 = 448`$.
9. $`1024`$, because $`2^{10} = 1024`$.
10. $`126`$
:::

## Self-check

> [!CHECK]
> - How do you get a row from the one above it?
> - What does $`\binom{5}{2}`$ count?
> - Why do the signs take turns in $`(x - 2)^4`$?
