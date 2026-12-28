---
title: "AR14: The same number again"
group: "Unit 1: Whole numbers"
summary: A power is short for multiplying the same number many times. It has its place in the order, too.
---
## What you'll learn

- how to read and work out a power
- why some powers are called squares and cubes
- where powers belong in the order

## Shorter than times

Adding the same number again and again got a short form: $`5 + 5 + 5 = 3 \times 5`$. Multiplying by the same number again and again has one, too:

```math
5 \times 5 \times 5 = 5^3 = 125
```

> [!NOTE]
> In $`5^3`$, the **base** 5 is the number that's multiplied, and the **exponent** 3 says **how many of them** there are. Read it as "5 to the power of 3".

> [!PITFALL]
> $`5^3`$ isn't $`5 \times 3`$. It's $`5 \times 5 \times 5`$, so 125 and not 15. If you aren't sure, write it out.

## Squares and cubes

$`4^2 = 16`$ is a square with 4 rows of 4. That's why the power 2 is called **squared**:

```graph
alt: A square on a grid. A slider sets its side, and the number of small squares in it is the side times itself.
x: -0.5..10.5
y: -0.5..10.5
xstep: 1
ystep: 1
size: equal
slider n = 4 (1..10 step 1)
polygon (0, 0) (n, 0) (n, n) (0, n)
show "side" = n
show "squares" = n^2
```

And $`4^3 = 64`$ is a cube made of small cubes, 4 long, 4 wide and 4 high. So the power 3 is called **cubed**.

It's worth knowing the squares by heart:

| 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 4 | 9 | 16 | 25 | 36 | 49 | 64 | 81 | 100 | 121 | 144 |

They have a nice pattern. From one to the next, you add 3, 5, 7, 9 and so on, always the next odd number. Look at the square above: to get from 4 to 5, you need a new row, a new column and the corner. That's $`4 + 4 + 1 = 9`$.

## Backwards: the root

*Which number times itself is 49?* It's 7. That's the **square root**, and it's written $`\sqrt{49} = 7`$. It undoes the square. For most numbers, such as 50, no whole number fits. How to deal with those comes much later, in [AL34](/tracks/algebra/al34-square-roots).

## Powers of ten

$`10^2 = 100`$, $`10^3 = 1000`$, $`10^6 = 1000000`$. **The exponent counts the zeros.** So the places from [AR0](/tracks/arithmetic/ar00-ten-digits-are-enough) are powers of ten, and a number is a sum of them:

```math
2407 = 2 \times 10^3 + 4 \times 10^2 + 0 \times 10 + 7
```

## Powers grow fast

Fold a piece of paper once, and it has 2 layers. Twice: 4 layers. Three times: 8. After 10 folds, it would be $`2^{10} = 1024`$ layers. You can try it, but you won't get past seven or so by hand.

## The order, complete

A power belongs only to the number it's written on. So it comes **before** times:

```math
2 \times 3^2 = 2 \times 9 = 18 \qquad (2 \times 3)^2 = 6^2 = 36
```

> [!NOTE]
> 1. **Brackets**
> 2. **Powers**
> 3. **Times and divided by**, from left to right
> 4. **Plus and minus**, from left to right

> [!TIP]
> `20 - 2*(1 + 3)^2/4` ([try it](/math#20%20-%202%2A%281%20%2B%203%29%5E2%2F4)) uses all four of them.

## Practice

1. $`6^2`$
2. $`2^5`$
3. $`10^4`$
4. $`1^{100}`$
5. $`3^2 + 4^2`$
6. $`(3 + 4)^2`$
7. $`50 - 2 \times 4^2`$
8. $`\sqrt{81}`$
9. $`12^2 = 144`$. What's $`13^2`$? Use the pattern.

:::solution Answers
1. $`36`$
2. $`32`$: 2, 4, 8, 16, 32.
3. $`10000`$. Four zeros.
4. $`1`$. Multiplying by 1 changes nothing, no matter how often.
5. $`25`$: $`9 + 16`$
6. $`49`$. The brackets come first: $`7^2`$. It isn't the same as the one before.
7. $`18`$: $`50 - 2 \times 16 = 50 - 32`$
8. $`9`$
9. $`169`$: $`144 + 12 + 12 + 1`$
:::

## Self-check

> [!CHECK]
> - What does each of the two numbers in $`7^4`$ say?
> - Why isn't $`2^3`$ equal to $`3^2`$?
> - What comes first in $`5 \times 2^3`$?

## Checkpoint

You can calculate with everything that a whole number can do. The last lesson of the unit is about the hard part: finding out **what** to calculate. [AR15](/tracks/arithmetic/ar15-from-words-to-numbers)
