---
title: "AL9: Solve a formula for a letter"
group: "Unit 1: Solving equations"
summary: Rearrange a formula so that the letter you need stands alone, with the same steps as before.
---
## What you'll learn

- how to solve an equation with several letters for one of them
- what to do when that letter appears twice
- why this saves work, in a spreadsheet and in code

## The other letters are numbers

A trip of $`d`$ miles at $`v`$ miles an hour takes $`t`$ hours, and $`d = v \cdot t`$. The formula is made for finding the distance. If you need the time, solve it for $`t`$.

Pretend that $`d`$ and $`v`$ are numbers, because they are. $`t`$ was multiplied by $`v`$, so divide by $`v`$:

```math
\begin{aligned}
d &= v t && \text{divide both sides by } v \\
\frac{d}{v} &= t
\end{aligned}
```

Now one formula answers every question about time. 150 miles at 60 miles an hour: $`t = \frac{150}{60} = 2.5`$ hours.

It's worth writing the steps next to an equation with plain numbers. They're the same steps:

| With numbers | With letters | Step |
|---|---|---|
| $`2x + 3 = 11`$ | $`ax + b = c`$ | |
| $`2x = 11 - 3`$ | $`ax = c - b`$ | subtract 3, subtract $`b`$ |
| $`x = \frac{11 - 3}{2}`$ | $`x = \frac{c - b}{a}`$ | divide by 2, divide by $`a`$ |

The right column has solved **every** two-step equation at once, as long as $`a`$ isn't 0.

> [!PITFALL]
> $`c - b`$ can't be collected into one term, because the letters are different. Leave it as it is. And divide **all** of it by $`a`$: $`\frac{c - b}{a}`$, not $`c - \frac{b}{a}`$.

## Two more examples

**The area of a triangle**, solved for the height:

```math
\begin{aligned}
A &= \frac{1}{2} b h && \text{multiply both sides by 2} \\
2A &= b h && \text{divide both sides by } b \\
\frac{2A}{b} &= h
\end{aligned}
```

**Fahrenheit to Celsius.** The formula $`F = \frac{9}{5} C + 32`$ goes from Celsius to Fahrenheit. Turn it around:

```math
\begin{aligned}
F &= \frac{9}{5} C + 32 && \text{subtract 32 from both sides} \\
F - 32 &= \frac{9}{5} C && \text{multiply both sides by } \frac{5}{9} \\
\frac{5}{9} (F - 32) &= C
\end{aligned}
```

The parentheses matter: the whole difference is multiplied. Test it with boiling water, 212 °F: $`\frac{5}{9} \cdot (212 - 32) = 100`$.

## When the letter appears twice

Solve $`ax = bx + c`$ for $`x`$. First get every term with $`x`$ on one side. Then use the distributive property backwards to pull the $`x`$ out:

```math
\begin{aligned}
ax &= bx + c && \text{subtract } bx \text{ from both sides} \\
ax - bx &= c && \text{pull out the } x \\
x(a - b) &= c && \text{divide both sides by } a - b \\
x &= \frac{c}{a - b}
\end{aligned}
```

With numbers you did the same without noticing: $`5x - 2x`$ is $`x(5 - 2)`$, which is $`3x`$.

This works only if $`a`$ and $`b`$ are different, because you can't divide by 0. That's [AL8](/tracks/algebra/al08-none-one-or-all) again: with the same coefficient on both sides there's no solution, or every number.

## Why bother?

If you need the answer once, put the numbers in first and solve. If you need it for a hundred rows, solve the formula once, and then let the computer do the arithmetic. Every calculated column in a spreadsheet and every `return` in a function is a formula that somebody solved for the right letter.

## Test it

Pick easy numbers for every letter that fit the first formula, and see if they fit the new one. For the triangle: $`b = 4`$ and $`h = 3`$ give $`A = 6`$. The new formula gives $`h = \frac{2 \cdot 6}{4} = 3`$.

The [math tools](/math#solve%28A%20=%201/2*b*h,%20h%29) solve formulas too: `solve(A = 1/2*b*h, h)`.

## Practice

1. Solve $`P = 4s`$ for $`s`$.
2. Solve $`y = x + b`$ for $`b`$.
3. Solve $`P = 2l + 2w`$ for $`w`$.
4. Solve $`V = l w h`$ for $`h`$.
5. Solve $`y = mx + b`$ for $`x`$.
6. Solve $`A = \frac{a + b}{2}`$ for $`b`$.
7. Solve $`S = P(1 + r)`$ for $`r`$.
8. Solve $`ax + 3 = 7 - x`$ for $`x`$.

:::solution Answers
1. $`s = \frac{P}{4}`$
2. $`b = y - x`$
3. $`w = \frac{P - 2l}{2}`$. Subtract $`2l`$, divide by 2. You can also write it as $`\frac{P}{2} - l`$.
4. $`h = \frac{V}{l w}`$
5. $`x = \frac{y - b}{m}`$
6. $`b = 2A - a`$. Multiply by 2, subtract $`a`$.
7. $`r = \frac{S}{P} - 1`$. Divide by $`P`$, subtract 1.
8. $`x = \frac{4}{a + 1}`$. Add $`x`$ and subtract 3 to get $`ax + x = 4`$, then pull out the $`x`$.
:::

## Self-check

> [!CHECK]
> - What does "solve for $`h`$" mean?
> - What do you do when the letter you want appears twice?
> - When is it worth solving the formula before you put numbers in?

## Checkpoint

You can turn a formula around. Next: [AL10](/tracks/algebra/al10-from-words-to-equations), where nobody gives you the equation.
