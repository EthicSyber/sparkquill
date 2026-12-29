---
title: "AB27: Calculate with whole classes"
group: "Unit 2: Inside a group"
summary: Even plus odd is odd. You can calculate with whole sets of numbers, and a normal subgroup is what makes it work.
---
## What you'll learn

- how cosets become the members of a new group
- why the subgroup has to be normal
- what's left if you ignore some differences

## Even and odd

```math
\text{even} + \text{odd} = \text{odd} \qquad \text{odd} + \text{odd} = \text{even}
```

You've known that for ages. But look again: "even" and "odd" aren't numbers. They're cosets of $`2\mathbb{Z}`$, two endless sets. You take one number of each, add them, and see in which set you land. And it never matters which ones you take.

> [!NOTE]
> If $`N`$ is a **normal** subgroup of $`G`$, then its cosets are a group: $`aN \cdot bN = abN`$. It's called the **quotient group** $`G/N`$, and it has $`\dfrac{|G|}{|N|}`$ members.

$`N`$ itself is the member that does nothing. And $`a^{-1}N`$ undoes $`aN`$.

So $`\mathbb{Z}/12\mathbb{Z}`$ is the clock with 12 numbers. That's where clocks come from: 5 on a clock was never one number, it's all of 5, 17, 29 and so on.

## Why normal?

Someone takes $`an`$ instead of $`a`$, with some $`n`$ of $`N`$. Does the product stay in the same coset?

> $`an \cdot b = ab \cdot b^{-1}nb`$. If $`N`$ is normal, then $`b^{-1}nb`$ is in $`N`$ again, so it's in $`abN`$. ∎

If it isn't normal, it goes wrong. Take $`H = \{e, f\}`$ in $`D_4`$. $`tH`$ is $`\{t, tf\}`$. With $`t`$, you get $`t \cdot t = t^2`$. With $`tf`$, you get $`tf \cdot tf = e`$. These two are in different cosets, so "$`tH`$ times $`tH`$" makes no sense.

## The square without the half turn

Take $`N = \{e, t^2\}`$ in $`D_4`$. There are four cosets: $`N`$, $`tN = \{t, t^3\}`$, $`fN = \{f, t^2 f\}`$ and $`tfN = \{tf, t^3 f\}`$.

| | $`N`$ | $`tN`$ | $`fN`$ | $`tfN`$ |
|---|---|---|---|---|
| $`N`$ | $`N`$ | $`tN`$ | $`fN`$ | $`tfN`$ |
| $`tN`$ | $`tN`$ | $`N`$ | $`tfN`$ | $`fN`$ |
| $`fN`$ | $`fN`$ | $`tfN`$ | $`N`$ | $`tN`$ |
| $`tfN`$ | $`tfN`$ | $`fN`$ | $`tN`$ | $`N`$ |

Everybody undoes themselves. That's the group of the rectangle, $`Z_2 \times Z_2`$. If you ignore half turns, the square's group becomes commutative.

A bigger surprise: in $`S_4`$, ignore the double swaps. The subgroup $`V = \{e, (1 2)(3 4), (1 3)(2 4), (1 4)(2 3)\}`$ is normal, and $`S_4/V`$ has 6 members. It's $`S_3`$! You can see it: there are three ways to split 4 things into two pairs, and every permutation of the 4 things permutes these three ways.

> [!PITFALL]
> $`G/N`$ isn't a part of $`G`$. Its members are sets. Sometimes there's a copy of it inside $`G`$, sometimes not: $`Z_4/\langle 2 \rangle`$ has 2 members, but $`Z_4`$ isn't $`Z_2 \times Z_2`$.

> [!TIP]
> `quotient(D_4, {e, t^2})` ([try it](/math#quotient%28D_4%2C%20%7Be%2C%20t%5E2%7D%29)) makes the table and names the group.

## Practice

How many members does it have?

1. $`Z_{12}/\langle 3 \rangle`$
2. $`S_5/A_5`$
3. $`D_6/\{e, t^3\}`$
4. $`G/G`$ for any finite group $`G`$

And now:

5. What's $`(3 + 5\mathbb{Z}) + (4 + 5\mathbb{Z})`$? Give the number from 0 to 4 in this coset.
6. What's the order of $`2 + \langle 6 \rangle`$ in $`Z_{12}/\langle 6 \rangle`$?
7. Is $`Z_{20}/\langle 4 \rangle`$ cyclic?
8. Is $`D_4/\{e, t^2\}`$ cyclic?
9. Is a quotient of a commutative group always commutative?

:::solution Answers
1. $`3`$, because $`\frac{12}{4} = 3`$.
2. $`2`$: even and odd.
3. $`6`$, because $`\frac{12}{2} = 6`$.
4. $`1`$. If you ignore everything, only one thing is left.
5. $`2`$, because $`3 + 4 = 7`$.
6. $`3`$. Three times 2 is 6, and that's in $`\langle 6 \rangle`$.
7. Yes. It's the clock with 4 numbers, made by 1.
8. No. Everybody undoes themselves.
9. Yes. $`abN = baN`$, because $`ab = ba`$.
:::

## Self-check

> [!CHECK]
> - What are the members of $`G/N`$?
> - What goes wrong if the subgroup isn't normal?
> - What's $`D_4`$ without the half turn?
