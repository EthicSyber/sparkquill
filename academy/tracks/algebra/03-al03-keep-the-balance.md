---
title: "AL3: Keep the balance"
group: "Unit 1: Solving equations"
summary: The one rule behind all of equation solving, used on equations that take a single step.
---
## What you'll learn

- why you may do the same thing to both sides, and what you may not do
- how to choose the step that gets the letter on its own
- how to write a solution so that anyone can follow it

## The one rule

Think of an equation as a scale that's level. The same weight is on both sides, though one side has a closed bag marked $`x`$. If you take 3 off one side, the scale tips. If you take 3 off **both** sides, it stays level.

> **If you do the same thing to both sides of an equation, it stays true.**

That's the whole method. You may:

- add the same number to both sides
- subtract the same number from both sides
- multiply both sides by the same number, except 0
- divide both sides by the same number, except 0

Try it. The equation is $`x + 3 = 7`$, and the slider takes the same amount off both sides:

```graph
alt: Two columns. The left one is x + 3 minus what you take off, the right one is 7 minus the same amount. They are always the same height.
x: 0..6
y: 0..9
slider k = 0 (0..3 step 1)
polygon (1, 0) (2, 0) (2, 7 - k) (1, 7 - k)
polygon (4, 0) (5, 0) (5, 7 - k) (4, 7 - k)
text (1.5, 8) "x + 3 - k"
text (4.5, 8) "7 - k"
show "Taken off both sides, k" = k
show "Still added to x" = 3 - k
show "Right side" = 7 - k
```

When nothing is added to $`x`$ any more, the right side says what $`x`$ is.

## Undo what was done

Ask two questions: **what happened to the letter?** and **how do I undo it?** You know the answers from [AL0](/tracks/algebra/al00-numbers-first).

Something was added, so subtract it:

```math
\begin{aligned}
x + 3 &= 7 && \text{subtract 3 from both sides} \\
x &= 4
\end{aligned}
```

Something was subtracted, so add it:

```math
\begin{aligned}
x - 5 &= -2 && \text{add 5 to both sides} \\
x &= 3
\end{aligned}
```

It was multiplied, so divide:

```math
\begin{aligned}
4x &= 28 && \text{divide both sides by 4} \\
x &= 7
\end{aligned}
```

It was divided, so multiply:

```math
\begin{aligned}
\frac{x}{6} &= -3 && \text{multiply both sides by 6} \\
x &= -18
\end{aligned}
```

Test the last one: $`\frac{-18}{6} = -3`$. It holds.

> [!PITFALL]
> In $`4x = 28`$, the 4 isn't added, it's multiplied. Subtracting 4 gives $`4x - 4 = 24`$, which is true but no help. Look at what connects the number to the letter before you pick a step.

## Negative and fraction coefficients

$`-x`$ is $`-1 \cdot x`$. Divide by -1, which turns every sign around:

```math
\begin{aligned}
-x &= 9 && \text{divide both sides by } -1 \\
x &= -9
\end{aligned}
```

For a fraction in front of the letter, multiply by its reciprocal:

```math
\begin{aligned}
\frac{2}{3} x &= 10 && \text{multiply both sides by } \frac{3}{2} \\
x &= 15
\end{aligned}
```

The letter can be on the right. $`12 = x + 5`$ says the same as $`x + 5 = 12`$, so subtract 5 and get $`7 = x`$, which is $`x = 7`$.

## Why not multiply by 0?

Take the false claim $`3 = 5`$ and multiply both sides by 0. You get $`0 = 0`$, which is true. Multiplying by 0 wipes out what the equation said, and you can't get it back. Every other step in the list can be undone, so the equation before it and the one after it have **exactly the same solutions**. That's why the last line answers the first one.

## Write it so you can check it

- one equation per line, with the equals signs below each other
- what you did, next to the line
- the test at the end

> [!TIP]
> Many people say "bring the 3 to the other side". It's a shortcut for subtracting 3 from both sides. If a sign ever comes out wrong, go back to the full step.

## Practice

Solve, and test each answer.

1. $`x + 9 = 4`$
2. $`x - 8 = 15`$
3. $`7x = -42`$
4. $`\frac{x}{5} = 12`$
5. $`-x = 6`$
6. $`20 = x - 3`$
7. $`-3x = 21`$
8. $`\frac{3}{4} x = 9`$
9. $`x + \frac{1}{2} = \frac{3}{4}`$

:::solution Answers
1. $`x = -5`$. Subtract 9.
2. $`x = 23`$. Add 8.
3. $`x = -6`$. Divide by 7.
4. $`x = 60`$. Multiply by 5.
5. $`x = -6`$. Divide by -1.
6. $`x = 23`$. Add 3.
7. $`x = -7`$. Divide by -3.
8. $`x = 12`$. Multiply by $`\frac{4}{3}`$.
9. $`x = \frac{1}{4}`$. Subtract $`\frac{1}{2}`$, which is $`\frac{2}{4}`$.
:::

## Self-check

> [!CHECK]
> - Which four things may you do to both sides?
> - What goes wrong when you multiply both sides by 0?
> - What's the quickest way to solve $`\frac{2}{5} x = 8`$, and why does it work?

## Checkpoint

You know the rule that every equation in this track is solved with. Next: [AL4](/tracks/algebra/al04-two-steps), where two things happened to the letter.
