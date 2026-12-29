---
title: "NM34: One more point"
group: "Unit 3: Curves through points"
summary: Newton's differences grow with your data, and no work is lost.
---
## What you'll learn

- how to fill in a table of divided differences
- how to read a polynomial from its first row
- why a new point only costs one more term

## Build it up

Start with one point, $`(0, 1)`$. The curve $`p(x) = 1`$ goes through it. Now $`(1, 3)`$ comes in. Add something that's **0 at the old place**, so that the old point stays right:

```math
p(x) = 1 + 2x
```

Then $`(2, 2)`$ comes in. The new term has to be 0 at 0 and at 1, so it's a number times $`x(x - 1)`$. At 2, the line says 5, but you need 2. So the number times $`2 \cdot 1`$ must be $`-3`$:

```math
p(x) = 1 + 2x - \frac{3}{2}x(x - 1)
```

That's the parabola from [NM33](/tracks/numerical-methods/nm33-everyone-gets-a-turn), only written in another way. This is the **Newton form**. Each new point adds one term, and nothing that you had before changes.

## A table finds the numbers

The numbers 1, 2 and $`-\frac{3}{2}`$ come from a table. Each entry is the difference of two neighbors in the column before, divided by the distance of the outer places:

| $`x`$ | $`y`$ | Step 1 | Step 2 | Step 3 |
|---|---|---|---|---|
| 0 | $`1`$ | $`2`$ | $`-\frac{3}{2}`$ | $`\frac{3}{2}`$ |
| 1 | 3 | $`-1`$ | $`3`$ | |
| 2 | 2 | $`5`$ | | |
| 3 | 7 | | | |

- **Step 1** has slopes: $`\frac{3 - 1}{1 - 0} = 2`$, then $`\frac{2 - 3}{2 - 1} = -1`$, then $`\frac{7 - 2}{3 - 2} = 5`$.
- **Step 2** has slopes of slopes: $`\frac{-1 - 2}{2 - 0} = -\frac{3}{2}`$, and $`\frac{5 - (-1)}{3 - 1} = 3`$.
- **Step 3**: $`\frac{3 - (-\frac{3}{2})}{3 - 0} = \frac{3}{2}`$.

These numbers are called **divided differences**. You need the first row:

```math
p(x) = 1 + 2x - \frac{3}{2}x(x - 1) + \frac{3}{2}x(x - 1)(x - 2)
```

```graph
alt: The parabola through the points (0, 1), (1, 3) and (2, 2), dashed, and the cubic that also goes through (3, 7).
title: A new point adds a new term
x: -0.6..3.4
y: -4..8
xstep: 1
ystep: 2
y = 1 + 2x - 3/2*x*(x - 1) + 3/2*x*(x - 1)(x - 2) for x in -0.4..3.1
dashed curve (t, 1 + 2t - 3/2*t*(t - 1)) for t in -0.5..3.2
point (0, 1)
point (1, 3)
point (2, 2)
point (3, 7) "new"
```

The point $`(3, 7)`$ added one row at the bottom and one number to each column. The old table is still good.

## Cheap to work out

To find a value, take out the common factors, as in [NM14](/tracks/numerical-methods/nm14-fewer-steps):

```math
p(x) = 1 + x \cdot \left(2 + (x - 1) \cdot \left(-\frac{3}{2} + (x - 2) \cdot \frac{3}{2}\right)\right)
```

Start on the inside. With $`n`$ points, you need only $`n - 1`$ multiplications.

## What a zero in the table says

Take $`y = x^2`$ at the places 1, 2, 4 and 7. Step 1 gives 3, 6 and 11. Step 2 gives $`\frac{6 - 3}{4 - 1} = 1`$ and $`\frac{11 - 6}{7 - 2} = 1`$. Step 3 is 0. The table has found out by itself that it's a parabola: from here on, there's nothing to add.

> [!PITFALL]
> Divide by the distance of the **outer** places. In step 2, that's a reach over three points, not over two.

> [!TIP]
> `divided([0, 1], [1, 3], [2, 2], [3, 7])` ([try it](/math#divided%28%5B0%2C%201%5D%2C%20%5B1%2C%203%5D%2C%20%5B2%2C%202%5D%2C%20%5B3%2C%207%5D%29)) makes the whole table.

## Practice

Take the points $`(1, 2)`$, $`(2, 5)`$ and $`(4, 1)`$.

1. What's the first number in step 1?
2. What's the second one?
3. What's the number in step 2? Write a fraction.
4. What's the curve worth at 3? Write a fraction.
5. $`p(x) = 4 + 2(x - 1) + 3(x - 1)(x - 2)`$. What's $`p(1)`$?
6. And $`p(3)`$?
7. For $`y = x^2`$, what does step 1 give for the places 2 and 5?
8. What does step 2 give for $`y = x^2`$ at 1, 2 and 5?
9. You have a Newton form for four points. A fifth point comes in. How many of the old numbers change?

:::solution Answers
1. $`3`$. $`\frac{5 - 2}{2 - 1}`$
2. $`-2`$. $`\frac{1 - 5}{4 - 2}`$
3. $`-\frac{5}{3}`$. $`\frac{-2 - 3}{4 - 1}`$
4. $`\frac{14}{3}`$. $`2 + 3 \cdot 2 - \frac{5}{3} \cdot 2 \cdot 1`$
5. $`4`$. Both other terms are 0.
6. $`14`$. $`4 + 4 + 6`$
7. $`7`$. $`\frac{25 - 4}{5 - 2}`$
8. $`1`$. $`\frac{7 - 3}{5 - 1}`$
9. $`0`$. There's only one new number.
:::

## Self-check

> [!CHECK]
> - Why is each new term 0 at all the old places?
> - Which places do you use for the division in step 3?
> - What does it mean if a whole column is 0?

## Checkpoint

You can let a curve grow point by point. Often, you don't need the curve at all, only one single value of it. Then there's an even shorter way, and it tells you how good the value is. [NM35](/tracks/numerical-methods/nm35-no-formula-needed).
