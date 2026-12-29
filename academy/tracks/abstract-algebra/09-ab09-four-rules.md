---
title: "AB9: Four rules"
group: "Unit 1: Symmetry and groups"
summary: Moves, shuffles and numbers follow the same four rules. Whatever you prove from the rules is true for all of them.
---
## What you'll learn

- the four rules of a group
- how to find out which rule is broken
- how to prove something for all groups at once

## What they have in common

You can do two moves of a square one after the other, and you get a move of a square. You can add two whole numbers, and you get a whole number. There's a move that does nothing, and there's the 0. Every move can be undone, and every number has a negative one.

It's always the same game. So let's write down its rules, and forget what it's played with.

> [!NOTE]
> A **group** is a set with an operation that makes one member out of two, so that:
>
> 1. **Closed:** the result is always in the set.
> 2. **Brackets don't matter:** $`(ab)c = a(bc)`$.
> 3. **Something does nothing:** there's a member $`e`$ with $`ea = ae = a`$ for every $`a`$.
> 4. **Everything can be undone:** every $`a`$ has a member $`a^{-1}`$ with $`a^{-1} a = a a^{-1} = e`$.

We write $`ab`$, no matter what the operation is. For numbers with $`+`$, it means $`a + b`$, and then $`e`$ is 0 and $`a^{-1}`$ is $`-a`$.

Notice what's **not** on the list: $`ab = ba`$. If that's always true, too, the group is called **commutative** or **abelian**, after the Norwegian Niels Henrik Abel. The turns of a square are commutative, and all eight moves together aren't.

## Which rule is broken?

| Set and operation | A group? | Why |
|---|---|---|
| whole numbers with $`+`$ | yes | $`e = 0`$ |
| 0, 1, 2, 3 and so on with $`+`$ | no | 3 can't be undone, because $`-3`$ is missing |
| odd numbers with $`+`$ | no | not closed: $`1 + 3 = 4`$ |
| whole numbers with $`-`$ | no | brackets matter: $`(5 - 3) - 1 = 1`$, but $`5 - (3 - 1) = 3`$ |
| fractions with $`\cdot`$ | no | 0 can't be undone |
| fractions without 0, with $`\cdot`$ | yes | $`e = 1`$ |
| $`S_n`$, one after the other | yes | $`e`$ moves nothing |

## Prove it once

Now comes the best part. From the four rules alone, you can prove things. And they're true for every group there is, also for those that nobody has found yet.

**There's only one $`e`$.** Suppose that $`e`$ and $`d`$ both do nothing. What's $`ed`$? Because $`e`$ does nothing, it's $`d`$. Because $`d`$ does nothing, it's $`e`$. So $`d = e`$. ∎

**You can cancel.** If $`ab = ac`$, then $`b = c`$: put $`a^{-1}`$ on the left of both sides. ∎

**There's only one way back.** If $`b`$ and $`c`$ both undo $`a`$, then $`ab = e = ac`$. Cancel $`a`$, and $`b = c`$. ∎

> [!PITFALL]
> If $`ab = ca`$, you **can't** cancel $`a`$. It's on the left once and on the right once. In a group that isn't commutative, $`b`$ and $`c`$ can be different.

> [!TIP]
> `isgroup(mod(a*b, 5), a, b, {1, 2, 3, 4})` ([try it](/math#isgroup%28mod%28a%2Ab%2C%205%29%2C%20a%2C%20b%2C%20%7B1%2C%202%2C%203%2C%204%7D%29)) checks all four rules, and `isgroup(mod(a - b, 5), a, b, {0, 1, 2, 3, 4})` ([try it](/math#isgroup%28mod%28a%20-%20b%2C%205%29%2C%20a%2C%20b%2C%20%7B0%2C%201%2C%202%2C%203%2C%204%7D%29)) shows which one is broken.

## Practice

Is it a group?

1. The even numbers with $`+`$
2. The numbers $`1`$ and $`-1`$ with $`\cdot`$
3. The positive whole numbers with $`\cdot`$
4. The three turns of a triangle, one after the other
5. The three flips of a triangle, one after the other
6. The numbers from 0 up with $`|a - b|`$, the distance of two numbers

Here's a strange operation for the whole numbers: $`a * b = a + b + 1`$. It's a group.

7. Which number is $`e`$?
8. Which number undoes 5?
9. What's $`x`$, if $`2 * x = 10`$?

:::solution Answers
1. Yes. The sum of two even numbers is even, 0 is even, and so is $`-a`$.
2. Yes. $`(-1) \cdot (-1) = 1`$, so each one undoes itself.
3. No. 2 can't be undone, because $`\frac{1}{2}`$ isn't whole.
4. Yes. Two turns make a turn, and each one can be turned back.
5. No. It isn't closed: two flips make a turn. And $`e`$ is missing.
6. No. Brackets matter: $`|1 - |2 - 3|| = 0`$, but $`||1 - 2| - 3| = 2`$.
7. $`-1`$, because $`a + (-1) + 1 = a`$.
8. $`-7`$, because $`5 + (-7) + 1 = -1`$, and that's $`e`$.
9. $`7`$, because $`2 + 7 + 1 = 10`$.
:::

## Self-check

> [!CHECK]
> - What are the four rules?
> - Which rule is missing that you know from adding and multiplying?
> - Why is there only one member that does nothing?
