---
title: "NM1: How wrong is it?"
group: "Unit 1: Rounding and errors"
summary: Being off by one meter can be a disaster or a miracle. It depends on what you measured.
---
## What you'll learn

- what the absolute error is
- what the relative error is, and why it's often the better one
- how to compare two errors

## Two ways to be off

You measure a table and get 2.01 meters. It's really 2 meters long. Somebody else measures the way from Rome to Paris, gets 1106.5 kilometers, and it's really 1105. Who did the better job?

The simplest way to compare: how far off are they?

> **The absolute error is the distance between your value and the true one: $`|a - t|`$.**

For the table, that's 0.01 meters. For the way to Paris, it's 1.5 kilometers, so 1500 meters. That looks bad. But 1500 meters on such a long way is hardly anything. So divide the error by the true value:

> **The relative error is the absolute error, divided by the size of the true value.**

```math
\text{table: } \frac{0.01}{2} = 0.005 = 0.5\%
```

```math
\text{Paris: } \frac{1.5}{1105} \approx 0.0014 = 0.14\%
```

The long way was measured more than three times as well.

## Which one do you need?

Ask what the number is **for**.

- If a door has to fit into a frame, only the absolute error counts: 5 millimeters too wide is 5 millimeters too wide.
- If you want to know how good a method, a scale or a computer is, take the relative error. It doesn't care whether you measure in meters or in miles.

The relative error is the one a computer thinks in. Its rounding is always off by about the same **part** of a number, whether the number is huge or tiny.

## Three famous stand-ins for pi

| Value | Absolute error | Relative error |
|---|---|---|
| 3 | 0.14 | 4.5% |
| 3.14 | 0.0016 | 0.05% |
| $`\frac{22}{7}`$ | 0.0013 | 0.04% |

So $`\frac{22}{7}`$, which was already known to Archimedes, beats 3.14 by a little.

> [!PITFALL]
> If the true value is 0, there's no relative error, because you'd have to divide by 0. Close to 0, it can get enormous: 0.001 instead of 0.0001 is off by only 0.0009, but by 900%.

## If you don't know the truth

Mostly, you don't know the true value. Otherwise, you wouldn't calculate. Then you look for a **bound**: a number that the error can't be larger than. "The table is 2.01 meters, give or take 1 centimeter" is a full answer. "The table is 2.01 meters" is only half of one.

> [!TIP]
> `offby(3.14, pi)` ([try it](/math#offby%283.14%2C%20pi%29)) shows every kind of error at once. `relerror(22/7, pi)` ([try it](/math#relerror%2822%2F7%2C%20pi%29)) gives only the relative one.

## Practice

1. You estimate 48 people in a room, and there are 50. What's the absolute error?
2. What's the relative error, in percent?
3. A scale shows 1020 grams for a kilogram. What's the relative error, in percent?
4. A value is 0.03, and the true one is 0.02. What's the relative error, in percent?
5. A value is 300, and the true one is 200. What's the relative error, in percent?
6. A clock is slow by 6 minutes every day. A day has 1440 minutes. What's the relative error, rounded to 3 places after the point?
7. A scale is right up to 2% of the true weight. What's the largest absolute error for 5 kilograms, in kilograms?
8. A screw is 8 millimeters thick, give or take 0.1 millimeters. What's the largest thickness?
9. Which error doesn't change if you measure in centimeters instead of meters?

:::solution Answers
1. $`2`$. $`50 - 48`$
2. $`4`$ percent. $`\frac{2}{50} = 0.04`$
3. $`2`$ percent. $`\frac{20}{1000} = 0.02`$
4. $`50`$ percent. $`\frac{0.01}{0.02} = 0.5`$
5. $`50`$ percent. A much larger absolute error, but the same relative one
6. $`0.004`$. $`\frac{6}{1440} \approx 0.004`$
7. $`0.1`$. $`0.02 \cdot 5`$
8. $`8.1`$. $`8 + 0.1`$
9. The relative error. The unit is in the top and in the bottom, so it cancels.
:::

## Self-check

> [!CHECK]
> - What's the difference between the two errors?
> - When does the absolute error count more?
> - Why does "give or take" belong to an answer?

## Checkpoint

Errors have a size now. There's a much older way to say how good a number is: by how many digits you write. [NM2](/tracks/numerical-methods/nm02-digits-that-count).
