---
title: "AL1: What an equation says"
group: "Unit 1: Solving equations"
summary: What a letter stands for, how to read and work out an expression, and how to test whether a number solves an equation.
---
## What you'll learn

- what a letter like $`x`$ means, and how to read $`2x + 3`$
- how to put a number in for a letter
- what an equation says, and what it means to solve one
- how to test an answer without anyone's help

## A letter is a number

A streaming service costs $9 to join and $6 a month. What do you pay in all?

- After 1 month: $`9 + 6 \cdot 1 = 15`$
- After 2 months: $`9 + 6 \cdot 2 = 21`$
- After 10 months: $`9 + 6 \cdot 10 = 69`$

Only one number changes. Call it $`m`$, and one line covers every case:

```math
9 + 6 \cdot m
```

That's all a letter is: **a place for a number**. You use one when the number can change, or when you don't know it yet. It's called a **variable**, and any letter will do. $`x`$ is only a habit.

## How it's written

| You write | It means |
|---|---|
| $`6m`$ | $`6 \cdot m`$. The dot is left out between a number and a letter |
| $`m`$ | $`1 \cdot m`$ |
| $`-m`$ | $`(-1) \cdot m`$ |
| $`\frac{m}{4}`$ | $`m \div 4`$, the same as $`\frac{1}{4} m`$ |
| $`m^2`$ | $`m \cdot m`$ |
| $`3(m + 2)`$ | $`3 \cdot (m + 2)`$ |

The number in front of a letter is its **coefficient**. In $`6m`$ it's 6, and in $`-m`$ it's -1.

Something like $`9 + 6m`$ is an **expression**. It has a value as soon as you know $`m`$, but it doesn't claim anything.

## Put a number in

To work out an expression, replace the letter by its number, **in parentheses**, and calculate. For $`x = -2`$:

```math
\begin{aligned}
5 - 3x &= 5 - 3 \cdot (-2) \\
&= 5 - (-6) \\
&= 11
\end{aligned}
```

> [!PITFALL]
> Leave out the parentheses and signs go missing. For $`x = -4`$, the expression $`x^2`$ is $`(-4)^2 = 16`$, not -16.

If a letter appears more than once, it's the **same number** everywhere. For $`x = 3`$, $`x^2 + 2x = 9 + 6 = 15`$.

## An equation is a claim

Put an equals sign between two expressions and you have an **equation**:

```math
2x + 3 = 11
```

It claims that both sides are the same number. Is that so? It depends on $`x`$:

| $`x`$ | Left side, $`2x + 3`$ | Right side | True? |
|---|---|---|---|
| 1 | 5 | 11 | no |
| 3 | 9 | 11 | no |
| 4 | 11 | 11 | **yes** |
| 5 | 13 | 11 | no |

A number that makes the equation true is a **solution**. To **solve** an equation is to find every solution. Here it's $`x = 4`$.

Look for it yourself. Move the slider until both sides match:

```graph
alt: A slider for x. The point shows the left side, 2x + 3, and a level line shows the right side, 11.
x: 0..8
y: 0..20
slider n = 1 (0..8 step 0.5)
y = 11 "right side"
segment (n, 0) (n, 2*n + 3)
point (n, 2*n + 3) "left side"
show "x" = n
show "Left side" = 2*n + 3
show "Right side" = 11
```

Trying numbers works here, but imagine a solution like $`x = \frac{17}{23}`$. From [AL3](/tracks/algebra/al03-keep-the-balance) on you'll find it directly.

## Test every answer

You never have to wonder whether you solved an equation correctly. Put your answer in **the equation you started with** and work out each side on its own.

Is $`x = 5`$ a solution of $`3x - 4 = x + 6`$?

- left side: $`3 \cdot 5 - 4 = 11`$
- right side: $`5 + 6 = 11`$

Both are 11, so yes. This takes ten seconds and catches almost every mistake. Do it every time.

> [!TIP]
> Work out the two sides separately. If you write an equals sign between them at the start, you assume the thing you're trying to find out.

## Practice

1. Work out $`4x - 7`$ for $`x = 5`$.
2. Work out $`10 - 2x`$ for $`x = -3`$.
3. Work out $`x^2 - x`$ for $`x = -4`$.
4. Work out $`\frac{x + 9}{2}`$ for $`x = 5`$.
5. Is $`x = 3`$ a solution of $`5x - 1 = 14`$?
6. Is $`x = -2`$ a solution of $`4 - x = 2x + 8`$?
7. A taxi costs $4 plus $3 for each mile. Write an expression for a ride of $`d`$ miles.
8. Find the solution of $`x + 7 = 12`$ by thinking, without any steps.

:::solution Answers
1. $`13`$, because $`4 \cdot 5 - 7 = 13`$.
2. $`16`$, because $`10 - 2 \cdot (-3) = 10 + 6 = 16`$.
3. $`20`$, because $`(-4)^2 - (-4) = 16 + 4 = 20`$.
4. $`7`$. The fraction bar groups the top: $`14 \div 2 = 7`$.
5. Yes. The left side is $`5 \cdot 3 - 1 = 14`$, and the right side is 14 too.
6. No. The left side is $`4 - (-2) = 6`$, and the right side is $`2 \cdot (-2) + 8 = 4`$.
7. $`4 + 3d`$
8. $`x = 5`$. Which number plus 7 is 12?
:::

## Self-check

> [!CHECK]
> - What's the difference between an expression and an equation?
> - What does it mean to solve an equation?
> - Which equation do you use for the test: the first one, or the last line of your work?

## Checkpoint

You can read algebra, and you can prove an answer right or wrong. Next: [AL2](/tracks/algebra/al02-like-terms-and-parentheses), where expressions get shorter.
