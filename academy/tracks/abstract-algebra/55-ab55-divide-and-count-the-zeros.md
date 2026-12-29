---
title: "AB55: Divide and count the zeros"
group: "Unit 4: Rings and polynomials"
summary: Long division works over every field. It shows that a polynomial never has more zeros than its degree, and that settles an old question.
---
## What you'll learn

- how to divide polynomials over a clock
- why the degree limits the number of zeros
- why the units of a finite field are always a clock

## The same long division

Divide $`x^3 + 2x + 1`$ by $`x + 3`$ over $`Z_5`$. It goes as in school. Only subtracting looks different, because $`-3`$ is $`2`$.

- $`x^2 \cdot (x + 3) = x^3 + 3x^2`$. Take it away: $`-3x^2 + 2x + 1`$, and that's $`2x^2 + 2x + 1`$.
- $`2x \cdot (x + 3) = 2x^2 + 6x`$. Take it away: $`-4x + 1`$, and that's $`x + 1`$.
- $`1 \cdot (x + 3)`$. Take it away: $`-2`$, and that's $`3`$.

So $`x^3 + 2x + 1 = (x^2 + 2x + 1)(x + 3) + 3`$.

> [!NOTE]
> Over a field, for all polynomials $`f`$ and $`g \ne 0`$, there are exactly one $`q`$ and one $`r`$ with $`f = qg + r`$, where $`r`$ is 0 or has a smaller degree than $`g`$.

It needs a field, because in each step you divide by the first number of $`g`$. So polynomials over a field are a Euclidean ring, and the degree is the size.

## Zeros

Divide by $`x - a`$. The rest is a number, because its degree is below 1. Put in $`a`$: $`f(a) = q(a) \cdot 0 + r`$. So the rest is $`f(a)`$. In the example, $`x + 3 = x - 2`$, and $`f(2) = 8 + 4 + 1 = 13`$ leaves 3.

> [!NOTE]
> $`a`$ is a zero of $`f`$ exactly if $`x - a`$ divides $`f`$.

> [!NOTE]
> Over a field, a polynomial of degree $`n`$ has at most $`n`$ zeros.

> **Why?** If $`a`$ is a zero, $`f = (x - a) \cdot q`$, and $`q`$ has the degree $`n - 1`$. Another zero $`b`$ makes $`(b - a) \cdot q(b) = 0`$. There are no zero divisors, so it's a zero of $`q`$. Go on with $`q`$, and after $`n`$ steps, only a number is left. ∎

Over $`Z_{12}`$, $`x^2 - 5x + 6`$ has four zeros. The proof breaks where it says "no zero divisors".

## One member makes them all

In [DM83](/tracks/discrete-math/dm83-one-number-makes-them-all), you saw that on $`Z_p`$, one number makes all others as its powers. Why is there always such a number?

> [!NOTE]
> The units of a finite field are a clock: one member makes all of them.

> **Why?** Let the field have $`m`$ units, and let $`n`$ be the largest order among them. In a commutative group, the orders of all members divide the largest one. So $`a^n = 1`$ for all $`m`$ units, and $`x^n - 1`$ has $`m`$ zeros. It has at most $`n`$. So $`m \le n`$, and the member with the order $`n`$ makes everything. ∎

An algebra fact about zeros, and out comes a theorem about groups. That's typical for a field: both operations help each other.

> [!PITFALL]
> $`U_8`$ isn't a clock. All of its members solve $`x^2 = 1`$, and that's four zeros. $`Z_8`$ isn't a field.

> [!TIP]
> `dividemod(x^3 + 2x + 1, x + 3, Z_5)` ([try it](/math#dividemod%28x%5E3%20%2B%202x%20%2B%201%2C%20x%20%2B%203%2C%20Z_5%29)) shows each step, and `zerosmod(x^3 + 2x + 1, Z_5)` ([try it](/math#zerosmod%28x%5E3%20%2B%202x%20%2B%201%2C%20Z_5%29)) tries all numbers.

## Practice

What's the rest?

1. $`x^4 + 1`$ divided by $`x - 2`$ over $`Z_{11}`$
2. $`x^{50} + 3`$ divided by $`x - 1`$ over $`Z_7`$
3. $`x^3 + x`$ divided by $`x^2 + 1`$ over $`Z_3`$

And now:

4. What's the quotient of $`x^2 + 4`$ and $`x + 1`$ over $`Z_5`$?
5. How many zeros does $`x^2 + 1`$ have on $`Z_{13}`$?
6. How many zeros does $`x^2 + 1`$ have on $`Z_{19}`$?
7. How many zeros does $`x^6 - 1`$ have on $`Z_7`$?
8. Multiply all numbers from 1 to 6 on $`Z_7`$. What do you get, as a number from 0 to 6?
9. How many members of $`Z_{13}`$ make all units as their powers?

:::solution Answers
1. $`6`$. $`16 + 1 = 17`$ leaves 6.
2. $`4`$. $`1 + 3 = 4`$.
3. $`0`$. $`x^3 + x = x(x^2 + 1)`$.
4. $`x + 4`$. $`(x + 1)(x + 4) = x^2 + 5x + 4`$.
5. $`2`$. 5 and 8: $`25 + 1 = 26`$.
6. $`0`$. 19 leaves 3 after dividing by 4.
7. $`6`$. By Fermat, all numbers except 0.
8. $`6`$. $`x^6 - 1 = (x - 1)(x - 2) \cdots (x - 6)`$. Put in 0: $`-1 = 6!`$, because six minus signs cancel.
9. $`4`$. The generators of a clock with 12 numbers: $`\varphi(12) = 4`$.
:::

## Self-check

> [!CHECK]
> - Why does division need a field?
> - What's the rest after dividing by $`x - a`$?
> - Where does the limit for the zeros use that there are no zero divisors?
