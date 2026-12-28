---
title: "DM64: Nothing left over"
group: "Unit 5: Whole numbers and primes"
summary: What it means that one number divides another, and which rules follow from it.
---
## What you'll learn

- what $`a \mid b`$ means, also for 0 and negative numbers
- three rules that carry the whole unit
- quick tests for 2, 3, 4, 5, 8 and 9

## The oldest question about numbers

12 cookies for 4 children: everybody gets 3, and nothing is left over. 12 cookies for 5 children: there's a fight. The first question of **number theory** is as simple as that. Which numbers go into which?

> [!NOTE]
> $`a`$ **divides** $`b`$ if there's a whole number $`k`$ with $`b = a \cdot k`$. You write $`a \mid b`$. Then $`a`$ is a **divisor** of $`b`$, and $`b`$ is a **multiple** of $`a`$.

You know the sign from [DM9](/tracks/discrete-math/dm09-show-it-directly). Some cases look strange, but the definition decides them:

- $`1 \mid b`$ for every $`b`$, because $`b = 1 \cdot b`$.
- $`a \mid 0`$ for every $`a`$, because $`0 = a \cdot 0`$. So 0 has **all** numbers as divisors.
- $`-3 \mid 12`$, because $`12 = (-3) \cdot (-4)`$. Usually, you only list the positive divisors.

$`a \mid b`$ is a statement, true or false. It isn't a fraction and has no value. $`3 \mid 12`$ is true, $`\frac{12}{3}`$ is 4.

## Three rules

> [!NOTE]
> 1. If $`a \mid b`$ and $`b \mid c`$, then $`a \mid c`$.
> 2. If $`a \mid b`$ and $`a \mid c`$, then $`a \mid b + c`$ and $`a \mid b - c`$.
> 3. If $`a \mid b`$, then $`a \mid b \cdot m`$ for every whole number $`m`$.

Rules 2 and 3 together say: $`a`$ divides **every mix** of $`b`$ and $`c`$, such as $`5b - 7c`$.

> *Why?* Say $`b = ak`$ and $`c = al`$. Then $`5b - 7c = 5ak - 7al = a(5k - 7l)`$, and that's a multiple of $`a`$. ∎

There's a second way to read rule 2. If $`a`$ divides a sum and one of its parts, it divides the other part, too. That's how you test 1000 with 7 in your head: $`1000 = 700 + 300`$, then $`300 = 280 + 20`$. 7 divides 700 and 280, but not 20. So $`7 \nmid 1000`$.

## Look at the last digits

Every number is a multiple of 10 plus its last digit. 2 and 5 divide 10, so only the last digit counts. In the same way, 4 divides 100, and 8 divides 1000.

| Divisor | Look at |
|---|---|
| 2, 5, 10 | the last digit |
| 4, 25 | the last 2 digits |
| 8 | the last 3 digits |
| 3, 9 | the sum of all digits |

*Does 4 divide 7,316?* It divides 16, so yes. The 7300 doesn't matter.

And why the sum of the digits? Take 4,752:

```math
4752 = 4 \cdot 999 + 7 \cdot 99 + 5 \cdot 9 + (4 + 7 + 5 + 2)
```

9 divides 999, 99 and 9. So it divides 4752 exactly when it divides the sum in the bracket, and that's 18. Yes! With 3, it's the same story.

> [!PITFALL]
> From $`a \mid c`$ and $`b \mid c`$, it doesn't follow that $`a \cdot b \mid c`$. 4 and 6 divide 12, but 24 doesn't. When it's true after all, you'll see in [DM68](/tracks/discrete-math/dm68-two-jugs-of-water).

> [!TIP]
> `divisors(4752)` ([try it](/math#divisors%284752%29)) lists everything that divides a number, and `mod(1000, 7)` ([try it](/math#mod%281000%2C%207%29)) shows what's left over.

## Practice

True or false?

1. $`6 \mid 54`$
2. $`54 \mid 6`$
3. $`7 \mid 0`$
4. $`9 \mid 123456789`$

Think:

5. Which digit can stand at the end of 73? so that 8 divides the number?
6. $`a`$ divides 100 and 130. Name the largest such $`a`$.
7. How many positive divisors does 12 have?
8. For which positive $`n`$ does $`n`$ divide $`n + 6`$? How many are there?
9. The sum of the digits of a number is 24. Is it divisible by 3? And by 9?

:::solution Answers
1. True, because $`54 = 6 \cdot 9`$.
2. False. A positive number has no larger divisors.
3. True, because $`0 = 7 \cdot 0`$.
4. True. The digits add up to 45, and 9 divides that.
5. $`6`$, because $`736 = 8 \cdot 92`$.
6. $`10`$. It has to divide the difference 30, too, and then $`100 - 3 \cdot 30 = 10`$.
7. $`6`$: 1, 2, 3, 4, 6 and 12.
8. $`4`$. $`n`$ divides $`n`$, so it has to divide 6: 1, 2, 3 or 6.
9. Yes for 3, no for 9.
:::

## Self-check

> [!CHECK]
> - What does $`a \mid b`$ mean, without the word "divide"?
> - Why does every number divide 0?
> - Why do the digits 4752 tell you something about 9?

## Checkpoint

Most of the time, something **is** left over. In [DM65](/tracks/discrete-math/dm65-whats-left-over), that becomes the most useful part.
