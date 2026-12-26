---
title: "AL22: Solve an inequality"
group: "Unit 3: Inequalities"
summary: Get x on its own with the same moves as in an equation, test the result, and use it for questions with "at least" and "at most".
---
## What you'll learn

- which moves keep an inequality true
- how to solve one step by step
- how to test a result that has endlessly many numbers in it

## The scale that isn't level

In [AL3](/tracks/algebra/al03-keep-the-balance) an equation was a scale in balance. An inequality is a scale that leans to one side. Put the same weight on both sides, or take the same away, and it leans the same way as before:

```math
\begin{aligned}
3 &< 8 \\
3 + 5 &< 8 + 5 \\
3 - 4 &< 8 - 4
\end{aligned}
```

On the number line both numbers move by the same distance, so the one on the left stays on the left.

Two or three times as much on both sides also keeps the order: from $`3 < 8`$ comes $`6 < 16`$. So these moves are allowed, and the sign stays as it is:

- add or subtract the same on both sides, any number and also a term with x
- multiply or divide both sides by the same **positive** number

Negative numbers behave differently. They get the [next lesson](/tracks/algebra/al23-when-the-sign-turns-around) to themselves, and you won't need them here.

## Solve it like an equation

```math
\begin{aligned}
2x + 1 &> 7 && \text{subtract 1 from both sides} \\
2x &> 6 && \text{divide both sides by 2} \\
x &> 3
\end{aligned}
```

Every line has the same solutions, so the last one describes them all: every number above 3.

```graph
alt: A number line. A thick line starts at 3 with a hollow end and goes on to the right.
title: 2x + 1 > 7
number line: -1..9
mark x > 3
```

## Test the result

You can't test every solution, but two tests catch nearly every mistake:

1. **The end.** Put it into both sides: they must be equal. For 3: $`2 \cdot 3 + 1 = 7`$. The end is right.
2. **One number from your side.** It must make the inequality true. For 10: $`21 > 7`$. The direction is right.

## x on both sides

Take away the **smaller** x-term. Then what's left in front of x is positive.

```math
\begin{aligned}
3x + 4 &\le 5x - 6 && \text{subtract } 3x \text{ from both sides} \\
4 &\le 2x - 6 && \text{add 6 to both sides} \\
10 &\le 2x && \text{divide both sides by 2} \\
5 &\le x && \text{turn the whole thing around} \\
x &\ge 5
\end{aligned}
```

Test the end: $`3 \cdot 5 + 4 = 19`$ and $`5 \cdot 5 - 6 = 19`$. Test 6: $`22 \le 24`$, true.

## When x vanishes

As in [AL8](/tracks/algebra/al08-none-one-or-all), look at what's left.

```math
\begin{aligned}
2(x + 3) &> 2x + 1 && \text{multiply out} \\
2x + 6 &> 2x + 1 && \text{subtract } 2x \text{ from both sides} \\
6 &> 1
\end{aligned}
```

That's always true, so every number is a solution. If something like $`6 < 1`$ is left, there's no solution.

## A question in words

A gym costs 25 a month, or 4 for each visit. From how many visits is the month cheaper? With $`v`$ visits, single tickets cost $`4v`$, and you want that to be more than 25:

```math
\begin{aligned}
4v &> 25 && \text{divide both sides by 4} \\
v &> 6.25
\end{aligned}
```

Nobody visits 6.25 times. The first whole number above 6.25 is 7, so the month is cheaper from 7 visits on.

> [!PITFALL]
> Don't round the way you're used to. 6.25 is nearly 6, but 6 visits cost 24, and that's less than 25. Look at the number line: which whole numbers are in the part you marked?

## Practice

Solve, and test the end and one more number.

1. $`x - 4 < 3`$
2. $`5x \ge 20`$
3. $`3x + 2 \le 14`$
4. $`4x - 7 > 9`$
5. $`\frac{x}{3} + 1 < 5`$
6. $`6x - 5 \ge 4x + 3`$
7. $`2x + 9 > 5x - 3`$
8. $`3(x - 1) \le 3x + 2`$
9. $`4x + 1 < 4(x - 1)`$
10. You have 60 and spend 7.50 a day. After $`d`$ days you want to have at least 20 left, so $`60 \ge 20 + 7.5d`$. How many whole days can that go on?

:::solution Answers
1. $`x < 7`$
2. $`x \ge 4`$
3. $`x \le 4`$
4. $`x > 4`$
5. $`x < 12`$. First $`\frac{x}{3} < 4`$, then multiply both sides by 3.
6. $`x \ge 4`$, from $`2x \ge 8`$.
7. $`x < 4`$. Subtract $`2x`$: $`9 > 3x - 3`$, then $`12 > 3x`$ and $`4 > x`$.
8. Every number is a solution. $`-3 \le 2`$ is left.
9. No solution. $`1 < -4`$ is left.
10. $`d \le \frac{16}{3}`$, which is about 5.33, so 5 days.
:::

## Self-check

> [!CHECK]
> - Which moves keep the sign as it is?
> - Which two numbers do you test, and what does each test tell you?
> - Your result is $`n \ge 7.2`$, and $`n`$ counts people. What's the smallest answer?

## Checkpoint

You can solve an inequality as long as nothing negative stands in front of x. Next: [AL23](/tracks/algebra/al23-when-the-sign-turns-around), the one rule that's really new.
