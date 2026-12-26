---
title: "AL23: When the sign turns around"
group: "Unit 3: Inequalities"
summary: Multiply or divide by a negative number, and left and right trade places. See why, and never forget it again.
---
## What you'll learn

- why a negative factor turns the sign around
- when it happens and when it doesn't
- a way around it, for when you'd rather be safe

## Left and right trade places

2 is less than 5. Multiply both by $`-1`$ and look where they land:

```graph
alt: A number line with 2 and 5 on the right of zero, and -5 and -2 on the left. 2 was left of 5, but -2 is right of -5.
number line: -6..6
point (2, 0) "2"
point (5, 0) "5"
point (-2, 0) "-2"
point (-5, 0) "-5"
```

Multiplying by $`-1`$ is a mirror at zero. What was further right is now further left, so 5 was the larger one and $`-5`$ is the smaller one:

```math
\begin{aligned}
2 &< 5 \\
-2 &> -5
\end{aligned}
```

The numbers didn't stop being comparable. Their order changed, and the sign has to say so.

**The rule:** multiply or divide both sides by a **negative** number, and the sign turns around. $`<`$ becomes $`>`$, and $`\le`$ becomes $`\ge`$, and the other way round.

Any negative number does it. Multiplying by $`-3`$ is a mirror and then three times as far, and the second part changes no order.

## In an inequality

```math
\begin{aligned}
-2x + 1 &\ge 9 && \text{subtract 1 from both sides} \\
-2x &\ge 8 && \text{divide both sides by } -2 \text{, turn the sign} \\
x &\le -4
\end{aligned}
```

Test the end: $`-2 \cdot (-4) + 1 = 9`$. Test $`-10`$: $`21 \ge 9`$, true. If you had forgotten to turn the sign, you'd have picked a number like 0, and $`1 \ge 9`$ is false. The second test finds this mistake every time.

## When it does not turn

Only one move turns the sign: multiplying or dividing **both sides** by a negative number. These don't:

- **Subtracting.** In $`x + 5 < 2`$ you subtract 5, and get $`x < -3`$. Everything moved to the left by the same distance, nobody traded places.
- **A negative number on the other side.** In $`3x < -12`$ you divide by 3, and 3 is positive: $`x < -4`$.

> [!PITFALL]
> Look at the number you divide **by**, not at the number you divide. A minus sign somewhere in the line isn't a reason to turn the sign.

## The way around it

You can always avoid the rule: bring the x-term to the side where it becomes positive.

```math
\begin{aligned}
7 - 3x &< 1 && \text{add } 3x \text{ to both sides} \\
7 &< 1 + 3x && \text{subtract 1 from both sides} \\
6 &< 3x && \text{divide both sides by 3} \\
2 &< x && \text{turn the whole thing around} \\
x &> 2
\end{aligned}
```

Now with the rule:

```math
\begin{aligned}
7 - 3x &< 1 && \text{subtract 7 from both sides} \\
-3x &< -6 && \text{divide both sides by } -3 \text{, turn the sign} \\
x &> 2
\end{aligned}
```

Both ways lead to the same place. That's also a proof of the rule: the first way never used it.

> [!NOTE]
> Never multiply both sides by $`x`$ itself, or by anything else with a letter in it. You don't know whether it's positive, so you can't know whether the sign turns.

## Practice

Solve, and test the end and one more number.

1. $`-x < 4`$
2. $`-3x \ge 12`$
3. $`5 - x > 2`$
4. $`4x < -20`$
5. $`-2x + 3 \le 11`$
6. $`1 - 4x > 21`$
7. $`-\frac{x}{2} \ge 3`$
8. $`2x - 5 < 6x + 7`$
9. $`3(2 - x) \le 15`$
10. $`8 - (x + 2) > 2x`$

:::solution Answers
1. $`x > -4`$
2. $`x \le -4`$
3. $`x < 3`$, from $`-x > -3`$.
4. $`x < -5`$. You divide by 4, which is positive.
5. $`x \ge -4`$, from $`-2x \le 8`$.
6. $`x < -5`$, from $`-4x > 20`$.
7. $`x \le -6`$. Multiply both sides by $`-2`$.
8. $`x > -3`$, from $`-4x < 12`$.
9. $`x \ge -3`$, from $`-3x \le 9`$.
10. $`x < 2`$, from $`6 - x > 2x`$ and then $`6 > 3x`$.
:::

## Self-check

> [!CHECK]
> - Why does the order change when you multiply by $`-1`$? Say it with the number line.
> - Does the sign turn when you subtract 9 from both sides? When you divide by $`-9`$?
> - Which test tells you that you forgot to turn the sign?

## Checkpoint

You can solve every inequality of the first degree. Try your own on the [math tools](/math#-2x%20%2B%201%20%3E%3D%209) page, which says when the sign turns. Next: [AL24](/tracks/algebra/al24-and-or-between), two conditions at once.
