---
title: "DM41: Everybody gets the wrong hat"
group: "Unit 3: Counting"
summary: Plus and minus take turns, and an old party game leads to a famous number.
---
## What you'll learn

- how to count orders in which nothing is in its place
- how inclusion and exclusion work for any number of wishes
- why the chance hardly depends on the number of guests

## Three hats

Three guests leave a party, and each one takes a hat without looking. How often does **nobody** get their own hat?

The hats are 1, 2, 3, and guest 1 comes first. There are 6 orders:

| Order | Who has their own hat |
|---|---|
| 1 2 3 | everybody |
| 1 3 2 | guest 1 |
| 2 1 3 | guest 3 |
| 2 3 1 | nobody |
| 3 1 2 | nobody |
| 3 2 1 | guest 2 |

So it's 2 of 6. An order in which nothing is in its own place is called a **derangement**, and their number is $`D_n`$. So $`D_3 = 2`$.

## Take away, put back

With 4 guests, count the rest: orders in which **at least one** guest is right.

- Guest 1 is right: the others have $`3! = 6`$ orders. The same for each of the 4 guests, so take away $`4 \cdot 6 = 24`$.
- But if two are right, you took that order away twice. For each of the $`\binom{4}{2} = 6`$ pairs, the others have $`2! = 2`$ orders. Put back 12.
- For 3 guests, it's too much again: take away $`\binom{4}{3} \cdot 1! = 4`$.
- And for all 4, put back 1.

```math
D_4 = 24 - 24 + 12 - 4 + 1 = 9
```

It's the rule from [DM20](/tracks/discrete-math/dm20-dont-count-twice), for any number of sets. Why does it always come out right? Look at an order in which exactly $`m`$ guests are right. It's counted once for each subset of these $`m`$ guests, with a plus for the even sizes and a minus for the odd ones. In [DM37](/tracks/discrete-math/dm37-the-sum-of-two), you saw that this gives 0 if $`m \ge 1`$. And if nobody is right, it's counted exactly once, right at the start.

> [!NOTE]
> ```math
> D_n = \sum_{k=0}^{n} (-1)^k \binom{n}{k} (n - k)!
> ```

## A formula with less work

$`\binom{n}{k} \cdot (n - k)!`$ is just $`\frac{n!}{k!}`$. So you can take out $`n!`$:

```math
D_n = n! \cdot \left(1 - \frac{1}{1!} + \frac{1}{2!} - \frac{1}{3!} + \dots \pm \frac{1}{n!}\right)
```

What's in the bracket is the **share** of all orders:

| $`n`$ | $`D_n`$ | Share |
|---|---|---|
| 2 | 1 | 0.5 |
| 3 | 2 | 0.3333 |
| 4 | 9 | 0.375 |
| 5 | 44 | 0.3667 |
| 6 | 265 | 0.3681 |
| 7 | 1854 | 0.3679 |

After a few guests, nothing moves any more. With 7 guests or with 7 million, the chance that nobody gets the right hat is about 37%. If you know calculus, you've seen the bracket: it's the series for $`e^{-1} \approx 0.3679`$.

## Exactly some

In how many orders do **exactly 2** of 6 guests get their own hat? Choose the two lucky ones, and the other four must all be wrong:

```math
\binom{6}{2} \cdot D_4 = 15 \cdot 9 = 135
```

> [!PITFALL]
> "Not everybody gets their own hat" isn't the same as "nobody does". For 4 guests, the first one is true for $`24 - 1 = 23`$ orders, the second one for 9.

> [!TIP]
> `derange(4)` ([try it](/math#derange%284%29)) shows each step with its sign.

## Practice

1. $`D_2`$
2. Work out $`D_5`$ with the sum. The first part is 120.
3. 5 letters go into 5 envelopes without looking. In how many ways is **at least one** right?
4. In how many ways is **exactly one** of 5 letters right?
5. In how many ways are exactly 4 of 5 letters right?
6. 6 people each buy a present, and names are drawn. How many draws are there in which nobody draws themselves?
7. $`D_n = (n - 1) \cdot (D_{n-1} + D_{n-2})`$ is true from $`n = 2`$ on, with $`D_0 = 1`$ and $`D_1 = 0`$. Use it for $`D_7`$.
8. How many of the numbers from 1 to 1000 are divisible by none of 2, 3 and 5?
9. Is the chance that nobody gets the right hat larger with 10 guests or with 11?

:::solution Answers
1. $`1`$
2. $`44`$, because $`120 - 120 + 60 - 20 + 5 - 1 = 44`$.
3. $`76`$, because $`120 - 44 = 76`$.
4. $`45`$, because $`5 \cdot D_4 = 5 \cdot 9`$.
5. $`0`$. If four are right, the fifth one is right, too.
6. $`265`$, because $`D_6 = 265`$.
7. $`1854`$, because $`6 \cdot (265 + 44) = 1854`$.
8. $`266`$, because $`1000 - 500 - 333 - 200 + 166 + 100 + 66 - 33 = 266`$.
9. With 10. The last part of the bracket is $`+\frac{1}{10!}`$ for 10, and then $`\frac{1}{11!}`$ is taken away. But you'd never notice the difference.
:::

## Self-check

> [!CHECK]
> - What does each part of the sum put right?
> - Why is an order with $`m`$ right hats counted 0 times?
> - How do you count "exactly two are right"?

## Checkpoint

The same plus and minus helps you when no box may stay empty. That's [DM42](/tracks/discrete-math/dm42-no-box-stays-empty).
