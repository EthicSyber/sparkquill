---
title: "AB28: Maps that keep the rule"
group: "Unit 2: Inside a group"
summary: Logarithms turn times into plus. The sign turns permutations into plus and minus. What do they have in common?
---
## What you'll learn

- what a homomorphism is
- which ones you've used for years
- what follows from a single equation

## You know many of them

```math
\ln(a \cdot b) = \ln a + \ln b
```

It doesn't matter whether you multiply first and take the logarithm afterwards, or take logarithms first and then add. That's why slide rules work. Here are more:

| Map | From | To | The rule |
|---|---|---|---|
| logarithm | positive numbers, $`\cdot`$ | all numbers, $`+`$ | $`\ln(ab) = \ln a + \ln b`$ |
| power of 2 | whole numbers, $`+`$ | positive numbers, $`\cdot`$ | $`2^{a + b} = 2^a \cdot 2^b`$ |
| rest | whole numbers, $`+`$ | $`Z_{12}`$ | the rest of a sum is the sum of the rests |
| sign | $`S_n`$ | $`\{1, -1\}`$, $`\cdot`$ | even and odd make odd |
| determinant | matrices with an inverse | numbers without 0, $`\cdot`$ | $`\det(AB) = \det A \cdot \det B`$ |

> [!NOTE]
> A **homomorphism** is a map $`\varphi`$ from a group to a group with $`\varphi(ab) = \varphi(a)\varphi(b)`$ for all $`a`$ and $`b`$.

On the left, you use the operation of the first group. On the right, the operation of the second one.

If the map is also one to one and reaches everything, the groups are the same: that's an isomorphism from [AB15](/tracks/abstract-algebra/ab15-same-group-other-clothes). The logarithm is one, so the positive numbers with $`\cdot`$ and all numbers with $`+`$ are the same group.

## What follows

From this one equation, you get a lot for free:

1. **$`e`$ goes to $`e`$.** $`\varphi(e) = \varphi(ee) = \varphi(e)\varphi(e)`$. Cancel, and $`\varphi(e) = e`$.
2. **Undoing goes to undoing.** $`\varphi(a)\varphi(a^{-1}) = \varphi(e) = e`$, so $`\varphi(a^{-1}) = \varphi(a)^{-1}`$.
3. **Powers go to powers.** $`\varphi(a^n) = \varphi(a)^n`$.
4. **Orders divide.** If $`a^n = e`$, then $`\varphi(a)^n = e`$. So the order of $`\varphi(a)`$ divides the order of $`a`$.

And because everything is made of the generators, **it's enough to know where the generators go**. If a map from the whole numbers sends 1 to 4, then 7 goes to 28. There's no choice left.

## When it isn't one

$`x + 1`$ on the whole numbers looks harmless. But $`(a + b) + 1`$ isn't $`(a + 1) + (b + 1)`$. The quickest test is the first point: 0 goes to 1, and not to 0.

And $`x^2`$? For the fractions with $`\cdot`$, it works, because $`(ab)^2 = a^2 b^2`$. For numbers with $`+`$, it doesn't: $`(a + b)^2`$ isn't $`a^2 + b^2`$. If the order matters, squaring fails, too: $`(ab)^2 = abab`$, and that's not $`aabb`$.

> [!PITFALL]
> $`e`$ goes to $`e`$ is only a first test. $`x^3`$ sends 0 to 0, but $`(1 + 1)^3 = 8`$, and $`1^3 + 1^3 = 2`$.

> [!TIP]
> `keepsrule(2^x, x, Z_4, U_5)` ([try it](/math#keepsrule%282%5Ex%2C%20x%2C%20Z_4%2C%20U_5%29)) tests a map with every pair of members, and `keepsrule(x^2, x, D_4, D_4)` ([try it](/math#keepsrule%28x%5E2%2C%20x%2C%20D_4%2C%20D_4%29)) shows a pair that breaks the rule.

## Practice

Does the map keep the rule?

1. $`3x`$, on the whole numbers with $`+`$
2. $`x + 1`$, on the whole numbers with $`+`$
3. $`x^2`$, on the fractions without 0 with $`\cdot`$
4. $`x^2`$, on the whole numbers with $`+`$
5. $`|x|`$, on the numbers without 0 with $`\cdot`$
6. $`x^{-1}`$, on $`S_3`$

And now, $`\varphi`$ is a homomorphism.

7. It goes from the whole numbers to the whole numbers, and $`\varphi(1) = 4`$. What's $`\varphi(7)`$?
8. It goes from the whole numbers to $`U_7`$, and $`\varphi(1) = 3`$. What's $`\varphi(4)`$?
9. $`a`$ has the order 6. Can $`\varphi(a)`$ have the order 4?

:::solution Answers
1. Yes. $`3(a + b) = 3a + 3b`$.
2. No. 0 doesn't go to 0.
3. Yes. $`(ab)^2 = a^2 b^2`$.
4. No. $`(1 + 1)^2 = 4`$, but $`1^2 + 1^2 = 2`$.
5. Yes. $`|ab| = |a| \cdot |b|`$.
6. No. $`(ab)^{-1} = b^{-1} a^{-1}`$, in the wrong order.
7. $`28`$. 7 is seven ones, and each one goes to 4.
8. $`4`$. $`3^4 = 81 = 7 \cdot 11 + 4`$.
9. No. 4 doesn't divide 6.
:::

## Self-check

> [!CHECK]
> - What does a homomorphism do with a product?
> - Where does $`e`$ go, and why?
> - Why is it enough to know where the generators go?
