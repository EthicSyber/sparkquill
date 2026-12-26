---
title: "AL0: The arithmetic you need"
group: "Unit 1: Solving equations"
summary: Order of operations, negative numbers and fractions, with the reasons behind the rules, because algebra uses them on every line.
---
## What you'll learn

- which part of a calculation comes first
- how to add, subtract, multiply and divide negative numbers
- how to work with fractions
- the two ways to undo: opposites and reciprocals

If you can do the practice at the end without a mistake, go straight on to [AL1](/tracks/algebra/al01-what-an-equation-says).

## What comes first

What is $`2 + 3 \cdot 4`$? Going from left to right you'd get 20. The answer is 14, because everyone agreed that multiplying comes before adding. Without an agreement like that, the same line would mean different things to different people.

The order is:

1. what's inside **parentheses**
2. **powers**, such as $`3^2`$
3. **multiplying and dividing**, from left to right
4. **adding and subtracting**, from left to right

```math
\begin{aligned}
20 - 2 \cdot (1 + 3)^2 \div 4 &= 20 - 2 \cdot 4^2 \div 4 \\
&= 20 - 2 \cdot 16 \div 4 \\
&= 20 - 32 \div 4 \\
&= 20 - 8 \\
&= 12
\end{aligned}
```

Write one line per step, as above. It feels slow, and it's how you find a mistake later.

> [!PITFALL]
> Multiplying doesn't come before dividing. They're equally strong, so you go from left to right: $`12 \div 3 \cdot 2 = 8`$, not 2. The same holds for adding and subtracting: $`10 - 4 + 3 = 9`$.

A fraction bar works like parentheses. Everything above it is one number, and everything below it is another:

```math
\frac{8 + 4}{5 - 2} = \frac{12}{3} = 4
```

## Negative numbers

Put the numbers on a line. Adding a positive number moves to the right, and adding a negative number moves to the left.

```graph
alt: A number line. A point starts at a and moves b steps, to a + b.
x: -10..10
y: -2..2
slider a = 3 (-5..5 step 1)
slider b = -5 (-5..5 step 1)
point (a, 0) "start"
vector (a, 1) (a + b, 1) "move"
point (a + b, 0) "end"
show "Start + move" = a + b
```

Move the sliders until you can say where the end will be before you look.

**Subtracting a number is adding its opposite.** The opposite of 5 is -5, and the opposite of -5 is 5:

- $`3 - 5 = 3 + (-5) = -2`$
- $`3 - (-5) = 3 + 5 = 8`$

Taking away a debt of 5 leaves you 5 richer, which is why two minus signs in a row become a plus.

**Multiplying and dividing:** the same signs give a positive number, different signs give a negative one.

- $`(-4) \cdot 3 = -12`$
- $`(-4) \cdot (-3) = 12`$
- $`(-12) \div 4 = -3`$
- $`(-12) \div (-4) = 3`$

Why is negative times negative positive? Look at the pattern. Each line is 4 more than the one before:

```math
\begin{aligned}
(-4) \cdot 2 &= -8 \\
(-4) \cdot 1 &= -4 \\
(-4) \cdot 0 &= 0 \\
(-4) \cdot (-1) &= 4 \\
(-4) \cdot (-2) &= 8
\end{aligned}
```

Any other answer would break the pattern.

> [!PITFALL]
> $`-3^2 = -9`$, but $`(-3)^2 = 9`$. A power belongs only to what stands directly in front of it. In the first one that's the 3, without its sign.

## Fractions

A fraction is a division: $`\frac{3}{4} = 3 \div 4 = 0.75`$. If you multiply or divide the top and the bottom by the same number, its value stays the same:

```math
\frac{6}{8} = \frac{6 \div 2}{8 \div 2} = \frac{3}{4}
```

**To add or subtract**, make the bottoms equal first. Thirds and halves are pieces of different sizes, but both can be cut into sixths:

```math
\frac{1}{2} + \frac{1}{3} = \frac{3}{6} + \frac{2}{6} = \frac{5}{6}
```

**To multiply**, multiply the tops and multiply the bottoms:

```math
\frac{2}{3} \cdot \frac{4}{5} = \frac{8}{15}
```

**To divide**, multiply by the fraction turned upside down:

```math
\frac{2}{3} \div \frac{4}{5} = \frac{2}{3} \cdot \frac{5}{4} = \frac{10}{12} = \frac{5}{6}
```

## The two ways to undo

Solving an equation is undoing what happened to a number. Everything you need for that is here:

| What happened | How to undo it | Why it works |
|---|---|---|
| 7 was added | subtract 7 | $`7 - 7 = 0`$, and adding 0 changes nothing |
| 7 was subtracted | add 7 | $`-7 + 7 = 0`$ |
| it was multiplied by 7 | divide by 7 | $`7 \div 7 = 1`$, and multiplying by 1 changes nothing |
| it was divided by 7 | multiply by 7 | $`\frac{1}{7} \cdot 7 = 1`$ |

A number and its **opposite** add up to 0. A number and its **reciprocal** multiply to 1: the reciprocal of $`\frac{2}{3}`$ is $`\frac{3}{2}`$, because $`\frac{2}{3} \cdot \frac{3}{2} = 1`$. Only 0 has no reciprocal, so you can never undo multiplying by 0.

## Practice

Work these out by hand.

1. $`5 + 2 \cdot 6`$
2. $`(5 + 2) \cdot 6`$
3. $`18 \div 3 \cdot 2 - 4`$
4. $`-8 + 3`$
5. $`-8 - (-3)`$
6. $`(-6) \cdot (-7)`$
7. $`4 - 3 \cdot (2 - 5)`$
8. $`\frac{3}{4} - \frac{1}{6}`$
9. $`\frac{3}{5} \cdot \frac{10}{9}`$
10. $`\frac{-4 + 10}{2 - 5}`$

:::solution Answers
1. $`17`$. Multiply first.
2. $`42`$. The parentheses come first.
3. $`8`$. From left to right: $`18 \div 3 = 6`$, then $`6 \cdot 2 = 12`$, then $`12 - 4 = 8`$.
4. $`-5`$
5. $`-5`$. Subtracting -3 is adding 3.
6. $`42`$
7. $`13`$. The parentheses are $`-3`$, then $`3 \cdot (-3) = -9`$, and $`4 - (-9) = 13`$.
8. $`\frac{7}{12}`$. In twelfths: $`\frac{9}{12} - \frac{2}{12} = \frac{7}{12}`$.
9. $`\frac{2}{3}`$. Multiplied out it's $`\frac{30}{45}`$, and both can be divided by 15.
10. $`-2`$. The bar works like parentheses: $`6 \div (-3) = -2`$.
:::

For more, play [Endless arithmetic](/decks/generate:arithmetic).

## Self-check

> [!CHECK]
> - Why is $`2 + 3 \cdot 4`$ not 20?
> - What's the difference between $`-3^2`$ and $`(-3)^2`$?
> - What do you do to undo "multiplied by $`\frac{2}{3}`$"?

## Checkpoint

You can trust your arithmetic, and you know how to undo each operation. Next: [AL1](/tracks/algebra/al01-what-an-equation-says), where a number goes missing.
