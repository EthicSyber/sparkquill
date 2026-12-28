---
title: "ST1: Count and compare"
group: "Unit 1: Data"
summary: How often each answer comes, and what share of the whole that is.
---
## What you'll learn

- how to make a frequency table
- how a share makes groups of different sizes comparable
- how to read a bar chart

## Make a table

25 students say how they get to school. Written one after the other, their answers are only noise. So count them:

| Way | How often | Share |
|---|---|---|
| bus | 12 | 48% |
| bike | 7 | 28% |
| walk | 4 | 16% |
| car | 2 | 8% |
| together | 25 | 100% |

How often an answer comes is its **frequency**. Divide it by the number of all answers, and you get its **relative frequency**, or **share**:

```math
\frac{12}{25} = 0.48 = 48\%
```

> **share = how often ÷ how many in all**

Two checks cost nothing. The frequencies add up to the number of answers, and the shares add up to 1, or 100%. Rounded shares may miss it by a little.

```graph
alt: A bar chart of four ways to school: bus 12, bike 7, walk 4 and car 2.
title: 25 ways to school
x: 0..5
y: -2..14
ystep: 2
bars 12, 7, 4, 2 "bus, bike, walk, car"
```

In a **bar chart**, the height of each bar is the frequency. The bars don't touch, because the groups have nothing to do with each other. You can put them in any order. From the most common to the least common is easy to read.

## Why shares?

In a small school, 45 of 150 students play an instrument. In a large one, it's 120 of 600. Where is music more popular?

The large school has more musicians, but it has more of everybody. Compare shares:

```math
\begin{aligned}
\frac{45}{150} &= 0.3 = 30\% \\
\frac{120}{600} &= 0.2 = 20\%
\end{aligned}
```

Music is more popular in the small school. Numbers of people answer the question "How many chairs do we need?". Shares answer the question "How common is it?".

## Share of what?

A percentage always has a whole behind it. Often a sentence hides which one it is.

*Of 200 people, 80 own a pet, and 48 of them own a cat.* So 24% of the people own a cat, because $`\frac{48}{200} = 0.24`$. But 60% of the pet owners do, because $`\frac{48}{80} = 0.6`$. Both are right, and they answer different questions.

> [!PITFALL]
> If a share goes up from 20% to 30%, it goes up by 10 **percentage points**. But it's 50% more than before, because $`\frac{10}{20} = 0.5`$. News reports like the version that sounds bigger.

> [!TIP]
> [`freq(3, 5, 3, 4, 5, 3)`](/math#freq%283%2C%205%2C%203%2C%204%2C%205%2C%203%29) counts a list of numbers for you and shows the shares.

## Practice

20 people name their favorite season: summer 9, spring 6, fall 4, winter 1.

1. What's the frequency of spring?
2. What share of the people chose summer, in percent?
3. What share chose winter, in percent?

Now compare.

4. In class A, 6 of 24 students are left-handed. In class B, it's 5 of 25. In which class are left-handed students more common?
5. 35% of 60 people said yes. How many is that?
6. A share goes up from 40% to 50%. By how many percentage points?
7. A share goes up from 40% to 50%. By how many percent does it grow?
8. The shares of four answers are 0.4, 0.25 and 0.2, and the last one is missing. What is it?
9. Of 300 visitors, 120 buy a ticket online, and 30 of those come late. What percentage of the online buyers come late?

:::solution Answers
1. 6
2. 45%
3. 5%
4. In class A: $`\frac{6}{24} = 25\%`$, and $`\frac{5}{25} = 20\%`$.
5. 21
6. 10
7. 25%, because $`\frac{10}{40} = 0.25`$.
8. 0.15
9. 25%, because $`\frac{30}{120} = 0.25`$.
:::

## Self-check

> [!CHECK]
> - When do you need the frequency, and when the share?
> - Which question do you ask whenever you read a percentage?
> - Why is it fine to change the order of the bars in a bar chart?

## Checkpoint

Categories are counted. With numbers, there's more to see, because they have an order and distances: [ST2](/tracks/statistics/st02-the-shape-of-a-list).
