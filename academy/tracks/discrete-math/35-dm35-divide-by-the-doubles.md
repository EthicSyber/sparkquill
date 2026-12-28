---
title: "DM35: Divide by the doubles"
group: "Unit 3: Counting"
summary: If every result was counted the same number of times, one division repairs it.
---
## What you'll learn

- the division rule
- how to count words with equal letters
- how to seat people around a table

## Count the legs

How many cows are in the barn? Count the legs and divide by 4. That sounds like a joke, but it's one of the best tools in counting:

> [!NOTE]
> **Division rule:** if you've counted every result exactly $`d`$ times, divide by $`d`$.

It's [DM26](/tracks/discrete-math/dm26-the-same-in-a-way) at work: things that count as the same fall into classes, and if all classes have the same size $`d`$, then the number of classes is everything divided by $`d`$.

## Words with equal letters

How many different words can you make from the letters of BANANA? They don't have to mean anything.

Paint the letters first, so that all six look different: $`B, A_1, N_1, A_2, N_2, A_3`$. Then there are $`6! = 720`$ words. Now wash off the paint. The three A can trade places in $`3! = 6`$ ways, and nobody sees it. The two N can do it in $`2! = 2`$ ways. So each word was counted $`6 \cdot 2 = 12`$ times:

```math
\frac{6!}{3! \cdot 2!} = \frac{720}{12} = 60
```

## Around a table

6 people sit down at a round table. If all that matters is who sits next to whom on which side, how many ways are there?

On chairs with numbers, there are $`6! = 720`$. But if everybody moves one chair to the left, nothing changes for anyone. There are 6 such turns, so each circle was counted 6 times:

```math
\frac{6!}{6} = 5! = 120
```

You can see it directly, too. Let Ada sit down anywhere. It doesn't matter where, because all the chairs are the same. The other 5 fill the rest in $`5!`$ ways.

## On a string

Now it's not people but 6 different beads on a ring. You can also turn a ring over, and then left and right are swapped. Each circle is the same as its mirror image, so divide by 2 once more: $`\frac{5!}{2} = 60`$.

## Teams

8 people play tennis doubles. In how many ways can you split them into 4 pairs?

Put all 8 in a row, $`8!`$ ways, and let 1 and 2, 3 and 4 and so on be the pairs. How often did you count each split? In each pair, the two can swap: $`2^4 = 16`$. And the 4 pairs can trade places: $`4! = 24`$. So it's

```math
\frac{8!}{2^4 \cdot 4!} = \frac{40320}{384} = 105
```

> [!PITFALL]
> You may only divide if **every** result was counted equally often. How many ways are there to put 2 dice side by side, if the order doesn't count? $`\frac{36}{2} = 18`$ is wrong. A double, such as 3 and 3, was counted only once. There are 6 doubles and $`\frac{30}{2} = 15`$ others, so 21.

> [!TIP]
> `rearrange(3, 2, 1)` ([try it](/math#rearrange%283%2C%202%2C%201%29)) counts the words from three A, two N and one B.

## Practice

How many different words can you make from the letters?

1. BOOK
2. PEPPER
3. TENNESSEE

Count:

4. 5 children hold hands in a circle. How many circles are there?
5. 7 different beads are on a ring that can be turned over. How many rings are there?
6. In how many ways can you split 6 people into 3 pairs?
7. In how many orders can you put 4 red and 2 blue cups in a row?
8. 4 couples sit around a round table, and each couple sits side by side. How many ways are there?
9. Each of 9 people shakes hands with each other one. How many handshakes are there?

:::solution Answers
1. $`12`$, because $`\frac{4!}{2!} = 12`$.
2. $`60`$, because $`\frac{6!}{3! \cdot 2!} = 60`$.
3. $`3780`$, because $`\frac{9!}{4! \cdot 2! \cdot 2!} = 3780`$.
4. $`24`$, because $`4! = 24`$.
5. $`360`$, because $`\frac{6!}{2} = 360`$.
6. $`15`$, because $`\frac{720}{2^3 \cdot 3!} = 15`$.
7. $`15`$, because $`\frac{6!}{4! \cdot 2!} = 15`$.
8. $`96`$. Glue each couple: 4 blocks in a circle have $`3! = 6`$ ways, and each couple can swap, so $`6 \cdot 2^4 = 96`$.
9. $`36`$. $`9 \cdot 8`$ counts each handshake twice.
:::

## Self-check

> [!CHECK]
> - When may you divide, and when not?
> - Why does a round table divide by $`n`$?
> - Which classes stand behind the division rule?

## Checkpoint

The most famous use of the division rule is choosing a team. That's [DM36](/tracks/discrete-math/dm36-choose-a-few).
