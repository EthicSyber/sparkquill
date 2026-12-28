---
title: "ST12: Move and stretch"
group: "Unit 1: Data"
summary: If all values move, the middle goes with them. The spread only cares about stretching.
---
## What you'll learn

- what adding a number to every value does
- what multiplying every value does
- how to change units without starting again

## Everybody gets 3 more

A teacher gives everybody 3 extra points. The whole list moves to the right by 3. So does the mean, and so does the median. But the distances between the values stay the same, and so the spread doesn't change at all.

Now everybody's points are doubled. The list gets stretched. The mean doubles, the median doubles, and the distances double, too.

```graph
alt: Eight dots above a number line, with one slider that stretches the list and one that moves it. Moving changes only the mean. Stretching changes both the mean and the standard deviation.
title: Every x becomes a·x + b
number line: -8..32
y: -0.8..1.5
slider a = 1 (0..3 step 0.5)
slider b = 0 (-6..4 step 1)
dots 2a + b, 4a + b, 4a + b, 4a + b, 5a + b, 5a + b, 7a + b, 9a + b
show "mean" = mean(2a + b, 4a + b, 4a + b, 4a + b, 5a + b, 5a + b, 7a + b, 9a + b)
show "standard deviation" = pstdev(2a + b, 4a + b, 4a + b, 4a + b, 5a + b, 5a + b, 7a + b, 9a + b)
```

| Every value | Mean, median, quartiles | Range, IQR, standard deviation | Variance |
|---|---|---|---|
| plus $`b`$ | plus $`b`$ | stays | stays |
| times $`a`$ | times $`a`$ | times $`\left\vert a\right\vert`$ | times $`a^2`$ |

So if every $`x`$ becomes $`y = a x + b`$:

```math
\bar{y} = a \bar{x} + b \qquad s_y = \left\vert a\right\vert \cdot s_x
```

## Why it's true

For the mean, look at the total. Adding $`b`$ to each of the $`n`$ values adds $`n \cdot b`$ to the total, so the mean goes up by $`b`$. Multiplying each value by $`a`$ multiplies the total by $`a`$.

For the spread, look at one distance from the mean:

```math
(a x + b) - (a \bar{x} + b) = a (x - \bar{x})
```

The $`b`$ cancels. Each distance is $`a`$ times as long, so each square is $`a^2`$ times as large. The root brings it back to $`\left\vert a\right\vert`$. The bars are there because a spread is never negative: mirrored data are spread just as wide.

## New units

*The mean temperature of a week is 5°C, with a standard deviation of 2°C. What's that in Fahrenheit?* The formula is $`F = 1.8 C + 32`$. So the mean is $`1.8 \cdot 5 + 32 = 41`$°F, and the standard deviation is $`1.8 \cdot 2 = 3.6`$°F. The 32 doesn't belong in the spread.

> [!PITFALL]
> A difference of 2°C is a difference of 3.6°F, and not of 35.6°F. When you change the unit of a distance, you only multiply.

> [!TIP]
> This saves work with awkward numbers. For the standard deviation of 1002, 1004 and 1009, take away 1000 first and work with 2, 4 and 9.

## Practice

A list has the mean 20, the median 18 and the standard deviation 4.

1. Everybody gets 5 more. What's the new mean?
2. Everybody gets 5 more. What's the new standard deviation?
3. Every value is multiplied by 3. What's the new median?
4. Every value is multiplied by 3. What's the new standard deviation?
5. Every value is multiplied by 3. What's the new variance?
6. Every $`x`$ becomes $`10 - 2x`$. What's the new mean?
7. Every $`x`$ becomes $`10 - 2x`$. What's the new standard deviation?

And two stories.

8. A trip takes 90 minutes on average, with a standard deviation of 12 minutes. What's the standard deviation in hours?
9. A taxi costs 4 dollars plus 2 dollars per kilometer. The trips have a mean of 6 kilometers and a standard deviation of 3 kilometers. What's the mean price, in dollars?

:::solution Answers
1. 25
2. 4
3. 54
4. 12
5. 144
6. $`-30`$
7. 8
8. 0.2
9. 16
:::

## Self-check

> [!CHECK]
> - Why doesn't adding a number change the spread?
> - What happens to the variance when all values double?
> - Why is there an absolute value in the rule for the standard deviation?

## Checkpoint

Move the mean to 0, and stretch until the standard deviation is 1. Then you can compare anything with anything: [ST13](/tracks/statistics/st13-how-unusual-is-that).
