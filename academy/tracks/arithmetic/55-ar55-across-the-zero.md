---
title: "AR55: Across the zero"
group: "Unit 4: Negative numbers"
summary: Find the distance between two numbers, from the warmest day to the coldest night.
---
## What you'll learn

- how to find the distance between two numbers
- how to work out a change
- why there's a trap in the calendar

## How large is the difference?

At noon, it's 6 degrees, and at night, $`-9`$ degrees. How large is the difference?

```graph
alt: A number line from -10 to 8. A jump of 9 leads from -9 to 0, and one of 6 from 0 to 6.
number line: -10..8
y: -0.9..1.6
xstep: 2
curve (-4.5 + 4.5cos(t), 0.9sin(t)) for t in 0..pi
text (-4.5, 1.2) "9"
curve (3 + 3cos(t), 0.9sin(t)) for t in 0..pi
text (3, 1.2) "6"
point (-9, 0)
point (0, 0)
point (6, 0)
```

9 steps to zero, and 6 steps on the other side: 15 degrees. As a calculation:

```math
6 - (-9) = 6 + 9 = 15
```

> [!NOTE]
> The distance between two numbers is **the larger one minus the smaller one**.
>
> If 0 is in between, you add the two distances from 0. If both are on the same side, you subtract them.

*From $`-3`$ to $`-10`$:* both are below zero. $`-3 - (-10) = -3 + 10 = 7`$. Or simply $`10 - 3 = 7`$.

If you're not sure which one is larger, subtract in any order, and drop the minus: $`|-10 - (-3)| = |-7| = 7`$. That's what the bars from [AR50](/tracks/arithmetic/ar50-how-far-from-zero) are for.

## How did it change?

A **change** has a direction. It's always **new minus old**:

- From $`-9`$ to 6: $`6 - (-9) = 15`$. It got 15 degrees warmer.
- From 6 to $`-9`$: $`-9 - 6 = -15`$. It got 15 degrees colder.
- From $`-4`$ to $`-1`$: $`-1 - (-4) = 3`$. Still cold, but 3 degrees warmer.

| Old | New | Change |
|---|---|---|
| 5 | 12 | 7 |
| 5 | -2 | -7 |
| -8 | -3 | 5 |
| -3 | -8 | -5 |

## Up and down

The top of a cliff is 35 m above the sea, and the ground of the sea in front of it is at $`-18`$ m. From the top to the ground, that's $`35 - (-18) = 53`$ m.

> [!PITFALL]
> **There's no year 0.** After the year 1 BC came the year 1 AD. So from 10 BC to 10 AD, it's not 20 years but 19. The calendar isn't a number line, because a step is missing.

> [!TIP]
> `howfar(-9, 6)` ([try it](/math#howfar%28-9%2C%206%29)) measures the way, no matter which number comes first.

## Practice

How far are they apart?

1. $`-4`$ and 7
2. $`-12`$ and $`-5`$
3. 0 and $`-8`$
4. $`-2.5`$ and 1.5

How large is the change? Write a minus if it goes down.

5. From $`-6`$ to 2
6. From 3 to $`-5`$
7. From $`-7`$ to $`-11`$

Find the number:

8. An elevator goes from level $`-3`$ to floor 9. How many floors does it go up?
9. After a change of $`-8`$ degrees, it's $`-3`$ degrees. What was it before?

:::solution Answers
1. $`11`$: $`4 + 7`$
2. $`7`$: $`12 - 5`$
3. $`8`$
4. $`4`$: $`2.5 + 1.5`$
5. $`8`$: $`2 - (-6)`$
6. $`-8`$: $`-5 - 3`$
7. $`-4`$: $`-11 - (-7) = -11 + 7`$
8. $`12`$: $`9 - (-3)`$
9. $`5`$: $`5 - 8 = -3`$
:::

## Self-check

> [!CHECK]
> - When do you add the distances from 0?
> - Which one comes first in a change, the old or the new number?
> - Why is the calendar no number line?

## Checkpoint

One plus or minus at a time is easy now. In [AR56](/tracks/arithmetic/ar56-a-row-of-signs), there's a whole row of them.
