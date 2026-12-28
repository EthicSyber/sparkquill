---
title: "AR3: Make a ten"
group: "Unit 1: Whole numbers"
summary: Add in your head: fill up to a ten first, and swap the numbers around as you like.
---
## What you'll learn

- how to add in steps that you can do in your head
- why the order doesn't matter in a sum
- the pairs that make ten, and what they're good for

## Adding is going on

$`8 + 5`$ means: start at 8 and go 5 further. Counting "9, 10, 11, 12, 13" works, but it's slow, and it's easy to lose your place.

There's a better way. How far is it from 8 to 10? 2. So split the 5 into $`2 + 3`$: first fill up the ten, then add the 3 that's left.

```graph
alt: A number line. From 8, a jump of 2 leads to 10, and a jump of 3 leads on to 13.
number line: 6..15
y: -0.9..1.6
curve (9 + 1cos(t), 0.9sin(t)) for t in 0..pi
text (9, 1.2) "+2"
curve (11.5 + 1.5cos(t), 0.9sin(t)) for t in 0..pi
text (11.5, 1.2) "+3"
point (8, 0)
point (10, 0)
point (13, 0)
```

```math
8 + 5 = 8 + 2 + 3 = 10 + 3 = 13
```

The tens are resting places. From a ten, the next step is always easy: $`10 + 3`$, $`40 + 3`$ and $`270 + 3`$ need no thinking.

> [!NOTE]
> **Make a ten**: take as much from the second number as the first one needs to reach the next ten. Then add the rest.

It works the same way with bigger numbers. $`47 + 6`$: from 47 to 50, it's 3, and 3 more are left. So it's 53.

## The pairs that make ten

For this trick, you need to know five pairs by heart:

| 1 and 9 | 2 and 8 | 3 and 7 | 4 and 6 | 5 and 5 |
|---|---|---|---|---|

They also work for hundreds. How far is it from 63 to 100? First to 70, that's 7. Then to 100, that's 30. Together 37. (Look at the digits: the ones make ten, but the tens make only **nine**, because one ten comes from the ones.)

## Swap them, group them

If you put 3 coins on a table and then 9 more, you have as many as if you put down the 9 first. Nobody would doubt it, but it's worth a lot:

> [!NOTE]
> In a sum, you may **swap** the numbers and choose **which ones to add first**. The result stays the same.
>
> $`3 + 9 = 9 + 3`$ and $`(8 + 6) + 4 = 8 + (6 + 4)`$

The brackets mean "do this first". So for $`3 + 9`$, start at the 9: it's only one step to 10. And in a long sum, look for friends:

```math
7 + 18 + 3 + 2 = (7 + 3) + (18 + 2) = 10 + 20 = 30
```

## Tens to tens, ones to ones

*What's $`46 + 27`$?* Add the tens, add the ones, and put them together:

```math
46 + 27 = (40 + 20) + (6 + 7) = 60 + 13 = 73
```

Or go in jumps: $`46 + 20 = 66`$, and $`66 + 7 = 73`$. Both are right, so take the one you like.

And if a number is close to a round one, take the round one and correct it: $`46 + 29`$ is 46 plus 30, less 1. That's 75.

> [!PITFALL]
> $`46 + 27`$ isn't 613. The ones make 13, and that's one ten and three ones. The ten has to go to the other tens.

> [!TIP]
> Type a sum such as `7 + 18 + 3 + 2` ([try it](/math#7%20%2B%2018%20%2B%203%20%2B%202)), and you see it from left to right. Finding the friends is up to you.

## Practice

Do them in your head.

1. $`9 + 7`$
2. $`38 + 5`$
3. $`64 + 30`$
4. $`35 + 48`$
5. $`6 + 19 + 4 + 1`$
6. $`58 + 39`$
7. How far is it from 72 to 100?
8. How far is it from 450 to 1,000?
9. $`1 + 2 + 3 + 4 + 5 + 6 + 7 + 8 + 9`$. Look for pairs first.

:::solution Answers
1. $`16`$: $`9 + 1 + 6`$
2. $`43`$: $`38 + 2 + 3`$
3. $`94`$. Only the tens change.
4. $`83`$: $`70 + 13`$
5. $`30`$: $`(6 + 4) + (19 + 1) = 10 + 20`$
6. $`97`$: 58 plus 40, less 1.
7. $`28`$: 8 to 80, and 20 more.
8. $`550`$: 50 to 500, and 500 more.
9. $`45`$. 1 and 9, 2 and 8, 3 and 7, 4 and 6 make four tens, and the 5 is left.
:::

## Self-check

> [!CHECK]
> - How do you split the 7 in $`8 + 7`$, and why like that?
> - Which two things may you do with the numbers of a sum?
> - How do you add 99 to a number in one second?

## Checkpoint

Small sums fit into your head. For long ones, there's a way on paper that never needs more than $`9 + 9`$: [AR4](/tracks/arithmetic/ar04-carry-the-ten).
