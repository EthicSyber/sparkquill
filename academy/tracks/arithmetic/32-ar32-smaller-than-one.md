---
title: "AR32: Smaller than one"
group: "Unit 3: Decimals"
summary: The places go on to the right of the ones: tenths, hundredths, thousandths.
---
## What you'll learn

- what the digits after the point are worth
- how to read a decimal aloud
- why 0.05 isn't 0.5

## The other side of the ones

In [AR0](/tracks/arithmetic/ar00-ten-digits-are-enough), each place was worth ten times as much as the one to its right. Read that from left to right, and each place is worth **a tenth** of the one before: 100, 10, 1. Why stop there?

A tenth of 1 is $`\frac{1}{10}`$. A tenth of that is $`\frac{1}{100}`$. These places come after the ones, and a **point** shows where the whole ones end.

| 100 | 10 | 1 | . | 0.1 | 0.01 | 0.001 |
|---|---|---|---|---|---|---|
| hundreds | tens | ones | point | tenths | hundredths | thousandths |
| | 2 | 4 | . | 3 | 7 | 5 |

That's 24.375, a **decimal**. Taken apart, it's

```math
24.375 = 20 + 4 + 0.3 + 0.07 + 0.005
```

> [!NOTE]
> The point stands right after the ones. The first place after it is worth $`\frac{1}{10}`$, the second one $`\frac{1}{100}`$, the third one $`\frac{1}{1000}`$.

You've used this for years. 2.75 euros are 2 euros, 7 dimes of 10 cents, and 5 cents. A cent is a hundredth of a euro.

In many countries, people write a comma instead of the point: 24,375. If you read a price tag from abroad, look twice.

## Read it aloud

Before the point, read the number as always. After it, say **one digit after the other**: 24.375 is "twenty-four point three seven five".

There's a second way, and it tells you more: 0.7 is "seven tenths", and 0.07 is "seven hundredths". The last digit gives the name.

> [!PITFALL]
> "Zero point thirteen" makes 0.13 sound larger than 0.9. Say "zero point one three", and nobody gets the wrong idea.

## Zero holds the place

0.5 is five tenths, half of a whole. 0.05 is five hundredths, only a tenth of that. The 0 after the point says: *no tenths here.* It pushes the 5 one place to the right, and that makes it smaller.

```graph
alt: A number line from 0 to 1. A short jump leads from 0 to 0.05, and a long one from 0 to 0.5.
number line: 0..1
y: -0.9..1.2999999999999998
xstep: 0.1
curve (0.25 + 0.25cos(t), 0.6sin(t)) for t in 0..pi
text (0.25, 0.9) "0.5"
curve (0.025 + 0.025cos(t), 0.25sin(t)) for t in 0..pi
text (0.05, 0.45) "0.05"
point (0.05, 0)
point (0, 0)
point (0.5, 0)
```

> [!TIP]
> `places(24.375)` ([try it](/math#places%2824.375%29)) shows what each digit is worth, and `words(0.05)` ([try it](/math#words%280.05%29)) reads a decimal for you.

## Practice

1. What's the 6 worth in 3.68?
2. What's the 9 worth in 12.049?
3. $`50 + 2 + 0.4 + 0.03`$ is the expanded form of which number?
4. Write "seven point zero two" with digits.
5. Write "nine hundredths" as a decimal.
6. Write 3 euros and 8 cents with a point.
7. How many tenths are there in 2?
8. In 0.44, how many times as much as the second 4 is the first 4 worth?
9. Which digit is in the thousandths place of 5.1234? Write what it's worth.

:::solution Answers
1. $`0.6`$. It's in the tenths place.
2. $`0.009`$. Tenths 0, hundredths 4, thousandths 9.
3. $`52.43`$
4. $`7.02`$
5. $`0.09`$. The hundredths are the second place after the point.
6. $`3.08`$. 8 cents are 8 hundredths, and there are no tenths.
7. $`20`$. Each whole one has 10 of them.
8. $`10`$. It's $`0.4`$ against $`0.04`$.
9. $`0.003`$. It's the 3, the third digit after the point.
:::

## Self-check

> [!CHECK]
> - What is the second place after the point worth?
> - Why is 0.05 less than 0.5?
> - How do you read 6.104 aloud?

## Checkpoint

You can read decimals. But are 0.5 and 0.50 the same? In [AR33](/tracks/arithmetic/ar33-zeros-that-count), you find out which zeros count.
