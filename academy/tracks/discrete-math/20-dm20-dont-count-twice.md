---
title: "DM20: Don't count twice"
group: "Unit 2: Sets, functions and relations"
summary: If you add up sizes, everything in the overlap counts too often, so take it away again.
---
## What you'll learn

- how to count the members of a union
- the sum for three sets, and why its signs change
- how to fill in a Venn diagram with numbers

## The trap

In a class, 14 people play an instrument, and 11 do a sport. How many do at least one of the two?

If you say 25, you may be wrong. Someone who plays the drums **and** does judo is in both numbers. So you need one more fact: 5 people do both.

```graph
alt: Two overlapping circles A and B in a frame. 9 are only in A, 5 are in both, and 6 are only in B.
title: A plays an instrument, B does a sport
venn A or B
text (-1.7, 0) "9"
text (0, 0) "5"
text (1.7, 0) "6"
```

Start in the middle with the 5. Then $`14 - 5 = 9`$ play an instrument only, and $`11 - 5 = 6`$ do a sport only. That's $`9 + 5 + 6 = 20`$ people.

You can also do it in one line. $`14 + 11`$ counts the 5 people twice, so take them away once:

> [!NOTE]
> ```math
> |A \cup B| = |A| + |B| - |A \cap B|
> ```

$`14 + 11 - 5 = 20`$. This is the **inclusion–exclusion** rule: you put in too much, and then you take out what's too much. You know it from chance, too: in [ST19](/tracks/statistics/st19-or-and-not), it was the rule for "or".

## How many are divisible?

How many numbers from 1 to 100 are divisible by 2 or by 5?

- by 2: $`100 : 2 = 50`$
- by 5: $`100 : 5 = 20`$
- by both, which means by 10: $`100 : 10 = 10`$

So $`50 + 20 - 10 = 60`$. And 40 numbers are divisible by neither of them, because $`100 - 60 = 40`$.

If it doesn't come out even, round down. From 1 to 100, there are 33 multiples of 3, because the 34th is 102.

## Three sets

With three sets, one correction isn't enough. Look at a member that's in all three:

- $`|A| + |B| + |C|`$ counts it 3 times.
- Taking away $`|A \cap B|`$, $`|A \cap C|`$ and $`|B \cap C|`$ takes it away 3 times. Now it counts 0 times.
- So add $`|A \cap B \cap C|`$ to bring it back.

```math
\begin{aligned} |A \cup B \cup C| ={} & |A| + |B| + |C| \\ & - |A \cap B| - |A \cap C| - |B \cap C| \\ & + |A \cap B \cap C| \end{aligned}
```

The signs change: plus for one set, minus for two, plus for three. It goes on like that for four sets and more.

## An example with three

How many numbers from 1 to 60 are divisible by 2, 3 or 5?

| Divisible by | How many |
|---|---|
| 2, 3, 5 | 30, 20, 12 |
| 6, 10, 15 | 10, 6, 4 |
| 30 | 2 |

$`30 + 20 + 12 = 62`$, then $`62 - 10 - 6 - 4 = 42`$, and then $`42 + 2 = 44`$. The other 16 numbers have no factor 2, 3 or 5.

You can put the numbers into the circles, too. Always start in the middle and work outward:

```graph
alt: Three overlapping circles A, B and C in a frame. 2 are in all three, 8 only in A and B, 4 only in A and C, 2 only in B and C, 16 only in A, 8 only in B, 4 only in C, and 16 are outside.
title: A: by 2, B: by 3, C: by 5
venn (A and B) and C
text (0, 0.2) "2"
text (0, 1.35) "8"
text (-1, -0.25) "4"
text (1, -0.25) "2"
text (-1.6, 1.1) "16"
text (1.6, 1.1) "8"
text (0, -1.75) "4"
text (2.8, -2.5) "16"
```

In the part for $`A`$ and $`B`$ only, there's $`10 - 2 = 8`$, because the 10 also has the two in the middle. All eight parts together make 60. That's a good check.

> [!PITFALL]
> "8 people like only tea and coffee" and "10 people like tea and coffee" are different facts. The 10 include those who like cocoa, too. Watch out for the word "only".

> [!TIP]
> `regions({2, 4, 6, 8, 10, 12}, {3, 6, 9, 12}, {4, 8, 12})` ([try it](/math#regions%28%7B2%2C%204%2C%206%2C%208%2C%2010%2C%2012%7D%2C%20%7B3%2C%206%2C%209%2C%2012%7D%2C%20%7B4%2C%208%2C%2012%7D%29)) fills all the parts and writes down the sum with its signs.

## Practice

1. $`|A| = 12`$, $`|B| = 9`$ and $`|A \cap B| = 4`$. What's $`|A \cup B|`$?
2. $`|A| = 20`$, $`|B| = 15`$ and $`|A \cup B| = 28`$. What's $`|A \cap B|`$?
3. Of 30 guests, 18 eat cake and 12 eat ice cream. 7 eat both. How many eat neither?
4. How many numbers from 1 to 100 are divisible by 3 or 4?
5. $`A`$ and $`B`$ are disjoint, with 6 and 8 members. What's $`|A \cup B|`$?

In a group, 25 people speak English, 18 Spanish and 12 French. 10 speak English and Spanish, 6 English and French, 5 Spanish and French, and 3 speak all three.

6. How many people speak at least one of the three?
7. How many speak **only** English?

And one more:

8. $`|A| = 7`$ and $`|B| = 5`$. What's the largest and the smallest number of members that $`A \cup B`$ can have?

:::solution Answers
1. $`17`$, because $`12 + 9 - 4 = 17`$.
2. $`7`$, because $`20 + 15 - 28 = 7`$.
3. $`7`$. At least one: $`18 + 12 - 7 = 23`$, and $`30 - 23 = 7`$.
4. $`50`$, because $`33 + 25 - 8 = 50`$. The 8 are the multiples of 12.
5. $`14`$. There's no overlap to take away.
6. $`37`$, because $`55 - 21 + 3 = 37`$.
7. $`12`$, because $`25 - 10 - 6 + 3 = 12`$.
8. $`12`$ if they're disjoint, and $`7`$ if $`B \subseteq A`$.
:::

## Self-check

> [!CHECK]
> - What exactly is counted twice in $`|A| + |B|`$?
> - Why does the sum for three sets end with a plus?
> - Where do you start when you fill in a Venn diagram?

## Checkpoint

A set doesn't know any order. But sometimes the order is everything, as in the coordinates of a point. That's [DM21](/tracks/discrete-math/dm21-in-this-order).
