---
title: "DM40: More pigeons than holes"
group: "Unit 3: Counting"
summary: If there are more things than places, two of them share one, and that simple fact proves surprising things.
---
## What you'll learn

- what you can be sure of without looking
- how to find the pigeons and the holes
- why no program can shrink every file

## Two socks

A drawer has black, blue and gray socks, and it's dark. How many do you have to take to be **sure** of a pair?

Four. With three socks, you may have one of each color. The fourth one has to match one of them.

> [!NOTE]
> **Pigeonhole principle:** if more than $`n`$ things go into $`n`$ holes, then some hole gets at least two.

You know it from [DM23](/tracks/discrete-math/dm23-no-arrow-twice): a function from a larger set to a smaller one can't be injective. It doesn't tell you **which** hole, only that there is one.

A few things that are true without asking anyone:

- Among 13 people, two have their birthday in the same month.
- Among 367 people, two have the same birthday.
- In a city with a million people, many have exactly the same number of hairs, because nobody has more than a few hundred thousand.

## More than two

30 students share out their presentations over 7 weeks. Then some week has at least 5 of them. If each week had at most 4, there would be room for only $`7 \cdot 4 = 28`$.

> [!NOTE]
> If $`k`$ things go into $`n`$ holes, then some hole has at least $`\left\lceil \frac{k}{n} \right\rceil`$ of them.

Here, that's $`\lceil 30 : 7 \rceil = \lceil 4.28\ldots \rceil = 5`$. The proof is the one you've just seen, by contradiction.

## Find the holes

The principle is easy. The art is to see what the pigeons are, and what the holes.

*Choose any 6 numbers from 1 to 10. Two of them add up to 11.*

The pigeons are your 6 numbers. The holes are the pairs that add up to 11: {1, 10}, {2, 9}, {3, 8}, {4, 7}, {5, 6}. That's 5 holes for 6 numbers, so two of your numbers are in the same pair.

*At any party, two people have shaken the same number of hands.*

With $`n`$ people, everybody has shaken 0 to $`n - 1`$ hands. That's $`n`$ holes for $`n`$ people, so it isn't enough yet. But 0 and $`n - 1`$ can't both happen: if someone shook hands with everybody, then nobody is left with 0. So at most $`n - 1`$ holes are used, and now it works.

*Put 5 points into a square with sides of length 2. Two of them are at most $`\sqrt{2}`$ apart.*

Cut the square into 4 small ones with sides of length 1. Two of the 5 points are in the same small square, and nothing in it is further apart than its diagonal, $`\sqrt{2}`$.

```graph
alt: A square with sides of length 2, cut into four squares with sides of length 1. There are five dots in it, and two of them are in the lower right square.
x: -0.3..2.3
y: -0.3..2.3
grid: none
segment (0, 0) (2, 0)
segment (2, 0) (2, 2)
segment (2, 2) (0, 2)
segment (0, 2) (0, 0)
dashed segment (1, 0) (1, 2)
dashed segment (0, 1) (2, 1)
scatter (0.3, 0.6) (0.5, 1.7) (1.6, 1.4) (1.3, 0.3) (1.8, 0.7)
```

## Sums in a row

Write down any 5 whole numbers, such as 3, 7, 4, 12, 8. Then there are some that stand **next to each other** and have a sum that's divisible by 5. (One number alone counts, too.)

> Add up from the left: $`s_0 = 0`$, then $`s_1`$ is the first number, $`s_2`$ the first two, up to $`s_5`$. That's 6 sums, and there are only 5 rests after dividing by 5. So two of them have the same rest. Subtract them: what's left is the sum of the numbers in between, and its rest is 0. ∎

In the example, the sums are 0, 3, 10, 14, 26, 34, with the rests 0, 3, 0, 4, 1, 4. The 0 comes twice, at the start and after two numbers: $`3 + 7 = 10`$.

## No program shrinks every file

A zip program makes files smaller. Could there be one that makes **every** file smaller, without losing anything?

No. There are $`2^{10} = 1024`$ files with 10 bits. How many files are shorter? $`1 + 2 + 4 + \dots + 512 = 1023`$. So two different files would turn into the same short one, and you couldn't get both of them back.

So a zip program has to make some files longer. It's only good because the files that people have aren't just any files.

> [!PITFALL]
> "At least" is all you get. 4 socks may already have two pairs, and with 2 socks you may be lucky. The principle speaks about the **worst** case.

> [!TIP]
> `pigeonhole(30, 7)` ([try it](/math#pigeonhole%2830%2C%207%29)) gives you the number and the reason.

## Practice

1. A drawer has socks in 5 colors. How many do you have to take to be sure of a pair?
2. 50 people are in a room. At least how many of them were born in the same month, for some month?
3. How many people do you need to be sure that 3 of them were born on the same day of the week?
4. A drawer has 10 black and 10 white socks. How many do you have to take to be sure of a **white** pair?
5. You choose 7 numbers from 1 to 12. Do two of them have to add up to 13?
6. You choose 6 numbers from 1 to 12. Do two of them have to add up to 13?
7. How many cards do you have to draw from a deck with 4 suits to be sure of 5 cards of the same suit?
8. How many whole numbers do you need to be sure that two of them have a difference that's divisible by 9?
9. You choose 5 points with whole coordinates in the plane. Why do two of them have a midpoint with whole coordinates, too?

:::solution Answers
1. $`6`$
2. $`5`$, because $`50 : 12`$ is a bit more than 4.
3. $`15`$, because 14 could be two for each day.
4. $`12`$. In the worst case, all 10 black ones come first.
5. Yes. There are only 6 pairs: 1 and 12, 2 and 11, and so on.
6. No. Take 1 to 6.
7. $`17`$, because 16 could be four of each suit.
8. $`10`$, because there are 9 rests.
9. Each coordinate is even or odd, so there are 4 kinds of points. Two of the 5 are of the same kind, and then both sums are even.
:::

## Self-check

> [!CHECK]
> - What does the principle say about functions?
> - What are the holes in the proof with the handshakes?
> - Why can't a program shrink every file?

## Checkpoint

Next, everybody at the party has lost their hat. [DM41](/tracks/discrete-math/dm41-everybody-gets-the-wrong-hat) counts how often nobody gets the right one back.
