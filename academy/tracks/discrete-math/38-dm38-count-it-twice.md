---
title: "DM38: Count it twice"
group: "Unit 3: Counting"
summary: If two people count the same thing in different ways, their results have to be equal, and that's a proof.
---
## What you'll learn

- how to prove a formula without algebra
- how to find a good story for a formula
- what handshakes tell you about a party

## Two answers to one question

In [DM20](/tracks/discrete-math/dm20-dont-count-twice), counting twice was a mistake. Here it's a method. Ask one question, answer it in two ways, and put an equals sign between the answers.

*How many teams with a captain can you choose from 5 people, with any number of members?*

- **First the team, then the captain.** There are $`\binom{5}{k}`$ teams with $`k`$ members, and $`k`$ choices for the captain. So it's $`1 \cdot 5 + 2 \cdot 10 + 3 \cdot 10 + 4 \cdot 5 + 5 \cdot 1 = 80`$.
- **First the captain, then the rest.** There are 5 captains, and each of the other 4 is in or out: $`5 \cdot 2^4 = 80`$.

Nothing in this depends on the 5:

```math
\sum_{k=1}^{n} k \binom{n}{k} = n \cdot 2^{n - 1}
```

> [!NOTE]
> **Counting in two ways:** if both sides of a formula answer the **same** question, the formula is true. That's a full proof.

## How to find the story

- A **product** is a choice in steps.
- A **sum** is a choice of cases.
- $`\binom{n}{k}`$ is a team, and $`2^n`$ is any team at all.

Look at this one:

```math
\binom{n}{k} \cdot k = n \cdot \binom{n - 1}{k - 1}
```

On the left, there's a team of $`k`$, and then one of its members. So the question is: how many teams of $`k`$ with a captain? On the right, the captain is chosen first, and then the $`k - 1`$ others from the rest. Same question, so it's true.

## Two groups

There are $`m`$ women and $`n`$ men, and you need a team of $`r`$. How many teams are there?

- All at once: $`\binom{m + n}{r}`$.
- Sorted by the number $`k`$ of women: $`\binom{m}{k}`$ ways for them, and $`\binom{n}{r - k}`$ for the men.

```math
\binom{m + n}{r} = \sum_{k=0}^{r} \binom{m}{k} \binom{n}{r - k}
```

It's called **Vandermonde's rule**. Try it with 3 women, 4 men and teams of 2: $`\binom{7}{2} = 21`$, and $`1 \cdot 6 + 3 \cdot 4 + 3 \cdot 1 = 21`$.

If both groups have $`n`$ people and the team has $`n`$, then $`\binom{n}{n - k} = \binom{n}{k}`$, and you get something nice for the triangle: the squares of a row add up to a number in the middle.

```math
\sum_{k=0}^{n} \binom{n}{k}^2 = \binom{2n}{n}
```

Row 3 is 1, 3, 3, 1. The squares give $`1 + 9 + 9 + 1 = 20`$, and that's $`\binom{6}{3}`$.

## Handshakes

At a party, some people shake hands. Ask everybody how many hands they shook, and add up the answers. What do you know about the sum?

Count the pairs "a person and a handshake of that person" in two ways. By people, it's the sum of the answers. By handshakes, each one has two people, so it's twice the number of handshakes. So the sum is always **even**.

And from that: the number of people who shook an **odd** number of hands is even, at every party in the world. Otherwise the sum would be odd. In Unit 4, this will be the first theorem about networks.

> [!PITFALL]
> Both sides have to count exactly the same things. "Teams" and "teams with a captain" are different questions, even if the people are the same.

> [!TIP]
> Check a formula with numbers before you look for a story: `sum(k*comb(5, k), k, 1, 5)` ([try it](/math#sum%28k%2Acomb%285%2C%20k%29%2C%20k%2C%201%2C%205%29)).

## Practice

What question do both sides answer? Then work out the value.

1. $`\binom{9}{2} = \binom{9}{7}`$
2. $`\binom{7}{3} = \binom{4}{0}\binom{3}{3} + \binom{4}{1}\binom{3}{2} + \binom{4}{2}\binom{3}{1} + \binom{4}{3}\binom{3}{0}`$
3. $`1 \cdot 4 + 2 \cdot 6 + 3 \cdot 4 + 4 \cdot 1 = 4 \cdot 2^3`$

Count in two ways:

4. The squares of the numbers in row 4 are added. What's the sum?
5. At a party, 6 people shook 3 hands each. How many handshakes were there?
6. Can there be a party with 7 people in which each one shook exactly 3 hands?
7. In a class, each boy knows 4 girls, and each girl knows 6 boys. There are 12 boys. How many girls are there?
8. A football is sewn from 12 pieces with 5 sides and 20 pieces with 6 sides. At each seam, two sides meet. How many seams are there?
9. How many teams of 3 with a captain **and** a deputy can you choose from 6 people?

:::solution Answers
1. $`36`$. Who comes along, or who stays at home, out of 9 people?
2. $`35`$. Teams of 3 from 4 women and 3 men, sorted by the number of women.
3. $`32`$. Teams with a captain from 4 people.
4. $`70`$, because $`\binom{8}{4} = 70`$.
5. $`9`$, because $`\frac{6 \cdot 3}{2} = 9`$.
6. No. The sum would be 21, and it has to be even.
7. $`8`$. The number of pairs is $`12 \cdot 4 = 48`$, and $`48 : 6 = 8`$.
8. $`90`$, because $`\frac{12 \cdot 5 + 20 \cdot 6}{2} = 90`$.
9. $`120`$. Captain, deputy, one more: $`6 \cdot 5 \cdot 4 = 120`$.
:::

## Self-check

> [!CHECK]
> - Why is counting in two ways a proof?
> - Which story belongs to $`k \binom{n}{k}`$?
> - Why is the sum of all handshake answers even?

## Checkpoint

So far, you took each thing at most once. In an ice cream shop, you can have three scoops of the same kind. [DM39](/tracks/discrete-math/dm39-stars-and-bars) shows how to count that.
