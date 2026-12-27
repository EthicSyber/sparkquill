---
title: "AT13: A root for minus one"
group: "Unit 2: Complex numbers"
summary: No number on the number line has the square -1. So let's make one, call it i, and see what happens.
---
## What you'll learn

- what $`i`$ is, and why it's allowed
- how to write the square root of any negative number
- which rule for roots you have to watch now

## Numbers were invented before

*Solve $`x + 5 = 3`$.* With the numbers you count with, that can't be done. So people invented negative numbers. *Solve $`3x = 2`$.* That can't be done with whole numbers, so there are fractions. And for $`x^2 = 2`$, there are roots.

Each time, an equation had no solution, a new kind of number gave it one, and the old rules still worked. Now take this equation:

```math
x^2 = -1
```

The square of a positive number is positive, and so is the square of a negative one. Nothing on the number line solves it. So people did the same thing again.

## The number i

> **$`i`$ is a number with $`i^2 = -1`$.**

That's all you have to know about it. Everything else follows from the rules you already use. For example, $`3i`$ is 3 times $`i`$, and $`2i + 5i = 7i`$, just as with any letter.

It's called the **imaginary unit**. The name is a leftover from a time when people didn't trust it. $`i`$ is no more made up than -1 is, and today every phone and every power grid is designed with it.

The numbers on the number line are called **real** numbers, to tell them apart.

> [!PITFALL]
> $`i`$ is a number and not a variable. You never solve for it, and you never put something in for it. Its value is fixed.

## Roots of negative numbers

*What's a number whose square is -9?* Try $`3i`$:

```math
(3i)^2 = 3^2 \cdot i^2 = 9 \cdot (-1) = -9
```

So $`\sqrt{-9} = 3i`$. In general, take the minus sign out first, as an $`i`$:

> **For a positive number $`a`$: $`\sqrt{-a} = i\sqrt{a}`$**

*Simplify $`\sqrt{-12}`$.* First the $`i`$, then the root as usual:

```math
\sqrt{-12} = i\sqrt{12} = i\sqrt{4 \cdot 3} = 2i\sqrt{3}
```

> [!TIP]
> Write the $`i`$ in **front** of the root. In $`\sqrt{3}i`$, it's too easy to read it as if it stood under the root.

## The rule that breaks

For positive numbers, $`\sqrt{a} \cdot \sqrt{b} = \sqrt{ab}`$. With two negative numbers, it goes wrong. Compare:

- With $`i`$ first: $`\sqrt{-4} \cdot \sqrt{-9} = 2i \cdot 3i = 6i^2 = -6`$. That's right.
- With the old rule: $`\sqrt{(-4) \cdot (-9)} = \sqrt{36} = 6`$. That has the wrong sign.

> [!PITFALL]
> Take the $`i`$ out of every root **before** you multiply. The rule for the product of roots needs numbers that aren't negative.

## Solve with it

*Solve $`x^2 = -25`$.* As with $`x^2 = 25`$, there are two solutions, because the minus sign disappears in the square:

```math
x = 5i \text{ or } x = -5i
```

Check the second one: $`(-5i)^2 = 25i^2 = -25`$.

## Practice

1. Simplify $`\sqrt{-49}`$.
2. Simplify $`\sqrt{-20}`$.
3. Simplify $`-\sqrt{-16}`$.
4. Calculate $`(4i)^2`$.
5. Calculate $`8i - 11i`$.
6. Calculate $`\sqrt{-2} \cdot \sqrt{-8}`$.
7. Calculate $`\sqrt{-3} \cdot \sqrt{12}`$.
8. Solve $`x^2 = -64`$.
9. Solve $`x^2 + 7 = 0`$.
10. Solve $`4x^2 + 9 = 0`$.

:::solution Answers
1. $`7i`$
2. $`2i\sqrt{5}`$, from $`i\sqrt{4 \cdot 5}`$.
3. $`-4i`$. The minus sign in front stays.
4. $`-16`$, from $`16i^2`$.
5. $`-3i`$
6. $`-4`$, from $`i^2 \cdot \sqrt{16}`$.
7. $`6i`$. Only one of the two is negative, so there's only one $`i`$.
8. $`x = 8i \text{ or } x = -8i`$
9. $`x = i\sqrt{7} \text{ or } x = -i\sqrt{7}`$
10. $`x = \frac{3i}{2} \text{ or } x = -\frac{3i}{2}`$, from $`x^2 = -\frac{9}{4}`$.
:::

## Self-check

> [!CHECK]
> - What is $`i^2`$?
> - Why can't $`i`$ lie on the number line?
> - What do you do first when you multiply $`\sqrt{-5} \cdot \sqrt{-5}`$?

## Checkpoint

$`3i`$ is a new number, and 2 is an old one. What is $`2 + 3i`$? [AT14](/tracks/algebra-2/at14-two-parts).
