---
title: "AR11: Share it out"
group: "Unit 1: Whole numbers"
summary: Dividing shares things equally or counts groups. It undoes multiplying, and sometimes something is left over.
---
## What you'll learn

- the two meanings of dividing
- how to divide with the times table
- what to do with the rest, and why nobody divides by 0

## Two questions again

- 12 cookies for 3 children. How many does **each one** get?
- 12 cookies, always 3 in a bag. How **many bags** do you fill?

```graph
alt: Twelve dots in three rows of four. A line around each row makes three groups of four.
x: -0.8..4.8
y: 0.2..3.8
grid: none
polygon (0.6, 2.65) (4.4, 2.65) (4.4, 3.35) (0.6, 3.35)
polygon (0.6, 1.65) (4.4, 1.65) (4.4, 2.35) (0.6, 2.35)
polygon (0.6, 0.65) (4.4, 0.65) (4.4, 1.35) (0.6, 1.35)
point (1, 3)
point (2, 3)
point (3, 3)
point (4, 3)
point (1, 2)
point (2, 2)
point (3, 2)
point (4, 2)
point (1, 1)
point (2, 1)
point (3, 1)
point (4, 1)
```

In the first question, you know the number of groups. In the second one, you know their size. The answer to both is $`12 \div 3 = 4`$, because a rectangle doesn't care which side you look at.

You'll see division written in three ways: $`12 \div 3`$, `12/3`, and as a **fraction** $`\frac{12}{3}`$. They all mean the same.

## Times, backwards

> [!NOTE]
> $`12 \div 3`$ asks: **3 times what is 12?** Dividing undoes multiplying, just as minus undoes plus.

So if you know $`6 \times 7 = 42`$, you also know $`42 \div 7 = 6`$ and $`42 \div 6 = 7`$. No new table to learn.

With round numbers, put the zeros aside in pairs: $`3500 \div 70`$ is the same as $`350 \div 7 = 50`$. Taking a zero away from both numbers makes the groups ten times smaller and the heap ten times smaller, so their number stays the same.

And you may split the number that you divide: $`96 \div 4 = 80 \div 4 + 16 \div 4 = 20 + 4 = 24`$. Choose parts that are easy.

## When it doesn't work out

14 cookies for 4 children. Each one gets 3, and 2 are left. Such a leftover is the **rest**, or the remainder:

```math
14 = 4 \times 3 + 2
```

The rest is always **smaller than the number you divide by**. If 5 were left, each child could have one more.

What you do with the rest depends on the question:

- 14 people, 4 per car: you need **4** cars. The last 2 want to come, too.
- 14 eggs, 4 per cake: you can bake **3** cakes. The rest stays in the fridge.
- 14 euros for 4 people: share the rest as well. Each one gets 3 euros and 50 cents.

> [!PITFALL]
> In a division, you may **not** swap the numbers. $`12 \div 3 = 4`$, but 3 cookies for 12 children are only a quarter of a cookie each.

## Zero

- $`0 \div 5 = 0`$. No cookies for 5 children: each one gets nothing.
- $`5 \div 0`$ **doesn't exist**. It would ask: 0 times what is 5? But 0 times anything is 0. No number fits.

A calculator shows an error for it, and it's right. It isn't "too hard", and the answer isn't 0. The question itself makes no sense.

> [!TIP]
> `longdiv(14, 4)` ([try it](/math#longdiv%2814%2C%204%29)) divides with the rest, and `56/7` ([try it](/math#56%2F7)) gives the plain answer.

## Practice

1. $`72 \div 8`$
2. $`63 \div 9`$
3. $`2400 \div 60`$
4. $`84 \div 4`$
5. $`0 \div 7`$
6. What's the rest of $`38 \div 5`$?
7. 50 people cross a river. A boat takes 8 of them. How many trips does it need?
8. A ribbon is 50 cm long. How many pieces of 8 cm can you cut from it?
9. A number divided by 6 is 7, and the rest is 3. Which number is it?

:::solution Answers
1. $`9`$, because $`8 \times 9 = 72`$.
2. $`7`$
3. $`40`$, the same as $`240 \div 6`$.
4. $`21`$: $`80 \div 4 + 4 \div 4`$
5. $`0`$
6. $`3`$. 5 times 7 is 35.
7. $`7`$. Six trips take only 48 people.
8. $`6`$. That's 48 cm, and 2 cm are left. The same numbers as before, but another answer.
9. $`45`$: $`6 \times 7 + 3`$
:::

## Self-check

> [!CHECK]
> - What are the two questions that $`20 \div 5`$ can answer?
> - Why must the rest be smaller than the number you divide by?
> - What's wrong with $`8 \div 0 = 0`$?

## Checkpoint

The times table takes you as far as 100. For longer numbers, you share out one place at a time: [AR12](/tracks/arithmetic/ar12-digit-by-digit).
