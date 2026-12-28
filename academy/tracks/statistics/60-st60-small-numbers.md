---
title: "ST60: Small numbers"
group: "Unit 4: Samples and estimates"
summary: Nothing happened in 20 tries. Is it safe?
---
## What you'll learn

- why the usual formula fails for small numbers
- what "it never happened" tells you
- how to compare 2 of 2 stars with 480 of 500

## Zero of twenty

A new glue holds in all 20 tests. How often will it fail? The formula from [ST56](/tracks/statistics/st56-shares-with-a-margin) says: $`0 \pm 0`$. It's absolutely sure that the glue never fails. After 20 tests!

That's nonsense, of course. The formula puts $`\hat{p} = 0`$ into the standard error, and so it thinks that there's no luck at all.

## The rule of three

Ask the other way around. Which chance to fail would make "20 times good" a big surprise? If the glue fails with the chance $`p`$, all 20 hold with the chance $`(1 - p)^{20}`$. That's just 5% when

```math
(1 - p)^{20} = 0.05 \quad \text{so} \quad p = 1 - 0.05^{1/20} \approx 0.139
```

So with 95%, the chance to fail is at most 14%. There's a short way to nearly the same number:

> **If something never happened in n tries, its chance is at most about 3 divided by n, with 95% confidence.**

Here that's $`\frac{3}{20} = 0.15`$. It works because $`\ln 0.05 \approx -3`$. A medicine that hurt none of 300 people can still hurt 1 in 100. That's why studies need so many people, and why some side effects show up only when millions take it.

## Add two and two

For small numbers that aren't zero, there's a neat trick:

> **Act as if there had been two more hits and two more misses.**

9 of 10 customers are happy. The plain share is 0.9, and the plain net goes from 0.71 to 1.09. More than everybody! With the trick, it's 11 of 14:

```math
\frac{9 + 2}{10 + 4} \approx 0.786
```

It pulls the share towards one half. With few people, it pulls hard. With 1000, you don't notice it. That's how doubt should work.

The exact version of the idea comes from Edwin Wilson, in 1927. **Wilson's interval** for 9 of 10 goes from 0.596 to 0.982. It never leaves the range from 0 to 1, and it works for 0 hits, too: for 0 of 20, it goes from 0 to 0.161.

```graph
alt: Two bars on a number line from 0 to 1. The upper one is the plain interval and the lower one Wilson's interval. Sliders change the hits and the number of people. For few people and shares near 0 or 1, the plain interval leaves the range from 0 to 1, and Wilson's never does.
title: The plain net, and the one of Wilson
x: -2.8..12.8
y: -1.4..4.4
grid: none
slider n = 10 (5..100 step 5)
slider p = 0.9 (0..1 step 0.1)
segment (0, 0) (10, 0)
dashed segment (0, -0.3) (0, 4)
dashed segment (10, -0.3) (10, 4)
text (0, -0.8) "0"
text (10, -0.8) "1"
text (5, 3.6) "plain"
text (5, 1.8) "Wilson"
segment (10p - 19.6*sqrt(p*(1 - p)/n), 3) (10p + 19.6*sqrt(p*(1 - p)/n), 3)
segment (10*(p + 1.92/n - 1.96*sqrt(p*(1 - p)/n + 0.96/n^2))/(1 + 3.84/n), 1.2) (10*(p + 1.92/n + 1.96*sqrt(p*(1 - p)/n + 0.96/n^2))/(1 + 3.84/n), 1.2)
```

## Which shop is better?

Shop A has 2 ratings, and both are good: 100%. Shop B has 500 ratings, and 480 are good: 96%. Nobody would choose A. But a simple list sorted by share puts it on top.

Sort by the **lower end** of Wilson's interval instead. For A it's 0.34, and for B 0.94. Now B wins, as it should. Many websites sort comments like that.

> [!PITFALL]
> Never print a share without the number of people. "Half of all patients got well" can be 1 of 2.

> [!TIP]
> [`wilson(9, 10)`](/math#wilson%289%2C%2010%29) and [`wilson(0, 20)`](/math#wilson%280%2C%2020%29) show the steps. In the rule of three, only the largest chance counts: [`1 - 0.05^(1/20)`](/math#1%20-%200.05%5E%281%2F20%29).

## Practice

Use the rule of three. How large can the chance be, with 95% confidence, if something never happened in

1. 60 tries?
2. 300 tries?
3. 1500 tries?

4. What margin of error does the plain formula give for 0 of 20?

Add two hits and two misses. What's the share for

5. 3 of 5?
6. 0 of 20?
7. 5 of 12?

8. You want to show that a fault has a chance of at most 1%. How many tests without a fault do you need, by the rule of three?
9. Shop A has 3 good ratings of 3. Shop B has 190 good ones of 200. Which one is first if you sort by the lower end of Wilson's interval?

:::solution Answers
1. 0.05
2. 0.01
3. 0.002
4. 0
5. $`\frac{5}{9}`$
6. $`\frac{1}{12}`$
7. $`\frac{7}{16}`$
8. 300
9. B
:::

## Self-check

> [!CHECK]
> - Why does the plain formula fail for 0 of 20?
> - What does the rule of three say?
> - How do you sort shops by their ratings?

## Checkpoint

Estimating a share is one thing. Can a sample also tell you how many there are? [ST61](/tracks/statistics/st61-how-many-fish).
