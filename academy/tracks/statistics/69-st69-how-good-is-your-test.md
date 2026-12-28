---
title: "ST69: How good is your test?"
group: "Unit 5: Tests"
summary: A test that can't find anything doesn't find anything.
---
## What you'll learn

- what the power of a test is
- which four things decide about it
- how to plan the number of values you need

## What the test can see

A new running shoe is supposed to make people faster. In truth, it makes them 2 seconds faster on a lap. The times vary with a standard deviation of 6 seconds. You test 36 people. Will you notice?

> **The power of a test is the chance that it finds an effect that's really there.**

It's the opposite of a miss: $`1 - \beta`$. So how large is it here?

The standard error is $`\frac{6}{\sqrt{36}} = 1`$. With a line at 5%, a result counts if it's at least 1.96 standard errors from 0. The true effect is 2, so your results spread around 2, with a standard error of 1. What part of that bell curve is beyond the line?

```math
P(Z > 1.96 - 2) = P(Z > -0.04) \approx 0.516
```

About one half. You run a whole study, and it's a coin toss if you find the effect. And if you don't, you'll say "the shoe doesn't work", and be wrong.

```graph
alt: Two bell curves. One around 0 for no effect, the other one around the true effect, which a slider moves. The part of the second curve beyond 1.96 is filled. That's the power.
title: The effect in standard errors, and the power
x: -4..7
y: -0.035..0.48
slider d = 2 (0..5 step 0.1)
bell 0, 1
bell d, 1 from 1.96 to 20 "Power"
dashed segment (1.96, 0) (1.96, 0.42)
text (1.96, 0.445) "the line"
```

At $`d = 0`$, there's no effect, and only the 2.5% on this side are left. At $`d = 2.8`$, you've got 80%.

## Four things that help

| You change | The power |
|---|---|
| a larger effect | goes up |
| more values | goes up |
| less spread, by measuring better | goes up |
| a stricter line | goes **down** |

You can't choose the size of the effect. But you can choose how many people you ask, and how carefully you measure.

## How many do you need?

Most people plan for a power of 80%. The picture shows how: the effect must be 2.8 standard errors away from 0. That's 1.96 for the line, and 0.84 more, because 80% of a bell curve are to the right of $`z = -0.84`$.

So the effect $`d`$ has to be 2.8 times $`\frac{\sigma}{\sqrt{n}}`$. Solve that for $`n`$:

```math
n = \left( \frac{2.8 \cdot \sigma}{d} \right)^2
```

For the shoe:

```math
\left( \frac{2.8 \cdot 6}{2} \right)^2 = 70.56
```

So you need 71 people, and not 36. If the shoe only saves 1 second, you need four times as many: 283. **Half the effect needs four times the data.** You know this square from [ST57](/tracks/statistics/st57-how-many-do-you-need).

> [!PITFALL]
> A small study found nothing? Ask for its power. A test with a power of 20% misses four of five real effects. "We found no danger" can mean "we could hardly have found one".

> [!PITFALL]
> The other side of it: if a weak test does find something, the effect looks larger than it is. Only the lucky, exaggerated results made it over the line.

> [!TIP]
> [`testsize(2, 6, 0.8)`](/math#testsize%282%2C%206%2C%200.8%29) plans a study: effect, spread, power. [`testpower(2, 6, 36)`](/math#testpower%282%2C%206%2C%2036%29) tells you how good a planned one is. Use them **before** you collect the data.

## Practice

1. A test misses a real effect with the chance 0.3. What's its power?
2. You ask twice as many people. Does the power go up or down?
3. You test at 1%, and not at 5%. Does the power go up or down?

An effect of 5 points is what you're looking for. The standard deviation is 15.

4. You ask 36 people. How many standard errors is the effect?
5. How many people do you need for that effect if the spread is only 10? Use the formula with 2.8, and round up.
6. You want to find an effect of 2.5 points, with a spread of 10. How many people do you need? Round up.

Think it through.

7. The effect is exactly 1.96 standard errors. What's the power, about?
8. The effect is 2.8. How large may the standard error be if you want a power of 80%?
9. A study with 12 people finds "no significant risk". Does that prove that there's no risk?

:::solution Answers
1. 0.7
2. Up
3. Down
4. 2
5. 32
6. 126
7. 0.5
8. 1
9. No
:::

## Self-check

> [!CHECK]
> - What's the power of a test?
> - Name three ways to get more power.
> - Why does half the effect need four times the data?

## Checkpoint

You know all the parts of a test now. Time to use them on real questions. [ST70](/tracks/statistics/st70-testing-a-share).
