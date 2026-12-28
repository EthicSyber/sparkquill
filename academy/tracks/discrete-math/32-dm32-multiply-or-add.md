---
title: "DM32: Multiply or add"
group: "Unit 3: Counting"
summary: Two rules do most of the counting, and one small word tells you which one to use.
---
## What you'll learn

- when to multiply and when to add
- how to count codes, menus and ways
- how to split a hard question into easy cases

## Count without counting

In this unit, you count things that you'd never want to write down one by one: passwords, seating plans, ways through a city. The trick is always the same. Find a way to **build** each thing, step by step, and count the choices at each step.

## And: multiply

A menu has 3 starters, 4 main dishes and 2 desserts. How many different meals can you put together?

A meal is a starter **and** a main dish **and** a dessert. In [DM21](/tracks/discrete-math/dm21-in-this-order), that was a product of sets, and its size is the product of the sizes:

```math
3 \cdot 4 \cdot 2 = 24
```

> [!NOTE]
> **Product rule:** if a thing is built in steps, and the number of choices at each step doesn't depend on what you chose before, multiply the numbers.

The choices themselves may depend on what came before. Only their **number** has to stay the same. How many two-digit numbers have two different digits? The first digit is 1 to 9, so there are 9 choices. The second one is any digit but the first: again 9 choices, always other ones. So there are $`9 \cdot 9 = 81`$.

## Or: add

You get one thing for free: a starter **or** a dessert. That's $`3 + 2 = 5`$ possible gifts.

> [!NOTE]
> **Sum rule:** if a thing is of one kind **or** another, and never both, add the numbers.

"Never both" is important. If something can be of both kinds, you count it twice, and then you need the rule from [DM20](/tracks/discrete-math/dm20-dont-count-twice).

## Both together

A password has 2 or 3 characters, each one a letter from a to z or a digit. How many are there?

Work from the inside out. For one place, there are $`26 + 10 = 36`$ choices. With 2 places, that's $`36^2 = 1296`$ passwords, and with 3 places $`36^3 = 46656`$. A password has 2 **or** 3 characters, so add:

```math
1296 + 46656 = 47952
```

One more character multiplies the number by 36. That's why a long password is better than a strange one.

## When the number depends on it

How many two-digit numbers have a second digit that's smaller than the first?

Now the product rule fails. After a 1, there's one choice, and after a 9, there are nine. So go **case by case**, as in [DM12](/tracks/discrete-math/dm12-case-by-case), and add:

```math
1 + 2 + 3 + 4 + 5 + 6 + 7 + 8 + 9 = 45
```

You can often save yourself the cases if you change the order of the steps. How many even two-digit numbers have two different digits? If you start in front, the choices behind depend on whether the first digit is even. Start with the hardest place instead, the last one:

- It's 0: then there are 9 choices in front.
- It's 2, 4, 6 or 8: then there are 8 choices in front, because 0 and the last digit are out. That's $`4 \cdot 8 = 32`$.

Together, that's $`9 + 32 = 41`$.

> [!PITFALL]
> Before you multiply, ask: does **each** choice in the first step leave the same number of choices in the next one? If it doesn't, you need cases.

> [!TIP]
> You can check a small count with a set. `size(pairs({1, 2, 3}, {a, b, c, d}))` counts pairs, and `size(relate(x > y, x, y, {0, 1, 2, 3, 4, 5, 6, 7, 8, 9}))` ([try it](/math#size%28relate%28x%20%3E%20y%2C%20x%2C%20y%2C%20%7B0%2C%201%2C%202%2C%203%2C%204%2C%205%2C%206%2C%207%2C%208%2C%209%7D%29%29)) counts the numbers with a smaller second digit.

## Practice

1. You have 6 shirts and 4 pairs of trousers. How many outfits are there?
2. A library has 12 novels and 7 comics. You may take one book. How many choices do you have?
3. You may take one novel **and** one comic. How many choices now?
4. How many license plates have 2 letters followed by 3 digits?
5. How many numbers with three digits are there, if 0 can't be the first one?
6. How many of them have only odd digits?
7. There are 3 roads from Ash to Birch and 5 roads from Birch to Cedar. There are also 2 roads straight from Ash to Cedar. In how many ways can you get from Ash to Cedar?
8. How many rows of 0 and 1 have a length of 4, 5 or 6?
9. How many odd two-digit numbers have two different digits?

:::solution Answers
1. $`24`$
2. $`19`$
3. $`84`$
4. $`676000`$, because $`26^2 \cdot 10^3 = 676000`$.
5. $`900`$, because $`9 \cdot 10 \cdot 10 = 900`$.
6. $`125`$, because $`5^3 = 125`$.
7. $`17`$, because $`3 \cdot 5 + 2 = 17`$.
8. $`112`$, because $`16 + 32 + 64 = 112`$.
9. $`40`$. There are 5 choices for the last digit, and then 8 for the first one.
:::

## Self-check

> [!CHECK]
> - Which word belongs to multiplying, and which one to adding?
> - When does the product rule fail?
> - Why is it good to start with the hardest place?

## Checkpoint

Sometimes it's hard to count what you want, but easy to count what you don't want. [DM33](/tracks/discrete-math/dm33-count-the-rest) uses that.
