---
title: "DM42: No box stays empty"
group: "Unit 3: Counting"
summary: Different things go into boxes, and it matters whether you can tell the boxes apart.
---
## What you'll learn

- how many functions miss no goal
- how to split people into groups
- a triangle with a new rule

## Boxes with names

5 different toys go to 3 children, and each child gets at least one. In how many ways can you do that?

Without the last wish, each toy has 3 choices: $`3^5 = 243`$. In the language of [DM22](/tracks/discrete-math/dm22-from-here-to-there), that's a function from the toys to the children. And now you want the **surjective** ones.

Go on as with the hats. Take away the functions that miss one child, and put back those that miss two:

- One child gets nothing: 3 ways to choose the child, and $`2^5 = 32`$ functions to the other two. That's 96.
- Two children get nothing: 3 ways, and $`1^5 = 1`$ function. That's 3.

```math
243 - 96 + 3 = 150
```

> [!NOTE]
> The number of surjective functions from $`n`$ members to $`k`$ goals is
>
> ```math
> \sum_{j=0}^{k} (-1)^j \binom{k}{j} (k - j)^n
> ```

## Boxes without names

Now 5 people split into 3 teams for a game, and the teams have no names. It doesn't matter which one is "the first".

That's the division rule. If the teams had names, there would be 150 ways, as above. The names can be given out in $`3! = 6`$ ways, so there are $`\frac{150}{6} = 25`$.

This number is written $`S(5, 3)`$, and it's called a **Stirling number**. It counts the ways to split 5 different things into 3 groups, none of them empty. In [DM26](/tracks/discrete-math/dm26-the-same-in-a-way), such a split was called a partition. So $`S(n, k)`$ is also the number of equivalence relations on $`n`$ members with exactly $`k`$ classes.

## With or without Ada

There's a quicker way than plus and minus. Look at one person, Ada, as in [DM37](/tracks/discrete-math/dm37-the-sum-of-two):

- **Ada is alone.** The other 4 make 2 teams: $`S(4, 2) = 7`$ ways.
- **Ada isn't alone.** The other 4 make 3 teams, and Ada joins one of them: $`3 \cdot S(4, 3) = 3 \cdot 6 = 18`$ ways.

Together, that's $`7 + 18 = 25`$ again.

> [!NOTE]
> ```math
> S(n, k) = S(n - 1, k - 1) + k \cdot S(n - 1, k)
> ```

It's nearly Pascal's rule, only with a $`k`$ in it. And it makes a triangle, too:

| $`n`$ | $`k = 1`$ | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| 1 | 1 | | | | |
| 2 | 1 | 1 | | | |
| 3 | 1 | 3 | 1 | | |
| 4 | 1 | 7 | 6 | 1 | |
| 5 | 1 | 15 | 25 | 10 | 1 |

Look at the second column: 1, 3, 7, 15. That's $`2^{n-1} - 1`$. Everybody else is with Ada or not, and only "all of them with Ada" is out.

## Any number of groups

In how many ways can 4 people split into groups, if you don't care how many groups there are? Add up a row: $`1 + 7 + 6 + 1 = 15`$. These sums are called **Bell numbers**: 1, 2, 5, 15, 52, 203 and so on. So on a set with 4 members, there are exactly 15 equivalence relations.

> [!PITFALL]
> Ask two questions before you start. Can you tell the **things** apart? Can you tell the **boxes** apart? "3 rooms with numbers" and "3 groups" differ by a factor of $`3! = 6`$.

> [!TIP]
> `surjections(5, 3)` ([try it](/math#surjections%285%2C%203%29)), `stirling(5, 3)` ([try it](/math#stirling%285%2C%203%29)) and `bell(4)` ([try it](/math#bell%284%29)) show the steps, and the last two also the triangle.

## Practice

1. How many surjective functions are there from a set with 4 members to one with 2?
2. How many are there from a set with 3 members to one with 4?
3. $`S(4, 2)`$
4. Use the table to work out $`S(6, 3)`$.
5. In how many ways can 6 people split into 2 groups?
6. 4 different jobs go to 3 people, and everybody gets at least one. How many ways are there?
7. In how many ways can 5 people split into groups, however many?
8. You throw a die 7 times. How many rows of results have all six numbers in them?
9. $`S(n, n - 1)`$ is one of the numbers from Pascal's triangle. Which one?

:::solution Answers
1. $`14`$, because $`2^4 - 2 = 14`$.
2. $`0`$. Three arrows can't reach four goals.
3. $`7`$
4. $`90`$, because $`15 + 3 \cdot 25 = 90`$.
5. $`31`$, because $`2^5 - 1 = 31`$.
6. $`36`$, because $`3! \cdot S(4, 3) = 6 \cdot 6`$.
7. $`52`$, because $`1 + 15 + 25 + 10 + 1 = 52`$.
8. $`15120`$. One number comes twice: $`S(7, 6) = 21`$ ways to pair up two throws, times $`6! = 720`$.
9. $`\binom{n}{2}`$. Exactly two of the things share a group.
:::

## Self-check

> [!CHECK]
> - What's the difference between rooms and groups?
> - Where does the $`k`$ in the rule for $`S(n, k)`$ come from?
> - What do Bell numbers count?

## Checkpoint

What if you can't tell the things apart either? Then you're splitting a **number**, and that's [DM43](/tracks/discrete-math/dm43-split-a-number).
