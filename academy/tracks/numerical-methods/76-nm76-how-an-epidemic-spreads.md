---
title: "NM76: How an epidemic spreads"
group: "Unit 5: Simulating motion"
summary: Healthy, ill, recovered: three numbers tell the story of an epidemic.
---
## What you'll learn

- the most famous model of an epidemic
- what the number $`R`$ in the news means
- why fewer contacts make a wave flatter, and not only later

## Three groups

Split all people into three groups, as shares of everybody:

- $`s`$: healthy people who can still catch it
- $`c`$: people who are ill right now and infect others
- $`r`$: people who have recovered and are safe

Everybody goes the same way, from $`s`$ to $`c`$ to $`r`$. Two rules move them:

- An ill person meets and infects $`b`$ people per day, as long as everybody is healthy. If only a part $`s`$ is healthy, it's $`b \cdot s`$ people.
- Every day, a share $`g`$ of the ill people gets well. If an illness takes 10 days, that's $`g = 0.1`$.

```math
s' = -b s c
```

```math
c' = b s c - g c
```

```math
r' = g c
```

What leaves one group arrives in the next one. So $`s + c + r = 1`$ all the time, and you have your free check from [NM70](/tracks/numerical-methods/nm70-the-spring-that-wont-stop).

## The number that decides

Put $`c`$ in front: $`c' = c \cdot (b s - g)`$. The number of ill people grows as long as $`b s > g`$. At the start, nearly everybody is healthy, so what counts is

```math
R = \frac{b}{g}
```

That's how many people one ill person infects in all. With $`b = 0.4`$ and $`g = 0.1`$, $`R = 4`$. If $`R`$ is less than 1, the illness fades from the start.

When only $`\frac{1}{R}`$ of the people are still healthy, the wave turns. For $`R = 4`$, that's 25%. So if 75% are safe already, for example because of a vaccine, there's no wave at all. That's **herd immunity**.

## Two waves

Start with one ill person among 1,000, and $`g = 0.1`$:

```graph
alt: Two curves of how many people are ill, in percent, over 150 days. With 0.4 people infected per day, there's a high peak of 40 percent at day 27. With 0.2, there's a low and wide hill with 15 percent at day 68.
title: Ill people in percent, day by day
x: -4..156
y: -3..46
xstep: 30
ystep: 10
segment (0, 0.1) (7, 0.8071)
segment (7, 0.8071) (14, 5.977)
segment (14, 5.977) (21, 27.0335)
segment (21, 27.0335) (28, 40.1466)
segment (28, 40.1466) (35, 29.0829)
segment (35, 29.0829) (42, 17.0005)
segment (42, 17.0005) (49, 9.3215)
segment (49, 9.3215) (56, 4.9917)
segment (56, 4.9917) (63, 2.6459)
segment (63, 2.6459) (70, 1.3957)
segment (70, 1.3957) (77, 0.7345)
segment (77, 0.7345) (84, 0.386)
dashed segment (0, 0.1) (8, 0.2218)
dashed segment (8, 0.2218) (16, 0.4891)
dashed segment (16, 0.4891) (24, 1.0646)
dashed segment (24, 1.0646) (32, 2.2534)
dashed segment (32, 2.2534) (40, 4.506)
dashed segment (40, 4.506) (48, 8.1041)
dashed segment (48, 8.1041) (56, 12.3097)
dashed segment (56, 12.3097) (64, 15.083)
dashed segment (64, 15.083) (72, 14.957)
dashed segment (72, 14.957) (80, 12.5532)
dashed segment (80, 12.5532) (88, 9.4043)
dashed segment (88, 9.4043) (96, 6.5566)
dashed segment (96, 6.5566) (104, 4.3733)
dashed segment (104, 4.3733) (112, 2.8391)
dashed segment (112, 2.8391) (120, 1.8128)
dashed segment (120, 1.8128) (128, 1.1457)
dashed segment (128, 1.1457) (136, 0.7195)
dashed segment (136, 0.7195) (144, 0.4501)
dashed segment (144, 0.4501) (152, 0.2809)
text (52, 38) "0.4 per day"
text (100, 17) "0.2 per day"
```

| $`b`$ | $`R`$ | Peak | Day of the peak | Ill at some time |
|---|---|---|---|---|
| 0.4 | 4 | 40% | 27 | 98% |
| 0.2 | 2 | 15% | 68 | 80% |

With half as many contacts, the peak isn't half as high. It's far lower, and it comes much later. Hospitals only have so many beds, so this can save many lives.

At first, both waves look harmless. The number of ill people multiplies by the same factor each day, as in [CA80](/tracks/calculus/ca80-growing-like-itself). That's why an epidemic always seems to come out of nowhere.

> [!PITFALL]
> In this model, everybody meets everybody else equally often. Real people have families, schools and habits, and they get careful when many are ill. The model is good for understanding, and poor for predicting the exact day.

> [!TIP]
> `epidemic(0.4, 0.1, 0.001, 100)` ([try it](/math#epidemic%280.4%2C%200.1%2C%200.001%2C%20100%29)) shows the first wave. The numbers are $`b`$, $`g`$, the share of ill people at the start, and the days.

## Practice

1. $`b = 0.5`$ and $`g = 0.1`$. What's $`R`$?
2. Below which share of healthy people does this wave turn?
3. How many people must be safe so that no wave starts?
4. An illness takes 5 days. What's $`g`$?
5. $`b = 0.5`$, $`g = 0.1`$, $`s = 0.9`$ and $`c = 0.1`$. How fast does $`c`$ change?
6. What's $`c`$ after one of Euler's steps of a day?
7. What's $`s`$ then?
8. $`g = 0.1`$, and $`R`$ should be 0.8. What's $`b`$?
9. 30% are healthy, and 15% are ill. How many have recovered?

:::solution Answers
1. $`5`$. $`\frac{0.5}{0.1} = 5`$
2. 20%, because $`\frac{1}{5} = 0.2`$
3. 80%, all but the 20%.
4. $`0.2`$. $`\frac{1}{5} = 0.2`$
5. $`0.035`$ per day. $`0.5 \cdot 0.9 \cdot 0.1 - 0.1 \cdot 0.1 = 0.035`$
6. $`0.135`$. $`0.1 + 0.035 = 0.135`$
7. $`0.855`$. $`0.9 - 0.045 = 0.855`$
8. $`0.08`$. $`0.8 \cdot 0.1 = 0.08`$
9. 55%. The three groups are everybody.
:::

## Self-check

> [!CHECK]
> - What does $`R`$ say?
> - When does a wave turn?
> - How can you check the simulation for free?
