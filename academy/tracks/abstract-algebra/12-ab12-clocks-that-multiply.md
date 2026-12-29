---
title: "AB12: Clocks that multiply"
group: "Unit 1: Symmetry and groups"
summary: On a clock, you can multiply, too. You only have to leave out the numbers that can't be undone.
---
## What you'll learn

- which numbers on a clock form a group when you multiply
- how to find the order of a number
- why the last digit of a power repeats

## Leave some out

Multiply on the clock with 10 numbers. That means: only the last digit counts. Is it a group? 1 does nothing. But 2 can't be undone. All multiples of 2 end in an even digit, so none of them ends in 1.

So throw out everybody who can't be undone. Who's left?

- 1 undoes itself.
- 3 and 7 undo each other, because $`3 \cdot 7 = 21`$ ends in 1.
- 9 undoes itself, because $`9 \cdot 9 = 81`$ ends in 1.

| · | 1 | 3 | 7 | 9 |
|---|---|---|---|---|
| **1** | 1 | 3 | 7 | 9 |
| **3** | 3 | 9 | 1 | 7 |
| **7** | 7 | 1 | 9 | 3 |
| **9** | 9 | 7 | 3 | 1 |

A small sudoku. It's a group!

> [!NOTE]
> $`U_n`$ are the numbers from 1 to $`n`$ that share no factor with $`n`$, multiplied on the clock with $`n`$ numbers. It has $`\varphi(n)`$ members.

They're exactly the numbers with an inverse. You saw in [DM75](/tracks/discrete-math/dm75-divide-on-a-clock) why: $`a`$ and $`n`$ share no factor exactly when you can find $`x`$ and $`y`$ with $`ax + ny = 1`$, and then $`x`$ undoes $`a`$.

## Order again

How often do you multiply 3 by itself until you're at 1? The powers of 3 end in 3, 9, 7, 1. So its order in $`U_{10}`$ is 4. For 9, it's 2.

That's why the last digits of powers repeat. What's the last digit of $`3^{100}`$? The order of 3 is 4, and 4 divides 100. So it's 1.

For $`7^{2026}`$: 7 has the order 4, too, and $`2026 = 4 \cdot 506 + 2`$. So it ends like $`7^2 = 49`$, in 9.

## When the clock is prime

If $`p`$ is a prime number, only 0 has to go. All of $`1, 2, \ldots, p - 1`$ stay, so $`U_p`$ has $`p - 1`$ members. For $`p = 7`$:

| Number | Its powers | Order |
|---|---|---|
| 1 | 1 | 1 |
| 2 | 2, 4, 1 | 3 |
| 3 | 3, 2, 6, 4, 5, 1 | 6 |
| 4 | 4, 2, 1 | 3 |
| 5 | 5, 4, 6, 2, 3, 1 | 6 |
| 6 | 6, 1 | 2 |

Look at the orders: 1, 2, 3 and 6. They all divide 6, the number of members. That's no accident, and the reason comes in the next unit.

> [!PITFALL]
> It's the same clock, but a different group. $`Z_{10}`$ has all 10 numbers and adds. $`U_{10}`$ has 4 numbers and multiplies. Always say which operation you mean.

> [!TIP]
> `units(10)` ([try it](/math#units%2810%29)) shows the table, and `order(3, 10)` ([try it](/math#order%283%2C%2010%29)) counts the steps.

## Practice

1. How many members does $`U_{12}`$ have?
2. What's $`7 \cdot 11`$ in $`U_{12}`$?
3. What undoes 5 in $`U_7`$?
4. What's the order of 2 in $`U_9`$?
5. What's the order of 4 in $`U_5`$?
6. What's the last digit of $`3^{42}`$?
7. What's $`x`$, if $`3x = 5`$ in $`U_7`$?
8. Is 6 a member of $`U_{15}`$?
9. How many members of $`U_8`$ undo themselves?

:::solution Answers
1. $`4`$: 1, 5, 7 and 11.
2. $`5`$, because $`77 = 6 \cdot 12 + 5`$.
3. $`3`$, because $`5 \cdot 3 = 15`$, and that's 1 on the clock with 7 numbers.
4. $`6`$. The powers are 2, 4, 8, 7, 5 and 1.
5. $`2`$, because $`4 \cdot 4 = 16`$, and that's 1.
6. $`9`$. $`42 = 4 \cdot 10 + 2`$, so it ends like $`3^2 = 9`$.
7. $`4`$. $`3 \cdot 4 = 12`$, and that's 5.
8. No. 6 and 15 share the factor 3.
9. $`4`$. All of them: 1, 3, 5 and 7.
:::

## Self-check

> [!CHECK]
> - Which numbers can be undone on a clock that multiplies?
> - Why do the last digits of powers repeat?
> - How many members does $`U_p`$ have for a prime number $`p`$?
