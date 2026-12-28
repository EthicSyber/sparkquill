---
title: "ST24: Turn it around"
group: "Unit 2: Chance"
summary: From the cause to the sign is easy. From the sign back to the cause takes one more step.
---
## What you'll learn

- how to get from $`P(B | A)`$ to $`P(A | B)`$
- why a positive test often is a false alarm
- how to update a chance when something new comes in

## A good test, and a surprise

1% of the people have a certain disease. There's a test for it. If you're ill, it's positive with the chance 90%. If you're healthy, it's still positive with the chance 5%, by mistake.

Your test is positive. How likely are you ill? Most people say 90%. Many doctors do, too. Let's count. Take 10000 people:

| | Positive | Negative | Together |
|---|---|---|---|
| ill | 90 | 10 | 100 |
| healthy | 495 | 9405 | 9900 |
| together | 585 | 9415 | 10000 |

585 people have a positive test, and only 90 of them are ill:

```math
P(\text{ill} | \text{positive}) = \frac{90}{585} = \frac{2}{13} \approx 0.154
```

Only about 15%. The test isn't bad. But there are so many healthy people that even a small share of them makes more alarms than all the ill people together.

> [!PITFALL]
> 90% is $`P(\text{positive} | \text{ill})`$. You wanted $`P(\text{ill} | \text{positive})`$. Forgetting how rare the disease is has a name: the **base rate fallacy**.

## The same with chances

There are two ways to a positive test: ill and found, or healthy and a false alarm. Multiply along each way, and ask which share the first one has:

```math
\frac{0.01 \cdot 0.9}{0.01 \cdot 0.9 + 0.99 \cdot 0.05} = \frac{0.009}{0.0585} \approx 0.154
```

> **Bayes' theorem:** $`P(A | B) = \frac{P(A) \cdot P(B | A)}{P(A) \cdot P(B | A) + P(\text{not } A) \cdot P(B | \text{not } A)}`$

It looks frightening, but it only says: **the way you want ÷ all the ways that lead there.** If you forget the formula, draw the table with 10000 people.

It's named after Thomas Bayes, a minister in England. A friend published it in 1763, two years after his death.

```graph
alt: The chance to be ill after a positive test, for every share of ill people from 0 to 1. A slider changes the share of false alarms. With a rare disease the curve starts near 0 and climbs steeply.
title: The rarer the disease, the less a positive test says
x: 0..1
y: 0..1.1
xstep: 0.2
ystep: 0.2
slider f = 0.05 (0.01..0.3 step 0.01)
slider p = 0.01 (0.01..0.99 step 0.01)
y = 0.9x/(0.9x + f*(1 - x))
point P = (p, 0.9p/(0.9p + f*(1 - p))) "you"
show "share of ill people" = p
show "chance to be ill after a positive test" = 0.9p/(0.9p + f*(1 - p))
```

## Learn from each sign

Before the test, your chance was 1%. After it, it's 15%. So the test did tell you something: the chance is 15 times as high. That's how to think of Bayes: **you start with what you believed, and each sign moves it.**

Now take a second test that doesn't depend on the first. Your new start is $`\frac{2}{13}`$:

```math
\frac{\frac{2}{13} \cdot 0.9}{\frac{2}{13} \cdot 0.9 + \frac{11}{13} \cdot 0.05} = \frac{36}{47} \approx 0.766
```

After two positive tests, it's 77%. That's why doctors test again before they do anything serious.

Spam filters work like that. Each word moves the chance a little, up or down. So do search teams that look for a lost ship: every empty place on the map makes the others more likely.

> [!TIP]
> [`bayes(0.01, 0.9, 0.05)`](/math#bayes%280.01%2C%200.9%2C%200.05%29) takes the chance before, the chance of the sign if it's true, and the chance of the sign if it isn't.

## Practice

2% of 1000 suitcases hold something forbidden. The scanner always finds it. For the other suitcases, it beeps with the chance $`\frac{4}{49}`$ by mistake.

1. How many of the 1000 suitcases hold something forbidden?
2. How many of the others make it beep?
3. It beeps. How likely is there something forbidden in the suitcase?

40% of all emails are spam. The word "prize" is in 20% of the spam, and in $`\frac{1}{15}`$ of the other emails.

4. An email has the word "prize". How likely is it spam?

Machine A makes 60% of all lamps, and machine B the rest. 2% of the lamps of each machine are broken.

5. A lamp is broken. How likely does it come from A?
6. Now A breaks 4% and B breaks 1%. A lamp is broken. How likely does it come from A?

You have two coins. One is fair, and the other has heads on both sides. You take one without looking.

7. You toss it once and get heads. How likely is it the coin with two heads?

Think it through.

8. A disease gets more common, and the test stays the same. Does the chance to be ill after a positive test go up or down?
9. A test finds 99% of all ill people. Is a positive result 99% certain?

:::solution Answers
1. 20
2. 80
3. $`\frac{1}{5}`$
4. $`\frac{2}{3}`$
5. $`\frac{3}{5}`$
6. $`\frac{6}{7}`$
7. $`\frac{2}{3}`$
8. It goes up
9. No
:::

## Self-check

> [!CHECK]
> - Why are most positive tests false alarms if a disease is rare?
> - What are the two ways to a positive test?
> - What does a second test start with?

## Checkpoint

You've divided ways by ways for a while now. When there are millions of ways, you need a better method to count them: [ST25](/tracks/statistics/st25-how-many-orders).
