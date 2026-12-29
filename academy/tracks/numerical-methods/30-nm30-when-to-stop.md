---
title: "NM30: When to stop"
group: "Unit 2: Solving equations step by step"
summary: A small step, a small value, a full tank: three signs, and what each one is worth.
---
## What you'll learn

- three ways to decide that you're done
- why each of them can fool you
- how to estimate the error that's left

## Three signs

A method gives you $`x_1, x_2, x_3, \dots`$, closer and closer. You don't know the true value, so you can't look at the true error. What you can see is this:

1. **The step is small.** $`|x_{\text{new}} - x_{\text{old}}|`$ is below your tolerance.
2. **The value is small.** $`|f(x)|`$ is below your tolerance.
3. **You've taken enough steps.** You give up after 100, say, and tell the user.

The third one isn't a success. It's the emergency brake. Without it, a program can run forever.

## A small value can lie

```graph
alt: Two curves through the zero at 1. One is flat: y = (x - 1) to the third power stays close to the axis from 0.5 to 1.5. The other one is steep: y = 4(x - 1) leaves the axis at once.
title: Flat and steep
x: 0..2
y: -1.2..1.2
xstep: 0.5
ystep: 0.5
y = (x - 1)^3 for x in 0..2
dashed line (0.8, -0.8) (1.2, 0.8)
point (1, 0)
```

The flat curve is $`(x - 1)^3`$. At 1.1, its value is only 0.001. That looks like a zero, but you're off by 0.1. A steep curve lies in the other direction: for $`f(x) = 1000 (x - 1)`$, the value at 1.001 is 1, and that looks terrible, although you're almost there.

The slope helps you to translate. Near the zero,

```math
\text{error} \approx \frac{f(x)}{f'(x)}
```

You've seen that already: it's the next Newton step.

## A small step can lie, too

Suppose a method leaves 90% of the error each time. If you're off by 0.01, the next step brings you to 0.009. That's a step of only 0.001, but you're still off by nine times as much. A slow method takes small steps **because it's slow**.

If each step leaves the part $`q`$ of the error, then the whole rest of the way is a geometric series, and

```math
\text{error left} \approx \frac{q}{1 - q} \cdot \text{last step}
```

For $`q = 0.9`$, that's 9 times the last step. For $`q = 0.5`$, it's just as large as the last step. And for a method that squares the error, it's much smaller than the last step.

> **For fast methods, a small step means that you're done. For slow ones, it only means that you're slow.**

## Don't ask for too much

You know from [NM6](/tracks/numerical-methods/nm06-gaps-between-numbers) that there are gaps between the numbers of a computer. Near 1000000, the next number is about 0.0000000001 away. If you ask for less than that, the steps will never get small enough. So use a relative tolerance, and add an absolute one for the case that the solution is 0:

```python
if abs(new - old) <= 1e-12 * abs(new) + 1e-15:
    break
```

> [!PITFALL]
> Never write `while f(x) != 0`. Because of rounding, there may be no number in the computer for which the value is exactly 0.

> [!TIP]
> `fixedpoint(x = cos(x), 1, 12)` ([try it](/math#fixedpoint%28x%20%3D%20cos%28x%29%2C%201%2C%2012%29)) says how much of the error is left after each step. Compare the last change with the true error.

## Practice

1. $`f(x) = (x - 2)^2`$. What's the value at 2.1?
2. In problem 1, how large is the true error?
3. $`f(x) = 100x - 300`$. What's the value at 3.01?
4. The value is 0.004, and the slope is 2. About how large is the error?
5. A method leaves $`q = 0.8`$ of the error. The last step was 0.01. About how large is the error that's left?
6. The same with $`q = 0.5`$?
7. A bracket is 0.002 long. You take its middle. How large can the error be at most?
8. The relative tolerance is $`10^{-3}`$, and the solution is near 500. How small does the step have to be?
9. A method stops because it has taken 100 steps. Has it found the solution?

:::solution Answers
1. $`0.01`$. $`0.1^2`$
2. $`0.1`$. That's ten times as large as the value.
3. $`1`$. $`301 - 300`$
4. $`0.002`$. $`\frac{0.004}{2}`$
5. $`0.04`$. $`\frac{0.8}{0.2} \cdot 0.01`$
6. $`0.01`$. $`\frac{0.5}{0.5} \cdot 0.01`$
7. $`0.001`$. Half of the length
8. $`0.5`$. $`500 \cdot 10^{-3}`$
9. No. It has only given up. Check the value and the last step.
:::

## Self-check

> [!CHECK]
> - When does a small value fool you?
> - When does a small step fool you?
> - Why does every loop need an emergency brake?

## Checkpoint

You have all the parts: ways to look, ways to get closer, and a way to stop. In the last lesson of this unit, you'll choose. [NM31](/tracks/numerical-methods/nm31-which-way).
