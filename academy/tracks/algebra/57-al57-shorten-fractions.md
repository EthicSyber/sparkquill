---
title: "AL57: Shorten fractions with polynomials"
group: "Unit 6: Factoring"
summary: Factor above, factor below, and cancel what's the same. One condition stays behind.
---
## What you'll learn

- how to make a fraction with polynomials shorter
- which values of $`x`$ stay forbidden
- how to multiply and divide such fractions

## Like ordinary fractions

How do you shorten $`\frac{42}{70}`$? You find a common factor: $`\frac{3 \cdot 14}{5 \cdot 14} = \frac{3}{5}`$. With polynomials you do the same, and factoring shows you what's common:

```math
\begin{aligned}
\frac{x^2 - 9}{x^2 + 5x + 6} &= \frac{(x + 3)(x - 3)}{(x + 2)(x + 3)} \\
&= \frac{x - 3}{x + 2}
\end{aligned}
```

The $`x + 3`$ stands above and below, so it's divided out.

> [!PITFALL]
> Only factors can be canceled. In $`\dfrac{x^2 - 9}{x^2 + 5x + 6}`$ you may not cross out the two $`x^2`$, because they're terms of a sum. First factor, then cancel.

## What x can't be

You can't divide by 0. The denominator $`(x + 2)(x + 3)`$ is 0 for -2 and for -3, so the fraction has no value there.

After canceling you only see the -2. For $`x = -3`$, $`\dfrac{x - 3}{x + 2}`$ has a value, 6. The first fraction still has none. So the two are the same **except at -3**, and you should say so:

$`\dfrac{x - 3}{x + 2}`$, for $`x \ne -3`$

A graph shows what that means. $`\dfrac{x^2 - 1}{x - 1}`$ is $`x + 1`$, but not at 1. So its graph is a line with a single point missing:

```graph
alt: A rising line, y = x + 1. A small ring marks the place (1, 2), where the fraction has no value.
title: y = (x^2 - 1)/(x - 1)
size: equal
x: -3..4
y: -2..5
xstep: 1
ystep: 1
y = x + 1
circle (1, 2) 0.12
```

> [!TIP]
> Find the forbidden values **before** you cancel. Afterward they're hidden.

## Turned around

$`x - 5`$ and $`5 - x`$ look different, but one is the negative of the other. They cancel to -1:

```math
\begin{aligned}
\frac{x^2 - 5x}{5 - x} &= \frac{x (x - 5)}{-(x - 5)} \\
&= -x
\end{aligned}
```

## Multiply and divide

To multiply, write everything on one fraction line. But factor and cancel **before** you multiply out, or you'll have to factor something large afterward:

```math
\begin{aligned}
\frac{x^2 - 4}{x} \cdot \frac{3x^2}{x + 2} &= \frac{(x + 2)(x - 2) \cdot 3x^2}{x (x + 2)} \\
&= 3x (x - 2)
\end{aligned}
```

Dividing by a fraction is multiplying by it turned over:

```math
\begin{aligned}
\frac{x + 1}{x^2} \div \frac{x^2 - 1}{x} &= \frac{x + 1}{x^2} \cdot \frac{x}{(x + 1)(x - 1)} \\
&= \frac{1}{x (x - 1)}
\end{aligned}
```

When everything above the line is canceled, a 1 is left there, not nothing.

> [!NOTE]
> Adding such fractions needs a common denominator, as with numbers. That, and equations with $`x`$ below the line, come in algebra 2.

## Practice

Shorten.

1. $`\dfrac{x^2 + 4x}{x}`$
2. $`\dfrac{x^2 - 16}{x + 4}`$
3. $`\dfrac{x^2 + 7x + 10}{x^2 + 2x}`$
4. $`\dfrac{x^2 - 6x + 9}{x^2 - 9}`$
5. $`\dfrac{3 - x}{x^2 - 3x}`$
6. $`\dfrac{2x^2 + x - 1}{4x^2 - 1}`$
7. $`\dfrac{x^3 - 8}{x - 2}`$
8. $`\dfrac{x^2 - x}{6} \cdot \dfrac{3}{x - 1}`$
9. $`\dfrac{x^2 - 25}{x} \div (x + 5)`$
10. Which values can't $`x`$ have in $`\dfrac{x - 1}{x^2 - x}`$?

:::solution Answers
1. $`x + 4`$, for $`x \ne 0`$.
2. $`x - 4`$, for $`x \ne -4`$.
3. $`\dfrac{x + 5}{x}`$, for $`x \ne -2`$.
4. $`\dfrac{x - 3}{x + 3}`$, for $`x \ne 3`$.
5. $`-\dfrac{1}{x}`$, for $`x \ne 3`$.
6. $`\dfrac{x + 1}{2x + 1}`$, for $`x \ne \frac{1}{2}`$.
7. $`x^2 + 2x + 4`$, for $`x \ne 2`$.
8. $`\dfrac{x}{2}`$, for $`x \ne 1`$.
9. $`\dfrac{x - 5}{x}`$, for $`x \ne -5`$.
10. 0 and 1. Both make the denominator $`x (x - 1)`$ zero, although the 1 cancels.
:::

## The whole unit on one page

| You have | Do this | Lesson |
|---|---|---|
| anything | look for a common factor first | AL49 |
| four terms | group in pairs | AL50 |
| $`x^2 + bx + c`$ | two numbers with the product $`c`$ and the sum $`b`$ | AL51 |
| $`ax^2 + bx + c`$ | product $`a \cdot c`$, split the middle, group | AL52 |
| two squares with a minus sign | sum times difference | AL53 |
| two cubes | a short factor and a long one | AL53 |
| exponents 4, 2, 0 | a quadratic in $`x^2`$ | AL54 |
| no pattern at all | try the divisors of the constant, then divide | AL55 |
| an equation | everything to one side, factor, each factor 0 | AL56 |
| a fraction | factor above and below, cancel | AL57 |

## Self-check

> [!CHECK]
> - What may you cancel, and what not?
> - When do you look for the forbidden values?
> - What's $`\dfrac{x - 7}{7 - x}`$?

## Checkpoint

That's unit 6. Play the [Factoring](/decks/factoring) deck, where you type the answers. One question is still open: what about equations such as $`x^2 + 6x + 4 = 0`$, where no pair of numbers fits? The last unit of algebra is about **quadratic equations**, and it solves every one of them.
