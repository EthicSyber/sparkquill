---
title: "ST20: One after the other"
group: "Unit 2: Chance"
summary: If one thing doesn't influence the other, multiply.
---
## What you'll learn

- why you multiply for "and"
- what independent means
- how to use a tree

## A fraction of a fraction

You toss a coin and roll a die. How likely are heads **and** a six? Think of 1200 people who try it. About half of them get heads, so 600. Of these 600, a sixth roll a six, so 100. That's

```math
\frac{100}{1200} = \frac{1}{12} = \frac{1}{2} \cdot \frac{1}{6}
```

"Of" means times. A sixth of a half is a twelfth.

> **If two events don't influence each other: $`P(A \text{ and } B) = P(A) \cdot P(B)`$**

Events like that are called **independent**. What the coin does tells you nothing about the die. That's what luck without a memory means, too: rolls of a die are independent of each other.

*How likely are three sixes in a row?* $`\left(\frac{1}{6}\right)^3 = \frac{1}{216}`$.

## Along the branches

A basketball player hits a free throw with the chance 0.8. She throws twice. Draw a tree, and write the chance on each branch:

```graph
alt: A tree for two free throws. Each throw is a hit with 0.8 or a miss with 0.2.
title: Two free throws
grid: none
x: -0.4..7.6
y: -1.97..1.97
segment (0, 0) (2.2, 0.95)
segment (3.3, 0.95) (5.5, 1.425)
segment (3.3, 0.95) (5.5, 0.475)
segment (0, 0) (2.2, -0.95)
segment (3.3, -0.95) (5.5, -0.475)
segment (3.3, -0.95) (5.5, -1.425)
text (1.1, 0.715) "0.8"
text (2.75, 0.95) "hit"
text (4.4, 1.407) "0.8"
text (6.3, 1.425) "hit"
text (4.4, 0.492) "0.2"
text (6.3, 0.475) "miss"
text (1.1, -0.715) "0.2"
text (2.75, -0.95) "miss"
text (4.4, -0.492) "0.8"
text (6.3, -0.475) "hit"
text (4.4, -1.407) "0.2"
text (6.3, -1.425) "miss"
```

> **Along the branches, multiply. For several ways, add.**

| Way | Chance |
|---|---|
| hit, hit | $`0.8 \cdot 0.8 = 0.64`$ |
| hit, miss | $`0.8 \cdot 0.2 = 0.16`$ |
| miss, hit | $`0.2 \cdot 0.8 = 0.16`$ |
| miss, miss | $`0.2 \cdot 0.2 = 0.04`$ |

Exactly one hit happens in two ways, so its chance is $`0.16 + 0.16 = 0.32`$. All four ways together make 1, because one of them has to happen. That's a good check for every tree.

## Independent, or not?

Two events are independent if knowing one doesn't change the chance of the other. Dice, coins and separate machines are good examples. Often it's not so clear:

- Rain today and rain tomorrow: **not** independent. Bad weather tends to stay.
- Two pages of the same book with a typing mistake: maybe not, if the writer was tired that day.
- Two engines of a plane: **not**, if both use the same dirty fuel.

> [!PITFALL]
> In 1999, a mother in England was found guilty after an expert said that two deaths in the same family had a chance of 1 in 73 million. They had squared the chance of a single one. But two children of the same family share their genes and their home, so the deaths weren't independent. The verdict was overturned later. Never multiply before you've asked whether one thing influences the other.

## Test it

In a table, you can check whether two events are independent. Of 100 people, 40 wear glasses, 30 play an instrument, and 12 do both. Then $`0.4 \cdot 0.3 = 0.12`$, and that's exactly the share of both. Here, glasses and music are independent. With 20 people in both, they wouldn't be.

## Practice

1. You roll a die twice. How likely are two fives?
2. You toss a coin four times. How likely are four heads?
3. You draw a card, put it back, shuffle and draw again. How likely is a red card first and then a heart?

An alarm clock rings with the chance 0.9, and a second one with the chance 0.8. They're independent.

4. How likely do both ring?
5. How likely does neither ring?
6. How likely does exactly one ring?

Independent or not?

7. $`P(A) = 0.5`$, $`P(B) = 0.6`$ and $`P(A \text{ and } B) = 0.2`$. Are $`A`$ and $`B`$ independent?
8. $`A`$ and $`B`$ are independent, $`P(A) = 0.4`$ and $`P(B) = 0.25`$. What's $`P(A \text{ and } B)`$?
9. A screw is good with the chance 0.9. How likely are three good ones?

:::solution Answers
1. $`\frac{1}{36}`$
2. $`\frac{1}{16}`$
3. $`\frac{1}{8}`$
4. 0.72
5. 0.02
6. 0.26
7. No
8. 0.1
9. 0.729
:::

## Self-check

> [!CHECK]
> - When may you multiply two chances?
> - What do you do along the branches of a tree, and what with several ways?
> - How can you check with numbers whether two events are independent?

## Checkpoint

Now a question that looks hard and has a short answer: how likely is it that something happens **at least once**? [ST21](/tracks/statistics/st21-at-least-once).
