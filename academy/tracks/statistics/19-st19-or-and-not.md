---
title: "ST19: Or, and, not"
group: "Unit 2: Chance"
summary: Put two events together without counting anything twice.
---
## What you'll learn

- how to find the chance that something doesn't happen
- how to find the chance of one thing or another
- how to use a diagram with two circles

## Not

If the chance of rain is 30%, the chance of no rain is 70%. Something happens or it doesn't, and both together are certain:

> **$`P(\text{not } A) = 1 - P(A)`$**

*How likely is it that two dice don't show the same number?* The same number has the chance $`\frac{1}{6}`$, so it's $`1 - \frac{1}{6} = \frac{5}{6}`$. That's a lot faster than counting 30 fields.

Often "not" is much easier than the thing itself. Keep it in mind. It will save you a lot of work.

## Two circles

In a class of 28, 17 play soccer and 13 play chess. 5 of them do both. Draw a circle for each group. The 5 belong to both, so they go where the circles overlap. Then fill up the rest: $`17 - 5 = 12`$ play only soccer, and $`13 - 5 = 8`$ play only chess. That makes 25, so 3 play neither.

```graph
alt: Two overlapping circles, soccer and chess. 12 are only in soccer, 5 in both, 8 only in chess, and 3 are outside.
title: 28 students
grid: none
size: equal
x: -5.2..5.2
y: -2.9..3.1
segment (-5, -2.7) (5, -2.7)
segment (5, -2.7) (5, 2.9)
segment (5, 2.9) (-5, 2.9)
segment (-5, 2.9) (-5, -2.7)
circle (-1.3, 0) 2.1
circle (1.3, 0) 2.1
text (-2.6, 2.35) "soccer"
text (2.6, 2.35) "chess"
text (-2.1, 0) "12"
text (0, 0) "5"
text (2.1, 0) "8"
text (4.3, -2.2) "3"
```

This is called a **Venn diagram**. You choose one student. Now everything can be read off:

| Event | Students | Chance |
|---|---|---|
| soccer **and** chess | 5 | $`\frac{5}{28}`$ |
| soccer **or** chess | 25 | $`\frac{25}{28}`$ |
| only soccer | 12 | $`\frac{12}{28}`$ |
| neither | 3 | $`\frac{3}{28}`$ |

In mathematics, **or** means at least one of the two. Those who do both are included.

## The rule for or

You don't always have a picture. If you add 17 and 13, you get 30, more than there are students. The 5 who do both were counted twice. Take them away once:

```math
17 + 13 - 5 = 25
```

The same works with chances:

> **$`P(A \text{ or } B) = P(A) + P(B) - P(A \text{ and } B)`$**

*You draw a card. How likely is a heart or a king?* There are 13 hearts and 4 kings, and the king of hearts is both:

```math
\frac{13}{52} + \frac{4}{52} - \frac{1}{52} = \frac{16}{52} = \frac{4}{13}
```

## When both can't happen

A single roll can't be a 2 and a 5. Events that can't happen together are called **mutually exclusive**. Then there's nothing to take away, and you simply add: $`\frac{1}{6} + \frac{1}{6} = \frac{1}{3}`$.

> [!PITFALL]
> Before you add two chances, ask whether both can happen at once. If a result gets larger than 1, you've counted something twice.

> [!TIP]
> [`either(1/4, 1/13, 1/52)`](/math#either%281%2F4%2C%201%2F13%2C%201%2F52%29) does the heart or king with every step. The third number is the chance of both.

## Practice

1. The chance to win is $`\frac{1}{4}`$. How likely is it not to win?
2. A machine works with the chance 0.12 of a fault. How likely is no fault? Type a decimal.
3. You roll two dice. How likely is it that the sum isn't 7?

40 people were asked. 18 have a dog, 12 have a cat, and 5 have both.

4. How many have a dog or a cat?
5. How many have only a dog?
6. How many have neither?
7. You choose one of the 40. How likely is it that they have both?

Two more.

8. You draw a card. How likely is a red card or an ace?
9. $`P(A) = 0.5`$, $`P(B) = 0.4`$ and $`P(A \text{ or } B) = 0.7`$. What's $`P(A \text{ and } B)`$?

:::solution Answers
1. $`\frac{3}{4}`$
2. 0.88
3. $`\frac{5}{6}`$
4. 25
5. 13
6. 15
7. $`\frac{1}{8}`$
8. $`\frac{7}{13}`$
9. 0.2
:::

## Self-check

> [!CHECK]
> - What is the chance of an event and the chance of its opposite together?
> - Why do you take something away in the rule for or?
> - When can you just add?

## Checkpoint

Or is settled. For **and**, you need a new idea, because one thing may depend on the other: [ST20](/tracks/statistics/st20-one-after-the-other).
