---
title: "MV19: Squares tell it all"
group: "Unit 2: Peaks and valleys"
summary: Complete the square, and you can see whether it's a valley or a pass.
---
## What you'll learn

- how to complete the square with two letters
- how to read peaks, valleys and passes from squares
- where the number $`D`$ comes from

## No calculus needed

Is $`x^2 + 4xy + 5y^2`$ ever negative? You can't see that at first glance. But you can rewrite it. Take everything that has an $`x`$ in it and complete the square, as in algebra ([AL59](/tracks/algebra/al59-complete-the-square)). Treat $`y`$ like a number:

```math
x^2 + 4xy = (x + 2y)^2 - 4y^2
```

So

```math
x^2 + 4xy + 5y^2 = (x + 2y)^2 + y^2
```

Two squares with a plus in between. That's never negative, and it's 0 only if both squares are 0: at the origin. **A valley.**

Now the same with $`x^2 + 6xy + y^2`$:

```math
x^2 + 6xy + y^2 = (x + 3y)^2 - 8y^2
```

One square is added, one is taken away. Along the x-axis, where $`y = 0`$, only the first one is left, and it goes up. Along the line $`x = -3y`$, the first one is 0, and it goes down. **A pass.**

> **Two squares with plus: a valley. Two with minus: a peak. One of each: a pass.**

## That's the test

Do it once with letters. Let $`f = ax^2 + 2bxy + cy^2`$:

```math
f = a\left(x + \tfrac{b}{a} y\right)^2 + \frac{ac - b^2}{a}\, y^2
```

The first number is $`a`$, the second one is $`\frac{ac - b^2}{a}`$.

- If $`ac - b^2 < 0`$, the two numbers have different signs: a pass.
- If $`ac - b^2 > 0`$, they have the same sign, the sign of $`a`$: a valley for $`a > 0`$, and a peak for $`a < 0`$.

And the second derivatives of $`f`$ are $`f_{xx} = 2a`$, $`f_{yy} = 2c`$ and $`f_{xy} = 2b`$. So

```math
D = f_{xx} f_{yy} - (f_{xy})^2 = 4ac - 4b^2 = 4(ac - b^2)
```

There it is. **The number $`D`$ is only a quick way to complete the square.**

> [!PITFALL]
> In $`x^2 + 4xy + 5y^2`$, the $`b`$ of this formula is 2, not 4: half of the number in front of $`xy`$. If you'd rather not think about that, use $`D`$ with the derivatives.

## With more terms

It works for any quadratic. Do $`x`$ first, then $`y`$:

```math
x^2 + 4xy + 5y^2 - 6y + 3 = (x + 2y)^2 + (y - 3)^2 - 6
```

The lowest value is $`-6`$, and it's where both squares are 0: $`y = 3`$ and $`x = -2 \cdot 3 = -6`$.

> [!TIP]
> `square(x^2 + 4x*y + 5y^2 - 6y + 3)` ([try it](/math#square%28x%5E2%20%2B%204x%2Ay%20%2B%205y%5E2%20-%206y%20%2B%203%29)) shows these steps. If you know eigenvalues: [LA73](/tracks/linear-algebra/la73-bowls-and-saddles) turns the axes until the mixed term is gone, and gets squares that way.

## Practice

Write it as squares, with $`x`$ first. What number stands in front of the $`y^2`$ that's left over?

1. $`x^2 + 2xy + 3y^2`$
2. $`x^2 + 8xy + y^2`$
3. What kind of place is the origin in number 2?
4. $`2x^2 + 4xy + 5y^2`$
5. $`x^2 + 2xy + y^2`$
6. How large is $`x^2 + 2xy + y^2`$ on the line $`y = -x`$?
7. $`x^2 + kxy + 9y^2`$ is a valley for small $`k`$. At which positive $`k`$ does that end?
8. $`f = x^2 + 2xy + 2y^2 - 4y`$. How low is the lowest value?
9. Where is it?

:::solution Answers
1. $`2`$. $`(x + y)^2 + 2y^2`$
2. $`-15`$. $`(x + 4y)^2 - 15y^2`$
3. A pass. One square is added, and one is taken away.
4. $`3`$. $`2(x + y)^2 + 3y^2`$
5. $`0`$. It's just $`(x + y)^2`$.
6. $`0`$. So the ground is level along this whole line: a valley like a gutter.
7. $`6`$. What's left over is $`9 - \frac{k^2}{4}`$, and that's 0 for $`k = 6`$.
8. $`-4`$. $`(x + y)^2 + (y - 2)^2 - 4`$
9. $`(-2, 2)`$. First $`y = 2`$, then $`x = -y`$.
:::

## Self-check

> [!CHECK]
> - Why does a sum of squares have its lowest point where all of them are 0?
> - What do you do with $`y`$ while you complete the square for $`x`$?
> - How is $`D`$ connected with $`ac - b^2`$?

## Checkpoint

That explains quadratics. But the test works for $`e^x \cos y`$ as well, and there's no square in sight. The missing piece: close to a point, every smooth function is almost a quadratic. [MV20](/tracks/multivariable-calculus/mv20-a-closer-stand-in).
