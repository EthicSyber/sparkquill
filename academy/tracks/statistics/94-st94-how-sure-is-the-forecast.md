---
title: "ST94: How sure is the forecast?"
group: "Unit 6: Connections"
summary: The mean is easy to guess. A single day isn't.
---
## What you'll learn

- why a forecast needs its own net
- the difference between one day and the mean of all such days
- why the net gets wider toward the ends

## Tomorrow: 25 degrees

The line of the ice cream stand says $`3.5 \cdot 25 - 23.5 = 64`$. How exact is that? There are two reasons for a mistake:

1. **The day has a mind of its own.** Even if you knew the true line, a single day lies above or below it. The usual gap is $`s \approx 2.89`$.
2. **The line isn't sure either.** You've got only 8 days. With others, it would look a little different.

Both together, under one root:

```math
s \cdot \sqrt{1 + \frac{1}{n} + \frac{(x - \bar{x})^2}{\sum (x - \bar{x})^2}}
```

The **1** is for the day itself. The $`\frac{1}{n}`$ is for the height of the line. And the last part is for its slope: the further you go from the middle, the more a wrong slope hurts.

For 25 degrees:

```math
2.887 \cdot \sqrt{1 + \frac{1}{8} + \frac{2^2}{168}} \approx 3.09
```

Now the t curve with 6 degrees of freedom, 2.447 for 95%: $`2.447 \cdot 3.09 \approx 7.6`$. So tomorrow, they'll sell between 56 and 72 ice creams. If the owner makes 72, they'll almost never run out.

> **A net for one new value is called a prediction interval. It's wider than the net for the mean, because one single day also has its own luck.**

## One day, or all such days?

If you leave out the 1 under the root, you get the net for the **mean** of all days with 25 degrees. It goes from 61.3 to 66.7.

| Question | Net |
|---|---|
| How many will they sell tomorrow, at 25 degrees? | 56.4 to 71.6 |
| How many do they sell on average, at 25 degrees? | 61.3 to 66.7 |

With more and more data, the second net gets as narrow as you like. The first one doesn't: it never gets narrower than about $`2 s`$ to each side. You can know the **line** perfectly, and still not know the **day**.

```graph
alt: Eight dots, the best line, and two dashed curves around it: the net for one new day. They're nearest to the line in the middle, and go apart toward both ends.
title: The net for one new day
x: 4..42
y: -18..135
fit (16, 34) (18, 38) (20, 50) (22, 49) (24, 61) (26, 65) (28, 77) (30, 82)
dashed curve (t, 3.5t - 23.5 + 2.4469*2.88675*sqrt(1 + 1/8 + (t - 23)^2/168)) for t in 4..42
dashed curve (t, 3.5t - 23.5 - 2.4469*2.88675*sqrt(1 + 1/8 + (t - 23)^2/168)) for t in 4..42
scatter (16, 34) (18, 38) (20, 50) (22, 49) (24, 61) (26, 65) (28, 77) (30, 82)
slider k = 25 (6..40 step 1)
segment (k, 3.5k - 23.5 - 2.4469*2.88675*sqrt(1 + 1/8 + (k - 23)^2/168)) (k, 3.5k - 23.5 + 2.4469*2.88675*sqrt(1 + 1/8 + (k - 23)^2/168))
show "from" = 3.5k - 23.5 - 2.4469*2.88675*sqrt(1 + 1/8 + (k - 23)^2/168)
show "to" = 3.5k - 23.5 + 2.4469*2.88675*sqrt(1 + 1/8 + (k - 23)^2/168)
```

Move the slider to 40 degrees. The net gets wider, but not by much. And there's the trap: the formula only knows about luck. It doesn't know that at 40 degrees nobody wants to leave the house. **Outside of the data, even the net is a fairy tale** ([ST91](/tracks/statistics/st91-too-far-out)).

## What the net expects

- The connection really is a line. Look at the gaps.
- The gaps are about as large on the left as on the right.
- The gaps look more or less like a bell.

The last one matters more here than for a mean. The central limit theorem helps means and slopes, but a single day stays a single day.

> [!PITFALL]
> In newspapers, you often see a line with a narrow gray band around it. That's mostly the net for the **line**, not for single values. Lots of dots lie outside of it, and that's all right.

> [!TIP]
> `forecast([16, 18, 20, 22, 24, 26, 28, 30], [34, 38, 50, 49, 61, 65, 77, 82], 25)` ([try it](/math#forecast%28%5B16%2C%2018%2C%2020%2C%2022%2C%2024%2C%2026%2C%2028%2C%2030%5D%2C%20%5B34%2C%2038%2C%2050%2C%2049%2C%2061%2C%2065%2C%2077%2C%2082%5D%2C%2025%29)) shows every step, and both nets in the table.

## Practice

A line says 20 for tomorrow, and the prediction interval has a margin of 8.

1. What's the middle of the interval?
2. Where does it begin?
3. Where does it end?

For the same $`x`$, one net goes from 10 to 30 and the other one from 18 to 22.

4. Which one is the wide one for, one day or the mean?
5. Which one is the narrow one for, one day or the mean?

Work it out.

6. $`s = 4`$, $`n = 16`$, and $`x`$ is so far out that the last part under the root is $`\frac{1}{2}`$. Then the root is $`\sqrt{1.5625}`$. What's $`s`$ times the root?

Think it through.

7. Is the net the narrowest at the mean of $`x`$?
8. You collect a million days. Does the net for a single day shrink to nothing?
9. The net for 60 degrees goes from 165 to 208 ice creams. Should you trust it?

:::solution Answers
1. 20
2. 12
3. 28
4. Day
5. Mean
6. 5
7. Yes
8. No
9. No
:::

## Self-check

> [!CHECK]
> - What are the two reasons why a forecast is wrong?
> - Which net is wider, the one for a single value or the one for the mean?
> - Where is the net the narrowest?

## Checkpoint

You can describe, predict, and say how sure you are. One question is left, the biggest one: **why**? [ST95](/tracks/statistics/st95-connected-isnt-caused).
