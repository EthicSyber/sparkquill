---
title: "ST93: Could the line be luck?"
group: "Unit 6: Connections"
summary: Five dots always lean somewhere.
---
## What you'll learn

- how to test a slope by shuffling
- how to test it with a formula
- how to put a net around a slope

## Practice makes perfect?

The five players had a slope of 0.6 and $`r = 0.77`$. That sounds good. But it's only five people! Even if practice did nothing at all, five dots would lean one way or the other.

You know how to ask this, from [ST64](/tracks/statistics/st64-could-it-be-luck) on. **The null hypothesis:** $`x`$ and $`y`$ have nothing to do with each other. The true slope is 0. How often does luck alone make a slope at least this steep?

## Shuffle

If the practice doesn't matter, the hits could just as well belong to any other player. So deal the five numbers of hits out again. There are $`5! = 120`$ orders. In 16 of them, $`r`$ is at least as far from 0 as 0.77:

```math
p = \frac{16}{120} \approx 0.13
```

That happens quite often. With five players, you can't tell practice from luck.

> **A slope can be luck, too. Shuffle the y values, and see how often you get one that's as steep.**

## With the formula

The slope is an estimate, like a mean. So it has a standard error. First the usual gap from [ST88](/tracks/statistics/st88-whats-left-over), $`s = 0.894`$. Then

```math
s_m = \frac{s}{\sqrt{\sum (x - \bar{x})^2}} = \frac{0.894}{\sqrt{10}} \approx 0.283
```

A slope is exact if the gaps are small, if you have a lot of dots, and if they're **far apart** in $`x`$. If you may choose the $`x`$ yourself, choose them wide.

And now it's the same as ever, distance divided by the standard error:

```math
t = \frac{0.6 - 0}{0.283} \approx 2.12
```

The t curve has $`n - 2 = 3`$ degrees of freedom here. The p-value is 0.12, close to what the shuffling says.

The ice cream stand has $`t = \frac{3.5}{0.223} \approx 15.7`$ with 6 degrees of freedom. The p-value is 0.000004. That's no luck.

## A net for the slope

For 95% and 6 degrees of freedom, you go 2.447 standard errors to each side:

```math
3.5 \pm 2.447 \cdot 0.223
```

So each degree brings between 2.96 and 4.04 ice creams more. That says a lot more than "significant".

For the players, the net goes from -0.3 to 1.5 hits per hour. 0 is inside. Practice may do nothing. But it may also bring one hit and a half per hour! The data just don't know yet. "Not significant" isn't "no connection".

```graph
alt: Five dots and their best line. Two dashed lines show the ends of the net for the slope: one falls a little, and the other one climbs steeply.
title: The true slope may be anywhere between the dashed lines
x: -0.4..6.4
y: -0.8..8
fit (1, 2) (2, 4) (3, 5) (4, 4) (5, 5)
scatter (1, 2) (2, 4) (3, 5) (4, 4) (5, 5)
dashed line (3, 4) (4, 3.7)
dashed line (3, 4) (4, 5.5)
text (5.75, 2.3) "-0.3"
text (4.7, 7.5) "1.5"
```

## With many dots, everything is significant

With 10,000 people, even $`r = 0.02`$ gives a small p-value. But it explains 0.04% of the spread. So look at both, as in [ST78](/tracks/statistics/st78-significant-or-important): is it luck, and is it large enough to matter?

> [!PITFALL]
> The test trusts that the dots don't depend on each other. If you measure the same person ten times, or the same stock every day, you've got far fewer real pairs than dots. Two things that both just grow over the years almost always look connected.

> [!TIP]
> `slopetest([1, 2, 3, 4, 5], [2, 4, 5, 4, 5])` ([try it](/math#slopetest%28%5B1%2C%202%2C%203%2C%204%2C%205%5D%2C%20%5B2%2C%204%2C%205%2C%204%2C%205%5D%29)) finds the p-value, and `slopeinterval([16, 18, 20, 22, 24, 26, 28, 30], [34, 38, 50, 49, 61, 65, 77, 82])` ([try it](/math#slopeinterval%28%5B16%2C%2018%2C%2020%2C%2022%2C%2024%2C%2026%2C%2028%2C%2030%5D%2C%20%5B34%2C%2038%2C%2050%2C%2049%2C%2061%2C%2065%2C%2077%2C%2082%5D%29)) the net.

## Practice

A slope is 2, and its standard error is 0.5. There are 20 pairs.

1. How many standard errors is it away from 0?
2. How many degrees of freedom are there?
3. The line for 5% is about 2.1 standard errors. Is the slope significant?

Work it out.

4. The usual gap is 4, and the sum of the squares in $`x`$ is 64. What's the standard error of the slope?
5. The net for a slope goes from -0.2 to 0.8. Is the slope significant at 5%?
6. In how many different orders can you put three $`y`$ values?
7. A slope is 3, its standard error 0.9, and the net goes 2 standard errors to each side. Where does it begin?

Think it through.

8. You may choose the $`x`$ values. Should they be close together or wide apart?
9. $`p = 0.3`$ for a slope. Have you proved that there's no connection?

:::solution Answers
1. 4
2. 18
3. Yes
4. 0.5
5. No
6. 6
7. 1.2
8. Wide
9. No
:::

## Self-check

> [!CHECK]
> - What does the null hypothesis say about the slope?
> - What three things make a slope more exact?
> - What does it mean if 0 is inside the net?

## Checkpoint

The slope is fine now. But the owner of the stand wants to know: how many will I sell **tomorrow**, and how sure is that? [ST94](/tracks/statistics/st94-how-sure-is-the-forecast).
