---
title: "ST21: At least once"
group: "Unit 2: Chance"
summary: Turn the question around: how likely is it that it never happens?
---
## What you'll learn

- how to find the chance that something happens at least once
- why rare things happen all the time
- how many tries you need

## The long way and the short way

You roll a die four times. How likely is **at least one** six?

You could add the chances of one, two, three and four sixes, and each of these can happen in several ways. Or you ask what the opposite is. The opposite of "at least one" is "none":

```math
P(\text{no six}) = \left(\frac{5}{6}\right)^4 = \frac{625}{1296} \approx 0.482
```

Everything else is at least one:

```math
P(\text{at least one six}) = 1 - \frac{625}{1296} = \frac{671}{1296} \approx 0.518
```

> **$`P(\text{at least once}) = 1 - P(\text{never}) = 1 - (1 - p)^n`$**

> [!PITFALL]
> $`4 \cdot \frac{1}{6} = \frac{2}{3}`$ is wrong. If you could add like that, seven rolls would give a six with a chance of more than 1. Four rolls can have two sixes, and adding counts those twice.

This is one of the questions that started it all. In 1654, the gambler Antoine Gombaud won with a bet on a six in four rolls, and lost with a bet on a double six in 24 rolls of two dice. He asked Blaise Pascal why. Pascal wrote to Pierre de Fermat, and their letters are the beginning of probability theory. For the second bet, it's $`1 - \left(\frac{35}{36}\right)^{24} \approx 0.491`$, just below a half.

## Rare things happen

A hard drive fails within a year with the chance 0.01. That sounds safe. A company has 300 of them:

```graph
alt: The chance that at least one of n drives fails, for n from 0 to 500. The curve climbs quickly and gets close to 1. A slider chooses the chance for a single drive.
title: At least one failure among x drives
x: 0..500
y: 0..1.1
xstep: 100
ystep: 0.2
slider p = 0.01 (0.002..0.03 step 0.002)
y = 1 - (1 - p)^x
point (300, 1 - (1 - p)^300)
text (345, 1 - (1 - p)^300 - 0.07) "300 drives"
show "chance of at least one failure" = 1 - (1 - p)^300
```

```math
1 - 0.99^{300} \approx 0.951
```

It's nearly certain that at least one fails. If you give a rare thing enough chances, it will happen. That's why people keep backups, and why somebody wins the lottery nearly every week, although it's never you.

## How many tries?

*How often do you have to roll for a chance of at least 90% to see a six?* The chance of no six has to go down to 0.1 or less:

```math
\left(\frac{5}{6}\right)^n \le 0.1
```

Take logarithms, as in [AT45](/tracks/algebra-2/at45-solve-for-the-exponent): $`n \ge \frac{\ln 0.1}{\ln \frac{5}{6}} \approx 12.6`$. So you need 13 rolls. If you'd rather not use logarithms, multiply by $`\frac{5}{6}`$ until you get there.

> [!TIP]
> [`atleastone(1/6, 4)`](/math#atleastone%281%2F6%2C%204%29) shows the three steps. Look out for the words "at least one" in a question. They nearly always mean: start with 1.

## Practice

1. You toss three coins. How likely is at least one head?
2. You roll two dice. How likely is at least one six?
3. A spinner shows red with the chance $`\frac{1}{3}`$. You spin four times. How likely is red at least once?
4. A player hits with the chance 0.1. He tries three times. How likely is at least one hit? Type a decimal.

A system has two alarms that don't influence each other. One works with the chance 0.9, the other one with 0.8.

5. How likely does at least one work?
6. They add a third alarm that works with the chance 0.92. How likely does at least one work now?

Think it through.

7. The chance to win is 10%. Do 10 tries give you a chance of 100%?
8. How often do you have to toss a coin for a chance of at least 90% to see heads?
9. The chance of at least one hit in two tries is $`\frac{3}{4}`$. What's the chance in a single try?

:::solution Answers
1. $`\frac{7}{8}`$
2. $`\frac{11}{36}`$
3. $`\frac{65}{81}`$
4. 0.271
5. 0.98
6. 0.9984
7. No
8. 4
9. $`\frac{1}{2}`$
:::

## Self-check

> [!CHECK]
> - What's the opposite of at least one?
> - Why can't you add the chances of all tries?
> - Why does somebody win the lottery nearly every week?

## Checkpoint

Until now, every try was like the one before. What if each try changes the next one? [ST22](/tracks/statistics/st22-without-putting-back).
