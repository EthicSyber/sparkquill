---
title: "NM50: More neighbors"
group: "Unit 4: Slopes and areas from numbers"
summary: With more values, you can build your own formulas for slopes, and they're even better.
---
## What you'll learn

- how to find how much each neighbor counts
- how good the formula with five places is
- when more neighbors don't help

## Let the powers decide

You want a formula for the slope at 0 from the values at $`-1`$, 0 and 1:

```math
f'(0) \approx a \cdot f(-1) + b \cdot f(0) + c \cdot f(1)
```

Which numbers $`a`$, $`b`$ and $`c`$ are right? Ask for something simple: the formula has to be **exact for 1, for $`x`$ and for $`x^2`$**. That gives three equations.

| Function | True slope at 0 | The formula says |
|---|---|---|
| $`1`$ | $`0`$ | $`a + b + c`$ |
| $`x`$ | $`1`$ | $`-a + c`$ |
| $`x^2`$ | $`0`$ | $`a + c`$ |

The last two lines give $`c = \frac{1}{2}`$ and $`a = -\frac{1}{2}`$, and then the first one gives $`b = 0`$. That's the formula with both sides from [NM48](/tracks/numerical-methods/nm48-look-both-ways). The middle doesn't count at all.

If the formula is right for 1, $`x`$ and $`x^2`$, it's right for all their mixes, so for every parabola. A list of such numbers is called a **stencil**. You put it on your row of values and move it along.

## Five places

With the places −2, −1, 0, 1, 2, you can be right up to $`x^4`$. Five equations give

```math
f'(x) \approx \frac{f(x - 2h) - 8f(x - h) + 8f(x + h) - f(x + 2h)}{12h}
```

The near neighbors count a lot, and the far ones count a little, with the opposite sign. They correct the error of the near ones. For $`\sin x`$ at 1 with $`h = 0.1`$:

| Formula | Error |
|---|---|
| Ahead | $`0.0429`$ |
| Both sides | $`0.0009`$ |
| Five places | $`0.0000018`$ |

This formula has the order 4. Half the step leaves only a sixteenth of the error.

## The same for the bend

Ask for the second derivative instead. The true values at 0 are then 0 for 1 and for $`x`$, and 2 for $`x^2`$. The three equations give **1, −2, 1**, just as in [NM49](/tracks/numerical-methods/nm49-the-bend-from-three-points). You can find a stencil for every derivative and for any places you like.

> **With $`n`$ places, you can be exact for all polynomials up to the degree $`n - 1`$.** Sometimes, you get one more for free, because the places are the same on both sides.

## When more doesn't help

- The function has to be smooth over **all** places. If there's a corner two steps away, the far neighbor tells you about another part of the curve.
- If the values have noise, a higher order doesn't remove it.
- At the edge of a table, some neighbors don't exist. That's the next lesson.

It's the same warning as in [NM37](/tracks/numerical-methods/nm37-more-points-more-trouble): a formula with a high degree isn't always better.

> [!NOTE]
> For the slope of a flat line, every formula has to say 0. So the numbers of a stencil for a derivative always add up to 0. That's a quick check.

> [!TIP]
> `stencil([-2, -1, 0, 1, 2], 1)` ([try it](/math#stencil%28%5B-2%2C%20-1%2C%200%2C%201%2C%202%5D%2C%201%29)) works out the numbers for you. The second value says which derivative you want.

## Practice

1. $`f`$ is 3, 5, 0, 7 and 9 at the places $`-2`$ to 2, with the step 1. What does the formula with five places say? Write a fraction.
2. $`f(x) = x^4`$ at 0 with the step 1. What does it say?
3. $`f(x) = x`$ with the step 1. What does it say?
4. What do the numbers 1, −8, 0, 8, −1 add up to?
5. You want a stencil with the places 0 and 1 for the slope. How much does the value at 1 count?
6. And the value at 0?
7. An error of the order 4 is 0.0032. You halve the step. What's left?
8. You have 6 different places. Up to which degree can you make the formula exact for sure?
9. A stencil has the numbers $`-\frac{11}{6}`$, 3, $`-\frac{3}{2}`$ and one more. What's the last one? Write a fraction.

:::solution Answers
1. $`\frac{5}{6}`$. $`\frac{3 - 40 + 56 - 9}{12} = \frac{10}{12}`$
2. $`0`$. $`16 - 8 + 8 - 16`$
3. $`1`$. $`\frac{-2 + 8 + 8 - 2}{12}`$
4. $`0`$.
5. $`1`$. It's the step ahead.
6. $`-1`$.
7. $`0.0002`$. A sixteenth
8. $`5`$. One less than the number of places
9. $`\frac{1}{3}`$. They have to add up to 0.
:::

## Self-check

> [!CHECK]
> - How do you find the numbers of a stencil?
> - Why do they add up to 0?
> - When is a wide stencil a bad idea?

## Checkpoint

The best formulas need neighbors on both sides. But the first and the last value of a table have only one side. And today's value has no tomorrow yet. [NM51](/tracks/numerical-methods/nm51-at-the-edge).
