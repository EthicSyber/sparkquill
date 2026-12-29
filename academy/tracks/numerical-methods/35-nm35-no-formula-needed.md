---
title: "NM35: No formula needed"
group: "Unit 3: Curves through points"
summary: Neville's table mixes two guesses into a better one, again and again.
---
## What you'll learn

- how to find one value of the curve without its formula
- how to see from the table how good it is
- how to find a zero by reading backwards

## Two guesses, one better guess

Take the points $`(0, 1)`$, $`(1, 3)`$ and $`(2, 2)`$ once more. You only want to know the value at $`x = 1.5`$.

The line through the first two points says 4. The line through the last two says 2.5. Whom do you trust? The first line knows the place 0, but not 2. The second one knows 2, but not 0. And 1.5 is $`\frac{3}{4}`$ of the way from 0 to 2. So trust the second one more:

```math
\frac{1}{4} \cdot 4 + \frac{3}{4} \cdot 2.5 = 2.875
```

```graph
alt: A dashed line through (0, 1) and (1, 3) and another one through (1, 3) and (2, 2). At 1.5, they are at 4 and at 2.5. The parabola through all three points is in between, at 2.875.
title: Two lines, and a mix of them
x: -0.3..2.5
y: 0..5
xstep: 1
ystep: 1
y = 1 + 7/2*x - 3/2*x^2 for x in -0.2..2.4
dashed line (0, 1) (1.9, 4.8)
dashed line (0.4, 3.6) (2.4, 1.6)
point (0, 1)
point (1, 3)
point (2, 2)
hollow point (1.5, 4)
hollow point (1.5, 2.5)
point (1.5, 2.875) "2.875"
```

That's exactly the value of the parabola through all three points. It's linear interpolation once more. But this time, you don't mix two measurements. You mix two guesses.

## The table

| $`x`$ | $`y`$ | 2 points | 3 points |
|---|---|---|---|
| 0 | 1 | 4 | **2.875** |
| 1 | 3 | 2.5 | |
| 2 | 2 | | |

Each entry is a value at 1.5 of a curve through more and more points. If you mix the guesses $`A`$ and $`B`$, where $`A`$ starts at the place $`a`$ and $`B`$ ends at the place $`b`$, you get

```math
\frac{(b - x) \cdot A + (x - a) \cdot B}{b - a}
```

This is called **Neville's method**. With one more point, you add one more row.

## How good is it?

You get a gift with it. Look along the first row: 1, then 4, then 2.875. The last point moved the value by 1.125. That's a lot. So don't trust this value too much.

If you watch the row settle down, such as 0.68194, 0.68215, 0.68217, you know which digits you can believe. That isn't a proof, but it's a good hint, and you get it for free.

## Read it backwards

You know $`f(x) = x^3 + x - 1`$ from [NM17](/tracks/numerical-methods/nm17-cut-it-in-half). Here are three of its values:

| $`x`$ | 0.6 | 0.7 | 0.8 |
|---|---|---|---|
| $`f(x)`$ | $`-0.184`$ | $`0.043`$ | $`0.312`$ |

Where is it 0? Swap the columns. Now $`x`$ is the value, and it depends on $`f`$. Ask the table for the value at 0:

| $`f`$ | $`x`$ | 2 points | 3 points |
|---|---|---|---|
| $`-0.184`$ | 0.6 | 0.68106 | **0.68215** |
| 0.043 | 0.7 | 0.68401 | |
| 0.312 | 0.8 | | |

The zero is at 0.68233. Three values and three mixes brought you there, without a single new value of the function. This is called **inverse interpolation**. It's one of the tricks inside of the best programs for zeros.

> [!PITFALL]
> Reading backwards only works if no value comes up twice. The curve has to rise all the way or fall all the way between the points.

> [!TIP]
> `neville(1.5, [0, 1], [1, 3], [2, 2])` ([try it](/math#neville%281.5%2C%20%5B0%2C%201%5D%2C%20%5B1%2C%203%5D%2C%20%5B2%2C%202%5D%29)) shows the table. `neville(0, [-0.184, 0.6], [0.043, 0.7], [0.312, 0.8])` ([try it](/math#neville%280%2C%20%5B-0.184%2C%200.6%5D%2C%20%5B0.043%2C%200.7%5D%2C%20%5B0.312%2C%200.8%5D%29)) reads backwards.

## Practice

Take the points $`(0, 2)`$, $`(2, 6)`$ and $`(4, 0)`$, and the place $`x = 1`$.

1. What does the line through the first two points say?
2. What does the line through the last two say?
3. How much of the way from 0 to 4 is behind you at 1? Write a fraction.
4. Mix the two guesses. What's the value of the curve?
5. By how much did the third point move the value?
6. Four points make a table. How many numbers do you have to work out, not counting $`x`$ and $`y`$?
7. What does the curve say at $`x = 2`$?
8. $`f(1) = -2`$ and $`f(3) = 4`$. Swap the columns, and guess where the zero is. Write a fraction.
9. Can you read backwards with the points $`(-1, 1)`$, $`(0, 0)`$ and $`(1, 1)`$?

:::solution Answers
1. $`4`$. That's halfway from 2 to 6.
2. $`9`$. It falls by 3 per step, and 1 is one step before 2.
3. $`\frac{1}{4}`$.
4. $`5.25`$. $`\frac{3}{4} \cdot 4 + \frac{1}{4} \cdot 9`$
5. $`1.25`$. From 4 to 5.25
6. $`6`$. Three, then two, then one
7. $`6`$. That's one of the points.
8. $`\frac{5}{3}`$. $`-2`$ to 4 is 6, and 0 is $`\frac{1}{3}`$ of the way. So it's $`1 + \frac{1}{3} \cdot 2`$.
9. No. The value 1 comes up twice.
:::

## Self-check

> [!CHECK]
> - Which guess counts more in the mix, and why?
> - How do you see in the table that a value has settled down?
> - When can't you swap the columns?

## Checkpoint

The table gives you a feeling for the error. But if the points come from a function that you know a bit about, you can say more. You can promise that the error isn't larger than a certain number. [NM36](/tracks/numerical-methods/nm36-how-far-off-in-between).
