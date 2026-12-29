---
title: "NM19: Twice as many digits"
group: "Unit 2: Solving equations step by step"
summary: Look at Newton's method again: every step doubles the number of good digits.
---
## What you'll learn

- how fast Newton's method really is
- how a computer finds roots
- how to divide without dividing

## Down the tangent, once more

You know the method from [CA26](/tracks/calculus/ca26-newtons-shortcut). From your guess, slide down the tangent to the axis:

```math
x_{\text{next}} = x - \frac{f(x)}{f'(x)}
```

For $`\sqrt{10}`$, that's a zero of $`f(x) = x^2 - 10`$ with $`f'(x) = 2x`$. The formula becomes very simple:

```math
x - \frac{x^2 - 10}{2x} = \frac{1}{2} \left(x + \frac{10}{x}\right)
```

Look at what it does. If $`x`$ is too small, then $`\frac{10}{x}`$ is too large. The truth is between them, so take the mean. The Babylonians did it this way nearly 4000 years ago.

## Watch the errors

Start at 3. This time, look at how far you're off:

| Step | $`x`$ | Error |
|---|---|---|
| 0 | $`3`$ | $`0.16`$ |
| 1 | $`3.16666666666667`$ | $`0.0044`$ |
| 2 | $`3.16228070175439`$ | $`0.0000030`$ |
| 3 | $`3.16227766016984`$ | $`0.0000000000015`$ |

The number of zeros after the point goes 0, 2, 5, 11. It about **doubles** each time. The reason is in the error itself. If you're off by $`e`$, then after one step, you're off by about

```math
\frac{e^2}{2x}
```

Take an error of 0.0044, and square it: that's about 0.00002. Divide by 6.3, and you have 0.000003. That's the next line of the table.

> **Near a zero, Newton's method squares the error. Two good digits become four, four become eight, and eight become sixteen.**

That's all a computer can store. So it needs only a few steps, if the first guess is good.

## Divide without dividing

Some chips can multiply quickly, but not divide. How do you find $`\frac{1}{7}`$ then? It's the zero of $`f(x) = \frac{1}{x} - 7`$. The derivative is $`-\frac{1}{x^2}`$, and the formula turns into

```math
x_{\text{next}} = x \cdot (2 - 7x)
```

There's no division left. Start at 0.2:

```math
0.2 \cdot (2 - 7 \cdot 0.2) = 0.12 \qquad 0.12 \cdot (2 - 7 \cdot 0.12) = 0.1392
```

The next steps are 0.142764 and 0.1428571. Many processors divide in just this way: they look up a first guess in a small table, and after two or three steps, all the digits are right.

> [!PITFALL]
> The digits only double when you're **already close**. Far away, the first steps can be slow, or even lead in the wrong direction. That's the next lesson.

> [!TIP]
> `newton(x^2 = 10, 3)` ([try it](/math#newton%28x%5E2%20%3D%2010%2C%203%29)) shows the steps, and `pace([3, 3.1666667, 3.1622807], sqrt(10))` ([try it](/math#pace%28%5B3%2C%203.1666667%2C%203.1622807%5D%2C%20sqrt%2810%29%29)) measures how fast they are.

## Practice

1. Use $`\frac{1}{2} (x + \frac{5}{x})`$ for $`\sqrt{5}`$. Start at 2, and take one step.
2. Take one more step. Give 4 places after the point.
3. Start at 1 for $`\sqrt{16}`$, and take one step.
4. One guess has 3 good digits. About how many does it have after two more steps?
5. The error is 0.01, and one step squares it and divides it by 4. What's the new error?
6. Find $`\frac{1}{3}`$ with $`x \cdot (2 - 3x)`$. Start at 0.3, and take one step.
7. What happens if you start at exactly $`\frac{1}{3}`$? What do you get after one step?
8. For $`\sqrt[3]{9}`$, take $`f(x) = x^3 - 9`$. Start at 2, and take one step. Give a fraction.
9. A chip starts with 8 good digits in base 2. How many steps does it need for 53?

:::solution Answers
1. $`2.25`$. $`\frac{1}{2} (2 + 2.5)`$
2. $`2.2361`$. $`\frac{5}{2.25} \approx 2.2222`$, and the mean is 2.2361.
3. $`8.5`$. $`\frac{1}{2} (1 + 16)`$. Far away, the first step can go too far.
4. $`12`$. $`3 \cdot 2 \cdot 2`$
5. $`0.000025`$. $`\frac{0.01^2}{4}`$
6. $`0.33`$. $`0.3 \cdot (2 - 0.9)`$
7. $`\frac{1}{3}`$. $`\frac{1}{3} \cdot (2 - 1)`$, so nothing changes anymore.
8. $`\frac{25}{12}`$. $`2 - \frac{8 - 9}{12} = 2 + \frac{1}{12}`$
9. $`3`$. 8, 16, 32, 64
:::

## Self-check

> [!CHECK]
> - What does one step of Newton's method do to the error?
> - Why is the mean of $`x`$ and $`\frac{10}{x}`$ a better guess for $`\sqrt{10}`$?
> - Why does a good first guess save so much work?

## Checkpoint

When Newton's method works, nothing beats it. When it doesn't, it can fail in spectacular ways. You should know them all, and there's a cure. [NM20](/tracks/numerical-methods/nm20-when-newton-gets-lost).
