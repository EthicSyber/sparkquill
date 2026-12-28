---
title: "ST16: How likely?"
group: "Unit 2: Chance"
summary: A probability is a number from 0 to 1 that says how much you should count on something.
---
## What you'll learn

- what a probability is
- how to find one by counting
- when counting doesn't work

## A number for "maybe"

Will it rain tomorrow? Will you roll a six? Nobody knows. But "maybe" can be a lot or a little, and mathematics gives it a number.

> **A probability is a number from 0 to 1.** 0 means it never happens, and 1 means it always does.

```graph
alt: A number line from 0 to 1. At 0 it says never, at one half as likely as not, and at 1 always. A six is at one sixth.
title: From never to always
number line: -0.1..1.1
xstep: 1/4
y: -0.8..1.2
point (0, 0) "never"
point (1/6, 0) "a six"
point (1/2, 0) "even"
point (1, 0) "always"
```

You can write it as a fraction, as a decimal or as a percentage. $`\frac{1}{4}`$, 0.25 and 25% are the same probability. In this track, **chance** is just another word for it.

## Count

You roll a die. It can show six faces, and if the die is fair, none of them has an advantage. Two of the faces, 5 and 6, are above 4. So the chance of rolling more than 4 is

```math
P(\text{more than } 4) = \frac{2}{6} = \frac{1}{3}
```

The $`P`$ stands for probability. What you want to happen is called an **event**.

> **If all results are equally likely: probability = results you want ÷ all results.**

*A bag holds 5 red, 3 blue and 2 green marbles. You take one without looking. How likely is it blue?* There are 10 marbles, and each one is equally likely. 3 of them are blue. So the chance is $`\frac{3}{10}`$.

## Equally likely, or not?

You buy a lottery ticket. You can win or not win. That's two results. So is the chance $`\frac{1}{2}`$? Of course not. The two results aren't equally likely, so you can't count them like that.

> [!PITFALL]
> "It happens or it doesn't, so it's fifty-fifty" is the oldest mistake about chance. Counting only works with results that are **equally likely**. Marbles in a bag are. Colors in a bag aren't, unless there's the same number of each.

Where nothing is equally likely, you need data. If 180 of 6000 screws of a machine were bad, take $`\frac{180}{6000} = 0.03`$ as the chance that the next one is bad. How far you can trust a number like that is the question of the next lesson.

## A deck of cards

Many questions about chance use playing cards, so here's what's in a deck: 52 cards in four suits, hearts, diamonds, clubs and spades. Hearts and diamonds are red, clubs and spades are black. Each suit has 13 cards: 2 to 10, jack, queen, king and ace.

So there are 4 aces, and the chance to draw one is $`\frac{4}{52} = \frac{1}{13}`$.

> [!TIP]
> A die with 20 faces works just the same. [`dice(1, 20)`](/math#dice%281%2C%2020%29) shows all of its results.

## Practice

You roll a fair die. How likely is it

1. a 3?
2. an even number?
3. less than 7?
4. an 8?

A bag holds 7 white and 13 black marbles. You take one.

5. How likely is it white?
6. How likely is it black?

You draw one card from a deck of 52.

7. How likely is it a heart?
8. How likely is it a jack, a queen or a king?

And one with data.

9. A goalkeeper saved 6 of the last 50 penalties. What's your best guess for the chance to save the next one? Type a decimal.

:::solution Answers
1. $`\frac{1}{6}`$
2. $`\frac{1}{2}`$, because 2, 4 and 6 are even
3. 1. Every face is below 7.
4. 0. There's no 8 on a die.
5. $`\frac{7}{20}`$
6. $`\frac{13}{20}`$
7. $`\frac{1}{4}`$
8. $`\frac{3}{13}`$. There are 12 of them, and $`\frac{12}{52}`$ can be shortened.
9. 0.12, or 12%
:::

## Self-check

> [!CHECK]
> - What do the probabilities 0 and 1 mean?
> - When may you count results to find a probability?
> - Why isn't everything with two results fifty-fifty?

## Checkpoint

You know what one sixth means in theory. What happens if you really roll? [ST17](/tracks/statistics/st17-try-it-often).
