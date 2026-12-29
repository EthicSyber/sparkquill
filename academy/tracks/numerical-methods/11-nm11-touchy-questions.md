---
title: "NM11: Touchy questions"
group: "Unit 1: Rounding and errors"
summary: For some questions, a tiny change of the input turns the answer upside down.
---
## What you'll learn

- what the condition number is
- how to find it with a derivative
- how many digits a question costs you, whatever you do

## Nobody's fault

You want to know the height of a tower, and you measure an angle. You're off by a tenth of a degree. If you stand at a good place, the height changes by a few centimeters. If you stand far away and look at a flat angle, it may change by meters. Your calculation is the same, and it's right both times. It's the **question** that's touchy.

```graph
alt: Two graphs, side by side in one picture. On the flat line, a small change of x hardly changes the height. On the steep curve, the same change makes a large difference.
title: The same step, two answers
x: 0..4.4
y: 0..5
slider b = 0.3 (0.1..0.6 step 0.1)
y = x/4 + 0.6
y = (x - 1)^3/5 + 0.1 for x in 1..4.4
segment (3, 0) (3, 1.7)
segment (3 + b, 0) (3 + b, (2 + b)^3/5 + 0.1)
show "change on the flat line" = b/4
show "change on the steep curve" = (2 + b)^3/5 - 8/5
```

The slope decides, of course. How much $`f(x)`$ changes if $`x`$ changes by a little is what a derivative is for ([CA25](/tracks/calculus/ca25-close-enough)):

```math
\text{change of } f(x) \approx f'(x) \cdot \text{change of } x
```

## In relative terms

A computer cares about relative errors. So divide the left side by $`f(x)`$, and compare with the change of $`x`$, divided by $`x`$. What's left is one number:

> **The condition number is $`\kappa = \left| \frac{x \cdot f'(x)}{f(x)} \right|`$. A relative error of the input comes out $`\kappa`$ times as large.**

**A root.** For $`f(x) = \sqrt{x}`$, it's

```math
\frac{x \cdot \frac{1}{2\sqrt{x}}}{\sqrt{x}} = \frac{1}{2}
```

A root cuts every relative error in half. It's a very good-natured question.

**A power.** For $`x^3`$, you get 3, no matter what $`x`$ is. If a side is off by 1%, the volume of the cube is off by 3%.

**A difference.** For $`f(x) = x - 1`$, it's $`\frac{x}{x - 1}`$. At $`x = 1.01`$, that's 101. If you know $`x`$ up to 1%, you know nothing at all about the result. There's cancellation again, seen from another side.

## How many digits it costs

A condition number of 100 makes the error 100 times larger. That's two digits less. In general:

> **If $`\kappa`$ is about $`10^k`$, you lose about $`k`$ digits.**

With 16 digits in the computer and $`\kappa = 10^6`$, there are about 10 good ones left. That's fine. With $`\kappa = 10^{16}`$, nothing is left, and no better program can help. You need better measurements, or another question.

## For equations, too

Two lines that are nearly parallel cross somewhere. Move one of them by a hair, and the crossing jumps far away. So a system of equations can be touchy as well. Matrices have their own condition number, and it's one of the first things that engineers ask for.

> [!PITFALL]
> Touchy isn't the same as "calculated badly". The condition number belongs to the **question**. Whether your **way** to the answer is good is another matter, and it's the next lesson.

> [!TIP]
> `condition(sqrt(x), 4)` ([try it](/math#condition%28sqrt%28x%29%2C%204%29)) finds the number with all its steps. Compare it with `condition(x - 1, 1.01)` ([try it](/math#condition%28x%20-%201%2C%201.01%29)).

## Practice

What's the condition number?

1. $`f(x) = x^2`$
2. $`f(x) = \frac{1}{x}`$
3. $`f(x) = 5x`$
4. $`f(x) = e^x`$ at $`x = 20`$
5. $`f(x) = x - 2`$ at $`x = 2.1`$
6. $`f(x) = \ln x`$ at $`x = e^4`$
7. The radius of a ball is off by 2%. By about how many percent is its volume off?
8. A question has $`\kappa = 1000`$, and you know the input to 8 digits. About how many good digits does the answer have?
9. Which is touchier near $`x = 1.57`$, close to $`\frac{\pi}{2}`$: $`\sin x`$ or $`\tan x`$?

:::solution Answers
1. $`2`$. $`\frac{x \cdot 2x}{x^2}`$
2. $`1`$. It's $`-1`$, and only the size counts.
3. $`1`$. Stretching doesn't change a relative error.
4. $`20`$. $`\frac{x e^x}{e^x} = x`$
5. $`21`$. $`\frac{2.1}{0.1}`$
6. $`\frac{1}{4}`$. $`\frac{x \cdot \frac{1}{x}}{\ln x} = \frac{1}{\ln x}`$
7. $`6`$. The volume has the radius to the power 3.
8. $`5`$. $`8 - 3`$
9. $`\tan x`$. There, it goes up nearly straight.
:::

## Self-check

> [!CHECK]
> - What does a condition number of 100 mean?
> - Which question has the condition number $`\frac{1}{2}`$?
> - Why can't a better program help with a touchy question?

## Checkpoint

A good question can still get a bad answer, if your way there makes the errors grow. [NM12](/tracks/numerical-methods/nm12-errors-that-grow).
