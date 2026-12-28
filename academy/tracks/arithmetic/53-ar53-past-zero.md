---
title: "AR53: Past zero"
group: "Unit 4: Negative numbers"
summary: Take away more than there is, and end up on the other side.
---
## What you'll learn

- how to subtract a larger number from a smaller one
- how to subtract from a negative number
- why it matters which number comes first

## More than you have

"You can't do 3 minus 8." Maybe somebody told you that once. With cookies, it's true. With money or temperatures, it isn't: at 3 degrees, it can easily get 8 degrees colder.

```graph
alt: A number line from -6 to 4. A jump of 3 to the left leads from 3 to 0, and another one of 5 to -5.
number line: -6..4
y: -0.9..1.6
xstep: 1
curve (1.5 + 1.5cos(t), 0.9sin(t)) for t in 0..pi
text (1.5, 1.2) "-3"
curve (-2.5 + 2.5cos(t), 0.9sin(t)) for t in 0..pi
text (-2.5, 1.2) "-5"
point (3, 0)
point (0, 0)
point (-5, 0)
```

3 steps to 0, and the other 5 below zero: $`3 - 8 = -5`$.

> [!NOTE]
> To subtract a larger number from a smaller one, **swap them, subtract, and put a minus in front**.

*$`35 - 80`$:* $`80 - 35 = 45`$, so it's $`-45`$. That's what you do on paper, too, because columns can't go below zero.

## The order matters

With plus, you may swap: $`3 + 8 = 8 + 3`$. With minus, you get the opposite: $`8 - 3 = 5`$, and $`3 - 8 = -5`$. The distance is the same, but the direction is turned around.

## From the left even further left

*$`-4 - 7`$:* you're already below zero, and you go further down. 4 below, and then 7 more: $`-11`$.

It's a debt of 4 and one more expense of 7. So this is an *adding* of amounts, although there are only minus signs.

> [!PITFALL]
> $`-4 - 7`$ isn't $`-3`$ and it isn't 11. You start at $`-4`$ and go to the **left**. It gets even colder.

| Calculation | In words | Answer |
|---|---|---|
| 7 - 4 | 7 degrees, 4 colder | 3 |
| 4 - 7 | 4 degrees, 7 colder | -3 |
| -4 + 7 | -4 degrees, 7 warmer | 3 |
| -4 - 7 | -4 degrees, 7 colder | -11 |

These four look alike. Read them as weather, and you'll never mix them up.

> [!TIP]
> `walk(3 - 8)` ([try it](/math#walk%283%20-%208%29)) shows the way, and `column(35 - 80)` ([try it](/math#column%2835%20-%2080%29)) writes it below each other.

## Practice

1. $`5 - 9`$
2. $`0 - 6`$
3. $`-3 - 5`$
4. $`20 - 75`$
5. $`-48 - 12`$
6. $`100 - 101`$
7. $`2.5 - 4`$
8. Which number is missing? $`6 - \square = -2`$

Find the number:

9. Your account shows 45 euros, and you pay with your card for shoes that cost 80 euros. What does it show then?

:::solution Answers
1. $`-4`$
2. $`-6`$
3. $`-8`$
4. $`-55`$: $`75 - 20`$, with a minus
5. $`-60`$
6. $`-1`$
7. $`-1.5`$
8. $`8`$: 6 steps to 0, and 2 more
9. $`-35`$: $`45 - 80`$
:::

## Self-check

> [!CHECK]
> - How do 9 - 4 and 4 - 9 belong together?
> - Why is -4 - 7 not -3?
> - What does "-2 degrees, and 6 degrees colder" look like as a calculation?

## Checkpoint

Taking away makes a number smaller. Always? In [AR54](/tracks/arithmetic/ar54-take-away-a-debt), you take away a debt, and somebody is happy.
