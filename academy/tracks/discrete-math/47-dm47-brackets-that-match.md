---
title: "DM47: Brackets that match"
group: "Unit 3: Counting"
summary: One row of numbers answers dozens of different questions, and a mirror proves its formula.
---
## What you'll learn

- how many rows of brackets match
- how a mirror turns bad rows into something easy
- which tool fits which counting question

## Three pairs

In how many ways can you write 3 pairs of brackets so that they match? Every bracket that opens is closed later, and nothing is closed that isn't open:

```text
((()))   (()())   (())()   ()(())   ()()()
```

Five. For 1, 2, 3, 4 and 5 pairs, it's 1, 2, 5, 14, 42. These are the **Catalan numbers** $`C_n`$, and $`C_0 = 1`$.

## Mountains

Draw each opening bracket as a step up, and each closing one as a step down. Then a row that matches is a mountain that starts and ends on the ground, and never goes below it. Here's (()())():

```graph
alt: A path of steps up and down that starts at height 0: up, up, down, up, down, down, up, down. It ends at height 0 and never goes below.
grid: none
x: -0.5..8.5
y: -0.6..2.6
segment (0, 0) (1, 1)
segment (1, 1) (2, 2)
segment (2, 2) (3, 1)
segment (3, 1) (4, 2)
segment (4, 2) (5, 1)
segment (5, 1) (6, 0)
segment (6, 0) (7, 1)
segment (7, 1) (8, 0)
dashed segment (0, 0) (8, 0)
```

## The mirror

How many are there for $`n`$ pairs? Without the rule "never below the ground", it's easy: choose $`n`$ of the $`2n`$ places for the steps up, $`\binom{2n}{n}`$. Now count the bad rows, the ones that go below the ground, and take them away.

> Take a bad row, and find the **first** place where it's below the ground, at height $`-1`$. Swap every step after this place: up becomes down, and down becomes up. The bad row was going to end at 0, one above $`-1`$. Now it ends one below, at $`-2`$. So it has $`n - 1`$ steps up and $`n + 1`$ steps down.
>
> In the other direction, every row that ends at $`-2`$ passes $`-1`$ at some point. Swap everything after the first time, and you get a bad row back. So it's a bijective function, and there are as many bad rows as rows with $`n + 1`$ steps down: $`\binom{2n}{n + 1}`$. ∎

```math
C_n = \binom{2n}{n} - \binom{2n}{n + 1} = \frac{1}{n + 1} \binom{2n}{n}
```

For $`n = 3`$, it's $`20 - 15 = 5`$, and also $`\frac{20}{4} = 5`$.

## The same numbers everywhere

All of these are counted by $`C_n`$:

- ways through a city with $`n`$ by $`n`$ blocks that never go above the diagonal
- ways to put brackets into a product of $`n + 1`$ factors, such as $`(ab)c`$ and $`a(bc)`$
- ways to cut a polygon with $`n + 2`$ corners into triangles, without crossing cuts
- the different shapes of binary trees with $`n`$ nodes

Why? They all have the same rule. Look at the first bracket. Between it and its partner, there's a smaller row that matches, and after the partner, there's another one. If the first has $`k`$ pairs, the second has $`n - 1 - k`$:

> [!NOTE]
> ```math
> C_n = \sum_{k=0}^{n-1} C_k \cdot C_{n-1-k}
> ```

For example, $`C_4 = 1 \cdot 5 + 1 \cdot 2 + 2 \cdot 1 + 5 \cdot 1 = 14`$. Cut a polygon, build a tree, or multiply, and you always split it into two smaller problems of the same kind.

## Your toolbox

You've come to the end of the unit. When you meet a new question, go through this list:

| The question says | Try |
|---|---|
| first this, then that | multiply |
| either this or that | add |
| at least one, not | count the rest |
| looks the same | divide by the doubles |
| a team, places for something | $`\binom{n}{k}`$ |
| the same kind several times | stars and bars |
| you can be sure that | pigeonholes |
| nobody, no box empty | plus and minus |
| the last step is easy to see | a rule that goes one step back |
| coins, sums, limits for each kind | brackets with powers |

And whenever you can, turn it into a row of letters, and test your formula with a tiny example that you can write down.

> [!PITFALL]
> 1, 2, 5, 14 looks like $`3^{n-1}`$ with small mistakes, or like many other rows. A pattern isn't a proof. You need a reason, such as the mirror.

> [!TIP]
> `catalan(4)` ([try it](/math#catalan%284%29)) writes down all the rows for 4 pairs.

## Practice

1. Do the brackets in (()))( match?
2. Write down all the rows for 2 pairs of brackets.
3. What's $`C_5`$, with the formula?
4. How many of the rows with 4 opening and 4 closing brackets **don't** match?
5. Use the rule with the sum for $`C_5`$. Which products do you add?
6. In how many ways can you cut a polygon with 6 corners into triangles?
7. In how many ways can you put brackets into the product $`a \cdot b \cdot c \cdot d`$, without changing the order?
8. 6 people sit around a table and shake hands in 3 pairs, so that no arms cross. In how many ways can they do that?
9. A shop sells tickets for 5 euros, and has no change at the start. 4 people have a 5 euro note, and 4 have a 10 euro note. How many rows of fives and tens let the shop always give change?

:::solution Answers
1. No. The third closing bracket has no partner.
2. (()) and ()().
3. $`42`$, because $`\frac{252}{6} = 42`$.
4. $`56`$, because $`70 - 14 = 56`$. It's also $`\binom{8}{5}`$.
5. $`1 \cdot 14 + 1 \cdot 5 + 2 \cdot 2 + 5 \cdot 1 + 14 \cdot 1`$, and that's 42.
6. $`14`$, because $`C_4 = 14`$.
7. $`5`$, because $`C_3 = 5`$.
8. $`5`$, because $`C_3 = 5`$. The first person splits the others into two sides.
9. $`14`$. A five is an opening bracket, and a ten is a closing one.
:::

## Self-check

> [!CHECK]
> - What's a bad row, and what does the mirror do to it?
> - Why do trees and brackets have the same numbers?
> - Which tools would you try for "nobody gets their own"?

## Checkpoint

That's the end of Unit 3. You can count codes, teams, boxes and brackets, and you know what you can be sure of without looking. Practice with [Endless counting](/decks/generate:counting), and type your answers in the deck [Counting](/decks/counting). Next, dots and lines take over: networks of friends, roads and cables.
