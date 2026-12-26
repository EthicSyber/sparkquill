---
title: "AT0: What a function is"
group: "Unit 1: Functions"
summary: A function is a rule that turns each number you put in into exactly one number.
---
## What you'll learn

- what a function is, and what it isn't
- how to read $`f(x)`$
- how to put a number, or a whole expression, into a function

## A machine with a rule

You type a number into a machine. It follows its rule, and one number comes out. The same number in always gives the same number out.

That's a **function**: a rule that gives every number you may put in **exactly one** result.

- "Double it and add 1" is a function. 3 goes in, 7 comes out.
- "The price of a parcel by its weight" is a function. Two parcels of the same weight cost the same.
- "A number whose square is this one" is **not** a function. For 9, there are two: 3 and -3.

## The notation

A function gets a name, mostly $`f`$, and then $`g`$ and $`h`$. The rule is written like this:

```math
f(x) = 2x + 1
```

Say "f of x is 2x plus 1". The $`x`$ in parentheses is only a placeholder for whatever goes in. To find what comes out for 3, put 3 in place of every $`x`$:

```math
f(3) = 2 \cdot 3 + 1 = 7
```

So $`f`$ is the machine, 3 is what goes in, and $`f(3)`$ is what comes out. $`f(3)`$ is simply a number, here 7.

> [!PITFALL]
> $`f(3)`$ isn't $`f`$ times 3. The parentheses look the same, but $`f`$ is the name of a rule and not a number. You can tell by the definition next to it.

## Mind the parentheses

*Let $`g(x) = x^2 - 4x`$. What is $`g(-3)`$?* Put the -3 in parentheses, everywhere:

```math
g(-3) = (-3)^2 - 4 \cdot (-3) = 9 + 12 = 21
```

You can put in more than numbers. *What is $`g(a + 1)`$?* Every $`x`$ becomes $`(a + 1)`$:

```math
g(a + 1) = (a + 1)^2 - 4(a + 1) = a^2 + 2a + 1 - 4a - 4 = a^2 - 2a - 3
```

This works for any expression. The function doesn't care what it gets. It follows its rule.

> [!PITFALL]
> $`g(a + 1)`$ isn't $`g(a) + 1`$, and it isn't $`g(a) + g(1)`$ either. Put the **whole** expression in, and then calculate.

## Ask the other way around

*For which $`x`$ is $`f(x) = 15`$, with $`f(x) = 2x + 1`$?* Now you know what comes out, and you're looking for what went in. That's an equation:

```math
\begin{aligned}
2x + 1 &= 15 && \text{subtract 1} \\
2x &= 14 && \text{divide by 2} \\
x &= 7
\end{aligned}
```

So keep these two questions apart:

| Question | You know | Do this |
|---|---|---|
| What is $`f(5)`$? | what goes in | calculate |
| When is $`f(x) = 5`$? | what comes out | solve |

For the second question, there may be several answers, or none. That's fine. Only the way **out** has to be the only one.

> [!TIP]
> The [math tools](/math) know this notation. Type `f(x) = x^2 - 4x, f(-3)`, with a comma between the rule and the question.

## Practice

1. Let $`f(x) = 5x - 8`$. What is $`f(4)`$?
2. Let $`f(x) = 5x - 8`$. What is $`f(-2)`$?
3. Let $`g(x) = x^2 + 3x`$. What is $`g(-5)`$?
4. Let $`h(x) = 10 - x^2`$. What is $`h(4)`$?
5. Let $`f(x) = \frac{12}{x + 1}`$. What is $`f(2) + f(3)`$?
6. Let $`f(x) = 3x + 2`$. What is $`f(a + 4)`$, multiplied out?
7. Let $`g(x) = x^2`$. What is $`g(a + 3)`$, multiplied out?
8. Let $`f(x) = 4x - 7`$. For which $`x`$ is $`f(x) = 9`$?
9. Let $`g(x) = x^2 - 2x`$. For which $`x`$ is $`g(x) = 15`$?
10. Each person has one birthday. Is "the birthday of a person" a function? And "the person with this birthday"?

:::solution Answers
1. $`12`$, from $`5 \cdot 4 - 8`$.
2. $`-18`$, from $`5 \cdot (-2) - 8`$.
3. $`10`$, from $`(-5)^2 + 3 \cdot (-5) = 25 - 15`$.
4. $`-6`$. The minus sign isn't squared: $`10 - 16`$.
5. $`7`$, from $`4 + 3`$.
6. $`3a + 14`$, from $`3(a + 4) + 2`$.
7. $`a^2 + 6a + 9`$. It's the square of the whole sum.
8. $`x = 4`$, from $`4x = 16`$.
9. $`x = 5 \text{ or } x = -3`$. Bring everything to one side and factor: $`(x - 5)(x + 3) = 0`$.
10. The first one is: one person, one birthday. The second one isn't, because many people share a day.
:::

## Self-check

> [!CHECK]
> - What does "exactly one" mean in the definition of a function?
> - What's the difference between $`f(5)`$ and $`f(x) = 5`$?
> - Why do you put parentheses around what goes in?

## Checkpoint

A rule is hard to imagine, and a picture isn't. Next, you'll see a whole function at once: [AT1](/tracks/algebra-2/at01-read-it-off-a-graph).
