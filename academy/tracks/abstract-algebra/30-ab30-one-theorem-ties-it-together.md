---
title: "AB30: One theorem ties it together"
group: "Unit 2: Inside a group"
summary: Ignore what a map forgets, and what's left is exactly what it reaches. That's the most important theorem of the unit.
---
## What you'll learn

- how kernel, quotient and image fit together
- how to find out what a quotient is, without a table
- how the sizes tell you which maps are impossible

## Everything in one line

A map $`\varphi`$ sends whole cosets of its kernel to single members. So instead of members, let it start from cosets. Nothing gets lost any more, and it's one to one:

> [!NOTE]
> **The first isomorphism theorem:** for every homomorphism $`\varphi`$ from $`G`$ to another group,
>
> $`G / \text{kernel} \cong \text{image}`$

> Why? Send the coset $`aK`$ to $`\varphi(a)`$. It doesn't matter which member of the coset you take, because all of them go to the same place. Different cosets go to different places. It reaches the whole image. And it keeps the rule, because $`\varphi`$ does. ∎

And if you only count:

```math
|G| = |\text{kernel}| \cdot |\text{image}|
```

For $`3x`$ on the clock with 12 numbers, that's $`12 = 3 \cdot 4`$. Linear algebra has the same theorem, with dimensions: nothing disappears, as in [LA37](/tracks/linear-algebra/la37-nothing-disappears).

## What's this quotient?

To find out what $`G/N`$ is, look for a map that forgets exactly $`N`$:

- **$`\mathbb{Z}/12\mathbb{Z}`$.** The rest after dividing by 12 forgets $`12\mathbb{Z}`$ and reaches the whole clock. So it's $`Z_{12}`$.
- **$`S_n/A_n`$.** The sign forgets $`A_n`$ and reaches 1 and $`-1`$. So it's a group with 2 members.
- **$`\mathbb{R}/\mathbb{Z}`$.** All numbers, and you ignore the whole ones. Send $`x`$ to the point on a circle after $`x`$ full turns. That forgets exactly the whole numbers. So it's a **circle**.
- **$`D_4/\{e, t^2\}`$.** Look at what a move does with the two diagonals and with the two middle lines. Each pair can stay or change places. The half turn changes nothing there. So it's $`Z_2 \times Z_2`$.

## Which maps can't exist?

The image is a subgroup of the second group, so its size divides that one. And it divides the size of the first group, because of the theorem.

**An example.** Which maps go from a group with 8 members to a group with 15? The size of the image divides 8 and 15. So it's 1, and everything goes to $`e`$. There's no other map.

**Another one.** Is there a map from $`S_3`$ onto $`Z_3`$? The kernel would have $`\frac{6}{3} = 2`$ members, and it would be normal. But the subgroups of $`S_3`$ with 2 members aren't normal. So there's none.

> [!PITFALL]
> $`G`$ isn't always kernel $`\times`$ image. $`Z_4`$ has a map with the kernel $`\{0, 2\}`$ and an image with 2 members, but $`Z_4`$ isn't $`Z_2 \times Z_2`$.

> [!TIP]
> `quotient(S_4, {e, (1, 2)(3, 4), (1, 3)(2, 4), (1, 4)(2, 3)})` ([try it](/math#quotient%28S_4%2C%20%7Be%2C%20%281%2C%202%29%283%2C%204%29%2C%20%281%2C%203%29%282%2C%204%29%2C%20%281%2C%204%29%282%2C%203%29%7D%29)) names a quotient, and `whichgroup(U_15)` ([try it](/math#whichgroup%28U_15%29)) names any small group.

## Practice

1. A map from a group with 24 members has a kernel with 4 members. How many members does the image have?
2. A map from a group with 30 members reaches 10 members. How many members does the kernel have?
3. How many members does the image of $`5x`$ on $`Z_{20}`$ have?
4. How many members does the kernel of $`5x`$ on $`Z_{20}`$ have?
5. How many members does a map from $`Z_7`$ to $`Z_5`$ reach, if it keeps the rule?
6. Is there a map that keeps the rule from $`S_3`$ onto a group with 2 members?
7. Is there a map that keeps the rule from $`S_3`$ onto a group with 3 members?
8. The kernel of $`3x`$ on $`Z_{12}`$ is $`\{0, 4, 8\}`$. Is $`Z_{12}/\{0, 4, 8\}`$ cyclic?
9. Which numbers go to 1, if you send every number except 0 to its absolute value? Write a set.

:::solution Answers
1. $`6`$, because $`\frac{24}{4} = 6`$.
2. $`3`$, because $`\frac{30}{10} = 3`$.
3. $`4`$: 0, 5, 10 and 15.
4. $`5`$, because $`\frac{20}{4} = 5`$.
5. $`1`$. The size divides 7 and 5.
6. Yes, the sign.
7. No. The kernel would be a normal subgroup with 2 members.
8. Yes. It's the same as the image $`\{0, 3, 6, 9\}`$, a clock with 4 numbers.
9. $`\{-1, 1\}`$. So numbers without 0, up to their sign, are the positive numbers.
:::

## Self-check

> [!CHECK]
> - What does the first isomorphism theorem say?
> - How do you find out what a quotient is?
> - How do the sizes show that some maps can't exist?
