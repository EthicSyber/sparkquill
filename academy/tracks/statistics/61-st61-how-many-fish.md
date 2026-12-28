---
title: "ST61: How many fish?"
group: "Unit 4: Samples and estimates"
summary: Count what you can't see: fish in a lake, and tanks in a war.
---
## What you'll learn

- how to estimate the size of a population by marking
- how numbers on things give away how many there are
- what these guesses rely on

## Catch, mark, catch again

How many fish live in a lake? You can't count them, and you can't drain the lake. But you can do this:

1. Catch 100 fish, mark them, and put them back.
2. Wait until they've mixed with the others.
3. Catch again, say 80 fish. 16 of them are marked.

In the second catch, $`\frac{16}{80} = 0.2`$ are marked. If the lake is well stirred, about 0.2 of **all** fish are marked. You marked 100. So 100 is a fifth of all:

```math
N \approx \frac{100 \cdot 80}{16} = 500
```

> **Marked fish, times the second catch, divided by the marked ones in it.**

Of course, that's an estimate. The share 0.2 has the margin $`1.96 \cdot \sqrt{\frac{0.2 \cdot 0.8}{80}} \approx 0.088`$, so it's between 0.112 and 0.288. That means between $`\frac{100}{0.288} \approx 347`$ and $`\frac{100}{0.112} \approx 893`$ fish. For a better answer, catch more.

## What it relies on

- Nobody is born, dies or leaves between the two catches.
- The marks stay on, and don't change the fish.
- Marked and unmarked fish are equally easy to catch.

If a mark falls off, you see too few marked fish, and your guess gets **too large**. If fish learn to stay away from nets, it gets too large as well.

The same method counts whales, homeless people, and mistakes in a text. Two readers look for typos on their own. The first one finds 30, the second one 24, and 20 are on both lists. So there are about $`\frac{30 \cdot 24}{20} = 36`$ typos. Together they found $`30 + 24 - 20 = 34`$. About 2 are still hiding.

## The tanks

In the Second World War, the Allies wanted to know how many tanks Germany made. They had spies, who said about 1400 a month. And they had some destroyed tanks with **serial numbers** on the parts.

Suppose the numbers go 1, 2, 3 and so on, and you've seen 19, 40, 42 and 60. There must be at least 60. As you saw in [ST51](/tracks/statistics/st51-every-sample-is-different), the largest value is too small on average. But how much?

```graph
alt: A number line from 0 to 80 with dots at 19, 40, 42 and 60. An open question is how far the numbers go on after 60.
title: The numbers you've seen
number line: 0..80
dots 19, 40, 42, 60
```

Look at the gaps. 60 numbers were possible up to the largest one, and 4 of them were seen, so 56 weren't. They lie in 4 gaps: before 19, before 40, before 42 and before 60. That's 14 for each gap on average. There should be such a gap **above** 60, too:

```math
60 + \frac{60}{4} - 1 = 74
```

> **If $`m`$ is the largest of $`k`$ numbers, guess that there are this many:**

```math
m + \frac{m}{k} - 1
```

After the war, people could compare with the German files. These are tanks made in one month:

| Month | Spies | Statistics | Truth |
|---|---|---|---|
| June 1940 | 1000 | 169 | 122 |
| June 1941 | 1550 | 244 | 271 |
| August 1942 | 1550 | 327 | 342 |

A few numbers and a short formula beat all the spies.

> [!PITFALL]
> It also works against you. If your invoices or customer numbers count 1, 2, 3, anybody with two of them can guess how much you sell. That's a reason to use random numbers for them.

> [!TIP]
> [`recapture(100, 80, 16)`](/math#recapture%28100%2C%2080%2C%2016%29) counts the fish, and [`tanks(60, 4)`](/math#tanks%2860%2C%204%29) the tanks.

## Practice

How many are there?

1. You mark 50 birds. Later you catch 40, and 10 are marked.
2. You mark 120 fish. Later you catch 150, and 30 are marked.

Is the guess too large or too small?

3. Some marks fall off.
4. Marked fish liked the food, and swim into the net more easily.

You see some serial numbers. How many are there, about?

5. 5 numbers, and the largest one is 47.
6. 9 numbers, and the largest one is 90.
7. A single taxi, with the number 30.

8. You could also double the mean, and take away 1. What does that give for 19, 40, 42 and 60?
9. Two people look for mistakes in a program. One finds 12, the other one 10, and 8 are on both lists. How many are there in all, about?

:::solution Answers
1. 200
2. 600
3. Too large
4. Too small
5. 55.4
6. 99
7. 59
8. 79.5
9. 15
:::

## Self-check

> [!CHECK]
> - Why is the share of marked fish the same in the net and in the lake?
> - What happens if marks fall off?
> - Why do you add a gap to the largest number?

## Checkpoint

What if there's no formula at all? Then let the computer draw. [ST62](/tracks/statistics/st62-drawing-from-your-own-data).
