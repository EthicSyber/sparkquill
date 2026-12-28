---
title: "AR17: A number between numbers"
group: "Unit 2: Fractions"
summary: A fraction is one number with a place of its own on the number line, and it's the answer to a division.
---
## What you'll learn

- where a fraction lies on the number line
- why $`\frac{3}{4}`$ is the same as $`3 \div 4`$
- how whole numbers are fractions, too

## One number, not two

You see two numbers in $`\frac{3}{4}`$, but it's a single one, just as 27 isn't "a 2 and a 7". And every number has a place on the number line.

Where's $`\frac{3}{4}`$? Take the way from 0 to 1, cut it into 4 equal steps, and go 3 of them.

```graph
alt: A number line from 0 to 1. Three jumps of one quarter each lead from 0 to 3/4.
number line: 0..1
y: -0.9..1.1
xstep: 0.25
curve (0.125 + 0.125cos(t), 0.4sin(t)) for t in 0..pi
text (0.125, 0.7) "1/4"
curve (0.375 + 0.125cos(t), 0.4sin(t)) for t in 0..pi
text (0.375, 0.7) "1/4"
curve (0.625 + 0.125cos(t), 0.4sin(t)) for t in 0..pi
text (0.625, 0.7) "1/4"
point (0, 0)
point (0.25, 0)
point (0.5, 0)
point (0.75, 0)
```

> [!NOTE]
> To find a fraction on the number line, cut each step from one whole number to the next into as many parts as the bottom says. Then go as many parts as the top says, starting at 0.

You can go further than 1. $`\frac{5}{4}`$ is five of these steps, so it's one step behind 1.

Now you see that the numbers on the line aren't alone. Between 0 and 1, there are halves, thirds, quarters, and as many others as you like. Between any two fractions, there's always another one.

## A fraction is a division

3 cookies, 4 children: that was $`3 \div 4`$, and each child got $`\frac{3}{4}`$ of a cookie. This isn't a coincidence.

> [!NOTE]
> ```math
> 3 \div 4 = \frac{3}{4}
> ```
> The bar of a fraction means "divided by". So with fractions, **every division works out**, except the one by 0.

Why? Cut each of the 3 cookies into 4 parts, and take one part of every cookie. You have 3 parts, and they're all quarters.

In [AR13](/tracks/arithmetic/ar13-what-comes-first), you already used the long bar for a division. Now you know why it's the same sign: it's the same thing.

*2 liters of juice for 5 people: how much does each one get?* $`2 \div 5 = \frac{2}{5}`$ of a liter. No calculation, only a different way to write it.

*7 meters of ribbon, cut into 3 pieces of the same length?* Each one is $`\frac{7}{3}`$ meters long. You could also say "2, rest 1". But a rest of 1 meter doesn't tell you what to do with it. The fraction does: it cuts the rest, too.

## Whole numbers in disguise

$`\frac{8}{4}`$ is $`8 \div 4`$, so it's 2. Eight quarters are two whole ones.

It works the other way, too: every whole number is a fraction. $`5 = \frac{5}{1}`$, because dividing by 1 changes nothing. But also $`5 = \frac{10}{2}`$ and $`5 = \frac{15}{3}`$.

| Fraction | As a division | Number |
|---|---|---|
| 12/3 | 12 ÷ 3 | 4 |
| 7/7 | 7 ÷ 7 | 1 |
| 6/1 | 6 ÷ 1 | 6 |
| 0/5 | 0 ÷ 5 | 0 |

> [!PITFALL]
> 0 at the top is fine: no parts at all, so $`\frac{0}{5} = 0`$. But 0 at the **bottom** doesn't exist. You can't cut a cake into 0 parts, and you can't divide by 0.

> [!TIP]
> `12/3` ([try it](/math#12%2F3)) shows that a fraction can be a whole number.

## Practice

Write it as a fraction or as a whole number:

1. $`5 \div 8`$
2. $`\frac{15}{5}`$
3. 4 pizzas are shared by 7 friends. How much pizza does each one get?
4. $`\frac{9}{9}`$
5. You go 2 steps of one fifth each on the number line, starting at 0. Where are you?
6. The way from 0 to 1 is cut into 6 equal parts. Which number is one part before 1?
7. How many quarters are there in 3?
8. Which number is missing? $`4 = \frac{\square}{5}`$
9. A rope of 10 meters is cut into 4 equal pieces, and a rope of 9 meters is, too. How long is a piece of the second rope?

:::solution Answers
1. $`\frac{5}{8}`$
2. $`3`$, because $`15 \div 5 = 3`$.
3. $`\frac{4}{7}`$ of a pizza: $`4 \div 7`$
4. $`1`$
5. $`\frac{2}{5}`$
6. $`\frac{5}{6}`$. The 1 is $`\frac{6}{6}`$, and you take one sixth away.
7. $`12`$: 4 for each whole one, so $`3 \times 4`$.
8. $`20`$: $`20 \div 5 = 4`$
9. $`\frac{9}{4}`$ meters: $`9 \div 4`$. The first rope doesn't matter.
:::

## Self-check

> [!CHECK]
> - How do you find 5/6 on the number line?
> - Why is 3 ÷ 4 the same as three quarters?
> - Why can 0 be at the top, but not at the bottom?

## Checkpoint

A fraction is a number and a division at the same time. In [AR18](/tracks/arithmetic/ar18-more-than-one-whole), you look at the ones that are larger than 1.
