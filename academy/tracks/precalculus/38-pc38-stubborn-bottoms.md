---
title: "PC38: Stubborn bottoms"
group: "Unit 3: Systems and matrices"
summary: Factors that come twice, factors that can't be split, and tops that are too large.
---
## What you'll learn

- what to do when a factor comes twice
- what to do with a quadratic that has no zeros
- why you sometimes have to divide first

## The same factor twice

$`\frac{2x + 3}{(x + 1)^2}`$ has only one factor, but squared. One fraction isn't enough. Give it **one for each power**:

```math
\frac{2x + 3}{(x + 1)^2} = \frac{A}{x + 1} + \frac{B}{(x + 1)^2}
```

Multiply by the bottom: $`2x + 3 = A(x + 1) + B`$. With $`x = -1`$, that's $`B = 1`$. Comparing the numbers in front of $`x`$ gives $`A = 2`$:

```math
\frac{2x + 3}{(x + 1)^2} = \frac{2}{x + 1} + \frac{1}{(x + 1)^2}
```

## A factor that can't be split

$`x^2 + 1`$ is never 0, so it has no simple factors. It keeps its place, but its top may have an $`x`$, too:

```math
\frac{3x^2 + 2x - 1}{(x - 1)(x^2 + 1)} = \frac{A}{x - 1} + \frac{Bx + C}{x^2 + 1}
```

Multiply by the bottom:

```math
3x^2 + 2x - 1 = A(x^2 + 1) + (Bx + C)(x - 1)
```

$`x = 1`$ gives $`4 = 2A`$, so $`A = 2`$. For the others, compare. In front of $`x^2`$ stands $`3 = A + B`$, so $`B = 1`$. The numbers without $`x`$ say $`-1 = A - C`$, so $`C = 3`$:

```math
\frac{3x^2 + 2x - 1}{(x - 1)(x^2 + 1)} = \frac{2}{x - 1} + \frac{x + 3}{x^2 + 1}
```

> **The top always has one degree less than its factor: a number above x - 1, and Bx + C above a quadratic. Powers get one fraction for each power.**

## A top that's too large

All of that only works if the top has a smaller degree than the bottom. If not, divide first, as in [AL46](/tracks/algebra/al46-long-division):

```math
\frac{x^2 + 1}{x^2 - 1} = 1 + \frac{2}{x^2 - 1} = 1 + \frac{1}{x - 1} - \frac{1}{x + 1}
```

> [!PITFALL]
> If you forget to divide, you'll still find numbers for the letters. They're wrong, and nothing warns you. So look at the degrees first.

## How many letters?

As many as the degree of the bottom, always. For $`(x - 1)^3(x^2 + 1)`$, that's five: three for the powers and two for the quadratic. And five letters need a system with five equations, so you're back where the unit began.

> [!TIP]
> [`apart((3x^2 + 2x - 1)/((x - 1)(x^2 + 1)))`](/math#apart%28%283x^2%20+%202x%20-%201%29%2F%28%28x%20-%201%29%28x^2%20+%201%29%29%29) shows all of these steps, and it divides first when that's needed.

## The whole unit on one page

| You have | You do |
|---|---|
| a system | write a table, clear the columns, read it from the bottom up |
| a row of zeros | look at the right side: nothing there means endless, a number means none |
| two matrices | rows times columns, and the sizes have to fit |
| two moves | multiply, with the first move on the right |
| a question about area | the determinant |
| the way back | the inverse, if the determinant isn't 0 |
| many equal steps | a power of the matrix |
| a complicated fraction | factor the bottom, and give each factor a fraction |

## Practice

Take the fractions of problems 1 to 7 apart.

1. $`\dfrac{3x + 5}{(x + 1)^2}`$
2. $`\dfrac{x}{(x - 2)^2}`$
3. $`\dfrac{x^2}{x^2 - 1}`$
4. $`\dfrac{1}{x^2(x + 1)}`$
5. $`\dfrac{2x^2 + x + 1}{x(x^2 + 1)}`$
6. $`\dfrac{5}{(x + 1)(x^2 + 4)}`$
7. $`\dfrac{x^3}{x^2 - 4}`$
8. How many unknown numbers does the bottom $`(x + 2)^2(x^2 + 3)`$ need?

:::solution Answers
1. $`\dfrac{3}{x + 1} + \dfrac{2}{(x + 1)^2}`$
2. $`\dfrac{1}{x - 2} + \dfrac{2}{(x - 2)^2}`$
3. $`1 + \dfrac{1}{2(x - 1)} - \dfrac{1}{2(x + 1)}`$
4. $`-\dfrac{1}{x} + \dfrac{1}{x^2} + \dfrac{1}{x + 1}`$
5. $`\dfrac{1}{x} + \dfrac{x + 1}{x^2 + 1}`$
6. $`\dfrac{1}{x + 1} + \dfrac{1 - x}{x^2 + 4}`$
7. $`x + \dfrac{2}{x - 2} + \dfrac{2}{x + 2}`$
8. $`4`$, the degree of the bottom.
:::

## Self-check

> [!CHECK]
> - What does a squared factor get?
> - When does a top need an x of its own?
> - What do you look at before you start?

## Checkpoint

You've finished unit 3. Play the [Systems and matrices](/decks/systems-and-matrices) deck, where you type the answers, and [Endless matrices](/decks/generate:matrices) for new numbers on every run.
