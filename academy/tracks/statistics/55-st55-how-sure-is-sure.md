---
title: "ST55: How sure is sure?"
group: "Unit 4: Samples and estimates"
summary: A wider net catches more, and says less.
---
## What you'll learn

- how to choose a level of confidence
- what 95% really means, and what it doesn't
- why nobody offers 100%

## Pick your level

95% is a habit, and not a law. If you want to be surer, make the net wider. How far you go depends on the bell curve:

| Level | Left in each tail | Standard errors to each side |
|---|---|---|
| 80% | 10% | 1.282 |
| 90% | 5% | 1.645 |
| 95% | 2.5% | 1.96 |
| 99% | 0.5% | 2.576 |

To find such a number yourself, split what's left over into two tails. For 90%, there are 5% in each tail, so 95% of the area lies to the left of $`z`$. That's $`z \approx 1.645`$.

With the bottles from the last lesson, the standard error is 0.8 ml. So a 99% interval goes $`2.576 \cdot 0.8 \approx 2.06`$ ml to each side, instead of 1.57.

```graph
alt: Forty horizontal lines, each an interval around the mean of another random sample, and a vertical line at the truth. One slider changes how many standard errors the intervals go to each side. If they're short, many miss. If they're long, all of them catch the truth.
title: Forty nets of any width
x: 158..182
y: -2.6..41
slider z = 1.645 (0.5..3 step 0.005)
slider k = 2 (1..50)
nets 170, 2, z for 40 from k "Nets that caught the truth, of 40"
x = 170
```

Why not 100%? Because the net would have to be endless. "The mean is somewhere" is always true, and never useful. You always pay for being sure by being vague. Only more data gives you both.

## What the 95% belongs to

You caught an interval from 496.4 to 499.6. What does the 95% mean?

> **If you do this again and again, 95% of the intervals catch the truth. The 95% belong to the method, and not to this one interval.**

It's like a weather service that's right on 95 of 100 days. That's a good reason to trust it today. But today it either rains or it doesn't.

People get this wrong all the time, even in science. So here are four sentences about a 95% interval for the mean height of adults, from 168 to 172 cm:

| Sentence | Right? |
|---|---|
| 95% of all adults are between 168 and 172 cm tall. | No, that's about people, and not about the mean. |
| 95% of all samples have a mean between 168 and 172 cm. | No, the samples lie around the truth, and not around your interval. |
| The method that gave this interval catches the truth in 95% of all cases. | Yes. |
| Every value outside is impossible. | No, one net in 20 misses. |

## Many nets, some holes

If one interval holds with 95%, two independent ones **both** hold with $`0.95^2 = 0.9025`$. For ten, it's only $`0.95^{10} \approx 0.6`$. A report with 100 intervals has about 5 wrong ones, and nobody knows which.

> [!PITFALL]
> The level knows only about the luck of the draw. If the sample is biased, a 99% net is thrown carefully, and in the wrong lake.

> [!TIP]
> Write the level at the end: [`zinterval(498, 4, 25, 0.99)`](/math#zinterval%28498%2C%204%2C%2025%2C%200.99%29). And [`norminv(0.95)`](/math#norminv%280.95%29) finds the number for 90%.

## Practice

The mean of a sample is 50, and its standard error is 2. How large is the margin of error

1. for 90%?
2. for 95%?
3. for 99%?
4. Where does the 99% interval begin?

5. 200 labs each publish one 95% interval. About how many of them miss the truth?
6. How likely do three independent 95% intervals all catch the truth? Round to three decimals.
7. For an 80% interval, which area of the bell curve lies to the left of $`z`$?
8. The 95% interval for the mean time to work goes from 31 to 35 minutes. Do 95% of the people need between 31 and 35 minutes?
9. You make a 99% interval instead of a 95% interval from the same data. Does it get wider?

:::solution Answers
1. 3.29
2. 3.92
3. 5.152
4. 44.848
5. 10
6. 0.857
7. 0.9
8. No
9. Yes
:::

## Self-check

> [!CHECK]
> - What do you pay for a higher level?
> - What does the 95% belong to?
> - Why do ten 95% intervals rarely all hold?

## Checkpoint

Next come the numbers that you hear in the news every week. [ST56](/tracks/statistics/st56-shares-with-a-margin).
