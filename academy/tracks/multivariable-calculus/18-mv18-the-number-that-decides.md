---
title: "MV18: The number that decides"
group: "Unit 2: Peaks and valleys"
summary: Three second derivatives make one number, and its sign tells peak, valley and pass apart.
---
## What you'll learn

- how to calculate the number $`D`$
- how to read it, together with $`f_{xx}`$
- how to classify every level place of a function

## The test

With curves, the second derivative decided: $`f'' > 0`$ bends up, so it's a valley ([CA18](/tracks/calculus/ca18-which-way-it-bends)). With two letters, there are three second derivatives ([MV6](/tracks/multivariable-calculus/mv06-slopes-of-slopes)): $`f_{xx}`$, $`f_{yy}`$ and the mixed one, $`f_{xy}`$. Put them together like this:

```math
D = f_{xx} f_{yy} - (f_{xy})^2
```

At a critical point, look at $`D`$ first:

| $`D`$ | $`f_{xx}`$ | It's a |
|---|---|---|
| $`D < 0`$ | doesn't matter | **pass** |
| $`D > 0`$ | $`f_{xx} > 0`$ | **valley** |
| $`D > 0`$ | $`f_{xx} < 0`$ | **peak** |
| $`D = 0`$ | doesn't matter | the test can't tell |

The product $`f_{xx} f_{yy}`$ asks: do both axes bend the same way? The mixed part takes something away, because the letters can work against each other in between. If you know determinants ([LA25](/tracks/linear-algebra/la25-how-much-bigger)): $`D`$ is the determinant of the matrix of the second derivatives.

## A whole example

$`f = x^3 + y^3 - 3xy`$ has the critical points $`(0, 0)`$ and $`(1, 1)`$ ([MV16](/tracks/multivariable-calculus/mv16-where-its-level)). The second derivatives are

```math
f_{xx} = 6x \qquad f_{yy} = 6y \qquad f_{xy} = -3
```

so $`D = 36xy - 9`$.

- At $`(0, 0)`$: $`D = -9`$. That's below 0: a **pass**.
- At $`(1, 1)`$: $`D = 36 - 9 = 27`$. Above 0, and $`f_{xx} = 6`$ is above 0: a **valley**, with the height $`1 + 1 - 3 = -1`$.

> [!NOTE]
> Why is $`f_{xx}`$ enough, and nobody asks for $`f_{yy}`$? If $`D > 0`$, then $`f_{xx} f_{yy}`$ is larger than a square, so it's positive. Then both have the same sign anyway.

> [!PITFALL]
> $`D`$ only says something at a **critical point**. On a slope, it can be as positive as it likes, and there's still no peak. First the slopes, then $`D`$. And put the point in: $`D`$ is a number, not a formula, when you read it.

## In four steps

1. Find $`f_x`$ and $`f_y`$, set both to 0, and collect all the points.
2. Find $`f_{xx}`$, $`f_{yy}`$ and $`f_{xy}`$.
3. Put each point in, and calculate $`D`$.
4. Read the table.

> [!TIP]
> `critical(x^4 + y^4 - 4x*y)` ([try it](/math#critical%28x%5E4%20%2B%20y%5E4%20-%204x%2Ay%29)) does all four steps, and `secondtest(x^4 + y^4 - 4x*y, (1, 1))` ([try it](/math#secondtest%28x%5E4%20%2B%20y%5E4%20-%204x%2Ay%2C%20%281%2C%201%29%29)) shows them for one point.

## Practice

1. $`f = x^2 + 3xy + y^2`$. How large is $`D`$?
2. What kind of place is $`(0, 0)`$ then?
3. $`f = 2x^2 + xy + y^2`$. How large is $`D`$?
4. What kind of place is $`(0, 0)`$ here?
5. $`f = -x^2 + xy - y^2`$. What kind of place is $`(0, 0)`$?
6. $`f = x^3 - 3x + y^2`$. What kind of place is $`(-1, 0)`$?
7. $`f = x^4 + y^4 - 4xy`$. How large is $`D`$ at $`(1, 1)`$?
8. $`f = x^3 - 12x + y^3 - 3y`$ has four critical points. Which one is the valley?
9. How low is that valley?

:::solution Answers
1. $`-5`$. $`2 \cdot 2 - 3^2`$
2. A pass. $`D`$ is below 0.
3. $`7`$. $`4 \cdot 2 - 1^2`$
4. A valley. $`D > 0`$ and $`f_{xx} = 4 > 0`$
5. A peak. $`D = (-2)(-2) - 1 = 3`$, and $`f_{xx} = -2`$
6. A pass. $`D = (-6) \cdot 2 - 0 = -12`$
7. $`128`$. $`12 \cdot 12 - (-4)^2`$
8. $`(2, 1)`$. $`f_{xx} = 6x`$ and $`f_{yy} = 6y`$ are both above 0 only there.
9. $`-18`$. $`8 - 24 + 1 - 3`$
:::

## Self-check

> [!CHECK]
> - Which derivatives are in $`D`$?
> - What do you know if $`D`$ is negative?
> - Why do you need $`f_{xx}`$ only if $`D`$ is positive?

## Checkpoint

It works, but why? Why does a product minus a square know about all the directions at once? The answer is an old friend from algebra: [MV19](/tracks/multivariable-calculus/mv19-squares-tell-it-all).
