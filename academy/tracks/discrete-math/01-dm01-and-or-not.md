---
title: "DM1: And, or, not"
group: "Unit 1: Logic and proofs"
summary: Three small words build long statements out of short ones, and a table shows every case.
---
## What you'll learn

- what "and" and "or" mean in math
- how to make a truth table for a long statement
- how many rows a table has

## Two at once

Let $`p`$ be "it's raining" and $`q`$ be "it's cold". Then you can say:

- $`p \land q`$: it's raining **and** it's cold.
- $`p \lor q`$: it's raining **or** it's cold.

There are four cases, so the table has four rows.

| $`p`$ | $`q`$ | $`p \land q`$ | $`p \lor q`$ |
|---|---|---|---|
| T | T | T | T |
| T | F | F | T |
| F | T | F | T |
| F | F | F | F |

"And" needs both. "Or" needs at least one.

Look at the first row again. If it's raining and cold, then "raining or cold" is **true**. In math, "or" never means "but not both". A cafe that offers "soup or salad" wants you to choose one. Math doesn't: "$`x < 5`$ or $`x > 2`$" is true for 3, even though both parts fit.

If you really mean one of the two but not both, that's called **exclusive or**, and there's a sign for it:

| $`p`$ | $`q`$ | $`p \oplus q`$ |
|---|---|---|
| T | T | F |
| T | F | T |
| F | T | T |
| F | F | F |

## Longer statements

When is $`\neg p \land (p \lor q)`$ true? Give every part a column of its own and work from the inside to the outside:

| $`p`$ | $`q`$ | $`\neg p`$ | $`p \lor q`$ | $`\neg p \land (p \lor q)`$ |
|---|---|---|---|---|
| T | T | F | T | F |
| T | F | F | T | F |
| F | T | T | T | T |
| F | F | T | F | F |

Only the third row is left: it isn't raining, but it's cold.

Without brackets, "not" comes first, then "and", then "or". It's like the minus sign, times and plus. So $`\neg p \lor q \land r`$ means $`(\neg p) \lor (q \land r)`$. If you're not sure, use brackets. They cost nothing.

## How many rows?

One letter has 2 cases. Each new letter can be true or false in all the cases that you already have, so it doubles the table:

| Letters | 1 | 2 | 3 | 4 | 10 |
|---|---|---|---|---|---|
| Rows | 2 | 4 | 8 | 16 | 1024 |

With $`n`$ letters, that's $`2^n`$ rows.

To miss no row, start with the last letter and change it in every row: T, F, T, F. The letter before it changes in every second row, the next one in every fourth row, and so on.

## Always and never

Some statements don't depend on the cases at all:

| $`p`$ | $`p \lor \neg p`$ | $`p \land \neg p`$ |
|---|---|---|
| T | T | F |
| F | T | F |

A statement that is true in every row is a **tautology**. "It's raining, or it isn't" is always true, and that's why it tells you nothing. A statement that is false in every row is a **contradiction**.

> [!PITFALL]
> $`\neg(p \land q)`$ and $`\neg p \land q`$ are different. In the second one, "not" belongs only to $`p`$.

> [!TIP]
> Type `truth(not p and (p or q))` ([try it](/math#truth%28not%20p%20and%20%28p%20or%20q%29%29)) to get the whole table, or only the statement itself: `p and q or r` ([try it](/math#p%20and%20q%20or%20r)).

## Practice

Let $`p`$ be true, $`q`$ be false and $`r`$ be true. True or false?

1. $`p \land q`$
2. $`q \lor r`$
3. $`\neg q \land r`$
4. $`\neg(p \lor q)`$
5. $`p \land q \lor r`$

And in general:

6. How many rows does a table with 5 letters have?
7. In how many of 8 rows is $`p \land q \land r`$ true?
8. In how many of 8 rows is $`p \lor q \lor r`$ true?
9. Is $`(p \lor q) \lor \neg p`$ a tautology?

:::solution Answers
1. False.
2. True.
3. True.
4. False. $`p \lor q`$ is true.
5. True, because $`r`$ alone is enough.
6. $`32`$
7. $`1`$
8. $`7`$. Only one row has no true letter.
9. Yes. $`p`$ or $`\neg p`$ is always true, and that's enough for "or".
:::

## Self-check

> [!CHECK]
> - What does "or" say about the case where both are true?
> - Why does one more letter double the table?
> - What's the difference between a tautology and a contradiction?

## Checkpoint

The most important word is still missing, and nearly every sentence in math has it: "if". See [DM2](/tracks/discrete-math/dm02-if-then).
