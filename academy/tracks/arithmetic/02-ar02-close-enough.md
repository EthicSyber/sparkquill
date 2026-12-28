---
title: "AR2: Close enough"
group: "Unit 1: Whole numbers"
summary: Round a number to a ten, a hundred or a thousand, and use that to guess an answer before you calculate it.
---
## What you'll learn

- how to round, and what to do in the middle
- why you should round only once
- how to estimate a sum, so that you notice mistakes

## Nobody needs the last digit

A city has 218,436 people. By the time you've read this, the number is wrong. Newspapers write "about 218,000", and that's not lazy. It's honest: they only say what they know.

To **round** means to move to the nearest number that ends in zeros. You choose how many.

*Round 3,472 to the nearest hundred.* It lies between two hundreds, 3,400 and 3,500:

```graph
alt: A number line from 3400 to 3500. The middle, 3450, is marked, and 3472 lies to the right of it.
number line: 3395..3505
xstep: 50
point (3400, 0) "3400"
point (3450, 0) "middle"
point (3500, 0) "3500"
point (3472, 0) "3472"
```

The middle is 3,450. 3,472 is beyond it, so it's closer to 3,500. We write $`3472 \approx 3500`$, "about equal".

> [!NOTE]
> **To round to a place, look only at the digit to its right.**
> - 0, 1, 2, 3 or 4: round down. The place stays as it is.
> - 5, 6, 7, 8 or 9: round up. The place gets one more.
>
> Everything to the right becomes 0.

Exactly in the middle, both ways are equally far. People agreed to go **up**, so 3,450 becomes 3,500.

| 3,472 to the nearest | Digit to look at | Rounded |
|---|---|---|
| ten | 2 | 3,470 |
| hundred | 7 | 3,500 |
| thousand | 4 | 3,000 |

## When it's a 9

*Round 1,962 to the nearest hundred.* The 6 says: up. But 9 hundreds plus one more are 10 hundreds, a full thousand. So it's 2,000. On the number line, that's no surprise at all: 1,962 is between 1,900 and 2,000.

> [!PITFALL]
> Round **once**, from the original number. 3,449 to the nearest hundred is 3,400. If you go to 3,450 first and round that again, you get 3,500, and that's wrong.

## Guess before you calculate

The best use for rounding is a quick check. Before you add, guess:

```math
389 + 214 \approx 400 + 200 = 600
```

The exact answer is 603. If your paper says 5,103 or 175, something went wrong, and you know it at once. That's an **estimate**. It costs three seconds, and it catches most of the big mistakes: a digit in the wrong column, a wrong key on the phone.

In the shop it's just as handy. Three things for 19, 32 and 48: about $`20 + 30 + 50 = 100`$. You know whether a hundred will do, more or less.

One warning: if every number is rounded **down**, the estimate is too small. Is 100 enough for 34, 34 and 34? The estimate says $`30 + 30 + 30 = 90`$. The till says 102. If you need to be sure, round up.

> [!TIP]
> `nearest(3472, 100)` ([try it](/math#nearest%283472%2C%20100%29)) rounds and shows the middle. The second number can be anything: `nearest(3472, 1000)` works, too.

## Practice

Round:

1. 86 to the nearest ten
2. 1,349 to the nearest hundred
3. 27,500 to the nearest thousand
4. 995 to the nearest ten
5. 40 to the nearest hundred

Think:

6. Estimate $`612 + 289`$ with hundreds.
7. What's the smallest whole number that becomes 80 if you round it to tens?
8. And the largest one?
9. A bus has 50 seats, and 119 people want to go. About 100 people, says Ben, so 2 buses. How many do you really need?

:::solution Answers
1. $`90`$, because of the 6.
2. $`1300`$. The digit to look at is the 4. The 9 doesn't matter.
3. $`28000`$. The digit is 5, exactly in the middle, so up.
4. $`1000`$. 995 is in the middle between 990 and 1,000.
5. $`0`$. It lies between 0 and 100, and it's closer to 0.
6. $`900`$, from $`600 + 300`$. The exact sum is 901.
7. $`75`$. It's in the middle and goes up.
8. $`84`$. 85 already goes to 90.
9. $`3`$. Two buses have only 100 seats, and 19 people would stay behind. Sometimes you have to round up, whatever the digit says.
:::

## Self-check

> [!CHECK]
> - Which digit do you look at when you round to thousands?
> - Why is it wrong to round twice?
> - When is an estimate more useful than the exact answer?

## Checkpoint

You can round and estimate. Now for the exact answers: [AR3](/tracks/arithmetic/ar03-make-a-ten) starts with adding, and with a trick that makes most of it easy.
