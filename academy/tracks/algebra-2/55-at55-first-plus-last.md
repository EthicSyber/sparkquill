---
title: "AT55: First plus last"
group: "Unit 5: Sequences and series"
summary: To add up an arithmetic sequence, take the first and the last term together, and multiply by half the number of terms.
---
## What you'll learn

- how to add up 1 to 100 in your head
- the formula for an arithmetic sum, and why it's true
- how to find out how many terms you need

## Forwards and backwards

There's a famous story about Carl Friedrich Gauss. The teacher wanted some quiet and told the class to add the numbers from 1 to 100. The boy had the answer at once.

Here's the idea. Write the sum $`s`$ down, and below it once more, backwards:

```math
\begin{aligned}
s &= 1 + 2 + 3 + \dots + 100 \\
s &= 100 + 99 + 98 + \dots + 1
\end{aligned}
```

Every pair in a column makes 101. There are 100 columns, so $`2s = 100 \cdot 101`$, and

```math
s = \frac{100 \cdot 101}{2} = 5050
```

The same with any last number $`n`$:

```math
\sum_{k=1}^{n} k = \frac{n(n+1)}{2}
```

That's the triangular number from [AT53](/tracks/algebra-2/at53-look-at-the-differences). You can see it: two equal stairs make a rectangle.

```graph
alt: A rectangle, 5 wide and 4 high, cut in two by a line in the shape of stairs. Below the stairs are columns with 1, 2, 3 and 4 squares, and above them are the same columns upside down.
x: -0.5..5.5
y: -0.5..4.5
xstep: 1
ystep: 1
size: equal
polygon (1, 0) (5, 0) (5, 4) (4, 4) (4, 3) (3, 3) (3, 2) (2, 2) (2, 1) (1, 1)
polygon (0, 0) (1, 0) (1, 1) (2, 1) (2, 2) (3, 2) (3, 3) (4, 3) (4, 4) (0, 4)
text (3.5, 0.8) "1 + 2 + 3 + 4"
text (1.5, 3.2) "4 + 3 + 2 + 1"
```

## Any arithmetic sequence

Forwards and backwards works whenever the steps are equal. One row goes up by $`d`$, the other goes down by $`d`$, so every column has the same sum: the first plus the last term.

```math
s_n = \frac{n}{2} \cdot (a_1 + a_n)
```

> **Half the number of terms, times first plus last.**

*Add up the first 20 terms of 3, 7, 11, …* The last one is $`a_{20} = 3 + 19 \cdot 4 = 79`$. So

```math
s_{20} = \frac{20}{2} \cdot (3 + 79) = 820
```

## First count, then add

*Work out 5 + 8 + 11 + … + 125.* You know the last term, but not how many there are. From 5 to 125 there are $`\frac{125 - 5}{3} = 40`$ steps, so 41 terms:

```math
s_{41} = \frac{41}{2} \cdot (5 + 125) = 2665
```

## With a sigma

*Work out $`\sum_{k=1}^{50} (4k - 1)`$.* The terms go up by 4 each time, so it's arithmetic. The first is 3, the last is 199:

```math
\sum_{k=1}^{50} (4k - 1) = \frac{50}{2} \cdot (3 + 199) = 5050
```

You can also take it apart: $`4 \cdot \frac{50 \cdot 51}{2} - 50 = 5050`$.

## How many do I need?

*You stack logs: 1 in the top row, 2 below it, and so on. How many rows do 200 logs fill?*

```math
\begin{aligned}
\frac{n(n+1)}{2} &= 200 && \text{multiply by 2} \\
n^2 + n - 400 &= 0
\end{aligned}
```

The positive solution is $`\frac{-1 + \sqrt{1601}}{2} \approx 19.51`$. So 19 rows are full. They take $`\frac{19 \cdot 20}{2} = 190`$ logs, and 10 are left over.

> [!NOTE]
> The odd numbers have a beautiful sum: $`1 = 1`$, $`1 + 3 = 4`$, $`1 + 3 + 5 = 9`$. The first $`n`$ odd numbers add up to $`\frac{n}{2} \cdot (1 + 2n - 1) = n^2`$.

> [!NOTE]
> The squares and the cubes have formulas, too: $`\sum_{k=1}^{n} k^2 = \frac{n(n+1)(2n+1)}{6}`$ and $`\sum_{k=1}^{n} k^3 = \frac{n^2 (n+1)^2}{4}`$. You'll prove one of them in [AT61](/tracks/algebra-2/at61-true-for-every-n).

## Practice

1. Work out $`1 + 2 + 3 + \dots + 60`$.
2. Work out $`\sum_{k=1}^{30} k`$.
3. Work out $`2 + 4 + 6 + \dots + 100`$.
4. $`a_1 = 7`$, $`d = 3`$. What's the sum of the first 15 terms?
5. Work out $`10 + 13 + 16 + \dots + 70`$.
6. Work out $`\sum_{k=1}^{40} (5k + 2)`$.
7. What's the sum of the first 25 odd numbers?
8. A theater has 30 rows. The first has 20 seats, and each row has 3 more than the one before it. How many seats are there?
9. Work out $`51 + 52 + 53 + \dots + 100`$.
10. $`1 + 2 + \dots + n = 325`$. What is $`n`$?

:::solution Answers
1. $`1830`$
2. $`465`$
3. $`2550`$
4. $`420`$, because the last one is 49, and $`\frac{15}{2} \cdot (7 + 49) = 420`$.
5. $`840`$, because there are 21 terms.
6. $`4180`$, because $`\frac{40}{2} \cdot (7 + 202) = 4180`$.
7. $`625`$, because $`25^2 = 625`$.
8. $`1905`$, because the last row has 107, and $`\frac{30}{2} \cdot (20 + 107) = 1905`$.
9. $`3775`$, because $`\frac{50}{2} \cdot (51 + 100) = 3775`$.
10. $`25`$, because $`\frac{25 \cdot 26}{2} = 325`$.
:::

## Self-check

> [!CHECK]
> - Why does every column have the same sum?
> - Where does the 2 below the fraction bar come from?
> - What do you have to find out first when only the last term is given?
