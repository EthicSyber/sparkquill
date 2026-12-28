---
title: "AR29: How often does it fit?"
group: "Unit 2: Fractions"
summary: Dividing by a fraction asks how many of these pieces there are, so the result can get larger.
---
## What you'll learn

- what it means to divide by a fraction
- why the result can be larger than the number you started with
- how to divide with equal pieces

## 3 divided by a half

You have 3 liters of juice and bottles for half a liter. How many bottles can you fill?

This is a division. With bottles for 2 liters and 6 liters of juice, you'd ask: how often does 2 fit into 6? $`6 \div 2 = 3`$. So now: how often does $`\frac{1}{2}`$ fit into 3?

```graph
alt: A number line from 0 to 3. Six jumps of one half each lead from 0 to 3.
number line: 0..3
y: -0.9..1.2
xstep: 0.5
curve (0.25 + 0.25cos(t), 0.5sin(t)) for t in 0..pi
text (0.25, 0.8) "1/2"
curve (0.75 + 0.25cos(t), 0.5sin(t)) for t in 0..pi
text (0.75, 0.8) "1/2"
curve (1.25 + 0.25cos(t), 0.5sin(t)) for t in 0..pi
text (1.25, 0.8) "1/2"
curve (1.75 + 0.25cos(t), 0.5sin(t)) for t in 0..pi
text (1.75, 0.8) "1/2"
curve (2.25 + 0.25cos(t), 0.5sin(t)) for t in 0..pi
text (2.25, 0.8) "1/2"
curve (2.75 + 0.25cos(t), 0.5sin(t)) for t in 0..pi
text (2.75, 0.8) "1/2"
point (0, 0)
point (0.5, 0)
point (1, 0)
point (1.5, 0)
point (2, 0)
point (2.5, 0)
point (3, 0)
```

Each liter fills 2 bottles, so it's 6.

```math
3 \div \frac{1}{2} = 6
```

The result is **larger** than 3! That's strange only if you think of dividing as sharing among people. As a question, it makes sense: *the smaller the bottle, the more of them you can fill.*

> [!NOTE]
> Dividing by a fraction asks: **how often does it fit?** Dividing by a number below 1 makes the result larger.

> [!PITFALL]
> "Divided **by** a half" and "divided **in** half" sound alike. $`3 \div \frac{1}{2} = 6`$, but 3 in half is $`3 \div 2 = 1\frac{1}{2}`$.

## Dividing by one part

- $`1 \div \frac{1}{4} = 4`$, because a whole has 4 quarters.
- $`5 \div \frac{1}{4} = 20`$, because 5 wholes have 5 times as many.

So dividing by $`\frac{1}{4}`$ is the same as multiplying by 4.

## Equal pieces again

*How often does $`\frac{2}{5}`$ fit into $`\frac{4}{5}`$?* Both are fifths. How often do 2 pieces fit into 4 pieces? Twice. The bottom doesn't matter any more:

```math
\frac{4}{5} \div \frac{2}{5} = 4 \div 2 = 2
```

If the pieces are different, make them equal first. *How often does $`\frac{1}{6}`$ fit into $`\frac{2}{3}`$?* $`\frac{2}{3} = \frac{4}{6}`$, so 4 times.

> [!NOTE]
> **With the same bottom, divide the tops.**

It doesn't have to work out. *How often does $`\frac{3}{4}`$ fit into 2?* That's 3 quarters into 8 quarters: $`8 \div 3 = \frac{8}{3} = 2\frac{2}{3}`$.

What does the $`\frac{2}{3}`$ mean here? If you have 2 liters of paint, and one wall needs $`\frac{3}{4}`$ of a liter, you can paint 2 walls. Then $`\frac{1}{2}`$ liter is left. And that's enough for two thirds **of a wall**.

## Sharing a fraction

You can also divide a fraction by a whole number. Then it's sharing: $`\frac{6}{7} \div 3 = \frac{2}{7}`$. 6 pieces for 3 people, 2 each.

And $`\frac{1}{2} \div 3`$? Cut the half into 3 parts. 6 of them would make a whole, so each part is $`\frac{1}{6}`$.

> [!TIP]
> Type `3/(1/2)` ([try it](/math#3%2F%281%2F2%29)) with brackets. Without them, 3/1/2 is worked out from the left: 3 divided by 1, and then by 2.

## Practice

1. $`4 \div \frac{1}{2}`$
2. $`2 \div \frac{1}{5}`$
3. $`\frac{6}{7} \div \frac{2}{7}`$
4. $`\frac{3}{4} \div \frac{1}{8}`$
5. $`\frac{8}{9} \div 4`$
6. $`\frac{1}{3} \div 2`$
7. $`\frac{5}{6} \div \frac{1}{3}`$

Find the number:

8. You have 6 meters of ribbon, and each bow takes $`\frac{3}{4}`$ of a meter. How many bows can you make?
9. A tap fills $`\frac{1}{10}`$ of a tub in a minute. After how many minutes is the tub half full?

:::solution Answers
1. $`8`$. There are 2 halves in each whole one.
2. $`10`$: $`2 \times 5`$
3. $`3`$: $`6 \div 2`$
4. $`6`$, because $`\frac{3}{4} = \frac{6}{8}`$.
5. $`\frac{2}{9}`$: $`8 \div 4 = 2`$ pieces
6. $`\frac{1}{6}`$. Half of a third.
7. $`2\frac{1}{2}`$: $`\frac{5}{6} \div \frac{2}{6} = 5 \div 2`$
8. $`8`$: $`\frac{24}{4} \div \frac{3}{4} = 24 \div 3`$
9. $`5`$: $`\frac{1}{2} \div \frac{1}{10} = \frac{5}{10} \div \frac{1}{10}`$
:::

## Self-check

> [!CHECK]
> - What does 3 ÷ 1/2 ask?
> - When does dividing make a number larger?
> - What can you do if both fractions have the same bottom?

## Checkpoint

You know what it means to divide by a fraction. In [AR30](/tracks/arithmetic/ar30-turn-it-around), you find the fast way, and the reason behind the most famous rule about fractions.
