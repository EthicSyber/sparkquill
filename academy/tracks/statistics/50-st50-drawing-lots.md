---
title: "ST50: Drawing lots"
group: "Unit 4: Samples and estimates"
summary: Let chance choose, and nobody can choose wrongly.
---
## What you'll learn

- what a random sample is
- when it's better to draw from groups
- how to give each group its right weight

## The fairest way

If you pick people yourself, you'll favor somebody, even when you try hard not to. So give the job to somebody without opinions: chance.

> **In a simple random sample, every group of $`n`$ people has the same chance to be drawn.**

Write all names on a list, number them, and let a computer draw numbers. With 10 people, there are $`\binom{10}{3} = 120`$ samples of 3, and each has the chance $`\frac{1}{120}`$. Each person is in it with the chance $`\frac{3}{10}`$.

Chance doesn't promise that one sample is a perfect copy of the population. But it does two things. It isn't on anybody's side. And you can calculate how far it's off, because you know how chance behaves. That's the reason why the rest of this unit works at all.

## Every twentieth

Sometimes there's no list, but a line: visitors at a door, or lamps on a belt. Then take a random start between 1 and 20, and from there every twentieth. This is a **systematic** sample.

It's fine unless the line has a rhythm of its own. If you count cars every seventh day, you'll only ever see Sundays.

## Draw from each group

A school has 600 younger pupils and 400 older ones, and you suspect that they think differently. A simple random sample of 50 could have 38 younger ones by bad luck. So draw 30 from the younger ones and 20 from the older ones, just like in the school. That's a **stratified** sample. The groups are called strata, like layers of rock.

It's at least as exact as a simple random sample, and often much better, because one source of luck is gone.

And if you asked 25 of each? Say 40% of the younger ones say yes, and 70% of the older ones. The mean of the two would be 55%. But there are more younger pupils, so they must count more. That's the weighted mean from [ST6](/tracks/statistics/st06-some-count-more):

```math
0.6 \cdot 0.4 + 0.4 \cdot 0.7 = 0.52
```

> **If the groups in the sample aren't as large as in the population, weight each group by its true share.**

Every serious poll does this, because young people answer less often than old ones.

## Draw whole groups

You want to ask pupils from a whole country. With a simple random sample, you'd have to travel to 1000 schools for 1000 pupils. Instead, draw 20 schools, and ask everybody there, or a few classes. That's a **cluster** sample. It's cheap. But pupils of the same school are alike, so 1000 of them tell you less than 1000 from everywhere.

| Kind | How | Good when |
|---|---|---|
| Simple | draw from one list | you have a list |
| Systematic | every $`k`$-th, random start | things come in a line |
| Stratified | draw some from **each** group | groups differ |
| Cluster | draw **some groups**, take all in them | travel is expensive |

> [!PITFALL]
> Stratified and cluster sound alike, but they're opposites. Strata should be different from each other, and you take some of each. Clusters should each be a small copy of everything, and you take only a few of them.

> [!TIP]
> [`comb(10, 3)`](/math#comb%2810%2C%203%29) counts the samples, and `wmean([0.4, 0.7], [600, 400])` ([try it](/math#wmean%28%5B0.4%2C%200.7%5D%2C%20%5B600%2C%20400%5D%29)) weights two groups.

## Practice

You have a list of 2400 names, and you want a systematic sample of 80.

1. You take every how many-th name?
2. You start with number 7. What's the third number you take?

A district has 1200 people in the city and 800 in villages. You want a stratified sample of 100.

3. How many of them come from the city?
4. In your sample, 45 people from the city say yes, and 10 from the villages. What's the share of yes?
5. Somebody else asked 50 of each, and got 80% yes in the city and 30% in the villages. What's the right share for the district?

10 people are on a list, and you draw 3.

6. How many samples are there?
7. What's the chance that the first person on the list is in it?

Which kind of sample is it?

8. You draw 8 of 200 schools, and ask all pupils there.
9. You draw 20 pupils from each grade.

:::solution Answers
1. 30
2. 67
3. 60
4. 0.55
5. 0.6
6. 120
7. $`\frac{3}{10}`$
8. Cluster
9. Stratified
:::

## Self-check

> [!CHECK]
> - Why is chance better at choosing than you are?
> - When do you need weights?
> - What's the difference between a stratified sample and a cluster sample?

## Checkpoint

A random sample is fair, but it's still only one of many. What would the others have said? [ST51](/tracks/statistics/st51-every-sample-is-different).
