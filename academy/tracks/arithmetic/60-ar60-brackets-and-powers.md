---
title: "AR60: Brackets and powers"
group: "Unit 4: Negative numbers"
summary: A pair of brackets decides between 9 and -9.
---
## What you'll learn

- how to work out powers of negative numbers
- why $`(-3)^2`$ and $`-3^2`$ are different
- how to see the sign without calculating

## The minus goes along

$`(-3)^2`$ means: take $`-3`$ two times as a factor.

```math
(-3)^2 = (-3) \times (-3) = 9
```

And $`(-2)^3 = (-2) \times (-2) \times (-2) = -8`$. Count the minus signs, as in [AR58](/tracks/arithmetic/ar58-minus-times-minus): with the exponent 3, there are three of them.

| Power | Minus signs | Answer |
|---|---|---|
| (-2)^1 | 1 | -2 |
| (-2)^2 | 2 | 4 |
| (-2)^3 | 3 | -8 |
| (-2)^4 | 4 | 16 |
| (-2)^5 | 5 | -32 |

> [!NOTE]
> A negative number to an **even** power is **positive**. To an **odd** power, it's **negative**.

So a square is never negative. Whatever you multiply by itself, both signs are the same.

## Without brackets

And $`-3^2`$? The exponent belongs only to what's **right before it**, and that's the 3. So first square, and then take the opposite:

```math
-3^2 = -(3 \times 3) = -9
```

> [!PITFALL]
> $`(-3)^2 = 9`$, but $`-3^2 = -9`$. That's probably the mistake that costs the most points in all of algebra. If the minus should be squared, too, it needs brackets.

You know the reason from [AR14](/tracks/arithmetic/ar14-the-same-number-again): powers come before times. And the minus in front is a times $`-1`$.

Careful with programs: a spreadsheet such as Excel reads `-3^2` as $`(-3)^2`$ and shows 9. In Python, `-3**2` is $`-9`$. If you type a formula, use brackets, and it's right everywhere.

## Powers of minus one

$`(-1)^{50}`$? Fifty minus signs are an even number, so 1. And $`(-1)^{51} = -1`$. It only jumps back and forth between 1 and $`-1`$.

## Two answers

*Which number, multiplied by itself, is 49?* 7 is. But $`-7`$ is, too: $`(-7) \times (-7) = 49`$. For every positive square, there are two numbers. You'll need that in algebra, when you solve equations with a square.

> [!TIP]
> `signs((-2)^5)` ([try it](/math#signs%28%28-2%29%5E5%29)) counts the minus signs in a power.

## Practice

1. $`(-5)^2`$
2. $`-5^2`$
3. $`(-3)^3`$
4. $`(-1)^{100}`$
5. $`(-10)^3`$
6. $`(-0.5)^2`$
7. $`-(-2)^2`$
8. $`(-4)^2 - 4^2`$

Find the number:

9. Which negative number, multiplied by itself, is 81?

:::solution Answers
1. $`25`$
2. $`-25`$
3. $`-27`$
4. $`1`$. 100 is even.
5. $`-1000`$
6. $`0.25`$
7. $`-4`$: the power is 4, and there's one more minus in front.
8. $`0`$: $`16 - 16`$
9. $`-9`$
:::

## Self-check

> [!CHECK]
> - Which part does the exponent in -7^2 belong to?
> - Which sign does (-6)^9 have?
> - Why is a square never negative?

## Checkpoint

You have all the pieces now. In [AR61](/tracks/arithmetic/ar61-what-comes-first-below-zero), you put them into one long calculation, in the right order.
