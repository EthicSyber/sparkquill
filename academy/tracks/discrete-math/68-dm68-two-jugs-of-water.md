---
title: "DM68: Two jugs of water"
group: "Unit 5: Whole numbers and primes"
summary: With a jug for 5 liters and one for 8, you can measure every number of liters. With 6 and 9, you can't.
---
## What you'll learn

- how to write the gcd as a mix of the two numbers
- which equations $`ax + by = c`$ have solutions in whole numbers
- how to find all of them

## A riddle from the movies

You have a jug for 5 liters and one for 3 liters, and a river. How do you measure exactly 4 liters? Fill the 5, pour it into the 3, and 2 liters are left. Empty the 3, pour in the 2. Fill the 5 again, and pour into the 3 until it's full: 1 liter goes in, and 4 stay.

You filled the 5 twice and emptied the 3 twice: $`2 \cdot 5 - 2 \cdot 3 = 4`$. Whatever you do, it's always a **mix** $`5x + 3y`$, where $`x`$ and $`y`$ are whole numbers. Negative means: poured out.

With jugs for 6 and 9 liters, each mix is a multiple of 3. So you'll never measure 4 liters. But can you always get the **gcd**?

> [!NOTE]
> **Bézout's identity:** for all whole numbers $`a`$ and $`b`$ (not both 0), there are whole numbers $`x`$ and $`y`$ with
>
> ```math
> ax + by = \gcd(a, b)
> ```

## Euclid does the work

Go through Euclid's algorithm, and write each rest as a mix of the first two numbers. For 252 and 198:

| Number | times 252 | times 198 | How |
|---|---|---|---|
| 252 | 1 | 0 | |
| 198 | 0 | 1 | |
| 54 | 1 | -1 | first row minus 1 times the second |
| 36 | -3 | 4 | second minus 3 times the third |
| 18 | 4 | -5 | third minus 1 times the fourth |

So $`18 = 4 \cdot 252 - 5 \cdot 198`$. Check it: $`1008 - 990 = 18`$. ✓

Each row is an old one minus a multiple of another one, so it stays a mix. And the last rest is the gcd. That's the whole proof.

## All the solutions

> [!NOTE]
> $`ax + by = c`$ has solutions in whole numbers exactly when $`\gcd(a, b) \mid c`$.

Equations in which only whole numbers count are called **Diophantine**, after Diophantus of Alexandria.

*You pay 71 with notes of 5 and coins of 8. How many of each?* That's $`5x + 8y = 71`$. The gcd is 1, so there are solutions. From $`1 = 5 \cdot (-3) + 8 \cdot 2`$, multiply by 71: $`x = -213`$, $`y = 142`$. It's right, but nobody pays like that.

Now trade: 8 notes of 5 are worth as much as 5 coins of 8. So you can add 8 to $`x`$ and take 5 from $`y`$, as often as you like:

```math
x = -213 + 8k, \quad y = 142 - 5k
```

With $`k = 27`$, you get $`x = 3`$ and $`y = 7`$. With $`k = 28`$, it's $`x = 11`$ and $`y = 2`$. These are the only two without negative numbers.

> [!NOTE]
> If $`(x_0, y_0)`$ is one solution and $`d = \gcd(a, b)`$, then all the solutions are
>
> ```math
> x = x_0 + \frac{b}{d} \cdot k, \quad y = y_0 - \frac{a}{d} \cdot k
> ```

## A small lemma with a great future

> [!NOTE]
> **Euclid's lemma:** if $`a \mid bc`$, and $`a`$ and $`b`$ are coprime, then $`a \mid c`$.

> *Why?* There are $`x`$ and $`y`$ with $`ax + by = 1`$. Multiply by $`c`$: $`acx + bcy = c`$. $`a`$ divides the first part, and it divides $`bc`$. So it divides the sum, and that's $`c`$. ∎

It also answers the question from [DM64](/tracks/discrete-math/dm64-nothing-left-over): if $`a \mid c`$ and $`b \mid c`$, **and** $`a`$ and $`b`$ are coprime, then $`ab \mid c`$. So 6 divides a number exactly when 2 and 3 do.

> [!PITFALL]
> The $`x`$ and $`y`$ from Bézout aren't the only ones. $`18 = 4 \cdot 252 - 5 \cdot 198`$ is right, and $`18 = -7 \cdot 252 + 9 \cdot 198`$ is right, too.

> [!TIP]
> `bezout(252, 198)` ([try it](/math#bezout%28252%2C%20198%29)) shows the table, and `dioph(5, 8, 71)` ([try it](/math#dioph%285%2C%208%2C%2071%29)) gives all the solutions with a letter $`k`$.

## Practice

Is there a solution in whole numbers?

1. $`6x + 10y = 8`$
2. $`6x + 9y = 20`$
3. $`17x + 40y = 1`$

Calculate:

4. $`7x + 5y = 1`$. What's the smallest $`x`$ from 0 up?
5. $`4x + 7y = 41`$ with $`x, y \ge 0`$. What's $`x`$?
6. In how many ways can you pay 100 with notes of 5 and 20? You may use only one kind.

Think:

7. You have jugs for 12 and 20 liters. What's the smallest amount you can measure?
8. 4 and 9 divide a number. Which larger number divides it for sure?
9. You have as many stamps of 5 and 8 cents as you like. What's the largest amount you **can't** put on a letter exactly?

:::solution Answers
1. Yes, because $`\gcd(6, 10) = 2`$ divides 8.
2. No, because $`\gcd(6, 9) = 3`$ doesn't divide 20.
3. Yes, because 17 and 40 are coprime.
4. $`3`$, with $`y = -4`$: $`21 - 20 = 1`$.
5. $`5`$, with $`y = 3`$: $`20 + 21 = 41`$. The next one would be $`x = 12`$, and then $`y`$ is negative.
6. $`6`$, with 0 to 5 notes of 20.
7. $`4`$, because $`\gcd(12, 20) = 4`$.
8. $`36`$, because 4 and 9 are coprime.
9. $`27`$. From 28 on, everything works. In general, it's $`ab - a - b`$ for coprime numbers.
:::

## Self-check

> [!CHECK]
> - Why is every row of the table a mix of the first two numbers?
> - When does $`ax + by = c`$ have a solution?
> - How do you get from one solution to all the others?

## Checkpoint

Coprime numbers share no factor. But what are the factors made of? Time for the atoms among the numbers: [DM69](/tracks/discrete-math/dm69-the-sieve).
