---
title: "DM13: Dominoes"
group: "Unit 1: Logic and proofs"
summary: If the first one falls, and each one knocks over the next, then all of them fall.
---
## What you'll learn

- how a proof by induction works
- how to use it for sums
- why both steps are needed

## A pattern

```math
\begin{aligned} 1 &= 1 \\ 1 + 3 &= 4 \\ 1 + 3 + 5 &= 9 \\ 1 + 3 + 5 + 7 &= 16 \end{aligned}
```

The sum of the first $`n`$ odd numbers seems to be $`n^2`$. Will that go on forever?

## The idea

Think of a long row of dominoes. You know two things:

1. The first one falls.
2. Whenever one falls, it knocks over the next one.

Then all of them fall, even if the row never ends. That's **induction**, and it needs just these two steps:

1. **Base case:** the statement is right for the first number.
2. **Induction step:** **if** it's right for some $`n`$, **then** it's also right for $`n + 1`$.

## The proof

**$`1 + 3 + 5 + \ldots + (2n - 1) = n^2`$ for all $`n \ge 1`$.**

> **Base case:** for $`n = 1`$, both sides are 1.
>
> **Induction step:** suppose it's right for some $`n`$. The next odd number is $`2n + 1`$. Add it on both sides:
>
> $`1 + 3 + \ldots + (2n - 1) + (2n + 1)`$ $`= n^2 + (2n + 1)`$ $`= (n + 1)^2`$.
>
> That's exactly the statement for $`n + 1`$. ∎

You can see the step, too. An L-shaped strip turns one square into the next one:

```graph
alt: A large square of n by n unit squares. An L-shaped strip with 2n + 1 unit squares makes it one larger. The size can be changed with a slider.
title: From n^2 to (n + 1)^2
size: equal
x: 0..8
y: 0..8
xstep: 1
ystep: 1
slider n = 3 (1..7 step 1)
polygon (0, 0) (n, 0) (n, n) (0, n)
polygon (n, 0) (n + 1, 0) (n + 1, n + 1) (0, n + 1) (0, n) (n, n)
show "square" = n^2
show "strip" = 2n + 1
show "together" = (n + 1)^2
```

## "But you suppose what you want to prove!"

It looks like it, but no. You don't say that it's right for all numbers. You only say: **if** it holds at one place, it holds at the next. That's a statement about the push from one domino to the next one. Whether the first one falls is a question of its own.

## The famous one

As a boy, Gauss is said to have added the numbers from 1 to 100 in his head. The formula is

```math
1 + 2 + 3 + \ldots + n = \frac{n(n + 1)}{2}
```

> **Base case:** $`\frac{1 \cdot 2}{2} = 1`$.
>
> **Induction step:** suppose it's right for some $`n`$. Then
>
> $`\frac{n(n + 1)}{2} + (n + 1)`$ $`= \frac{n(n + 1) + 2(n + 1)}{2}`$ $`= \frac{(n + 1)(n + 2)}{2}`$,
>
> and that's the formula for $`n + 1`$. ∎

For 100, it gives $`\frac{100 \cdot 101}{2} = 5050`$.

The way is always the same. Write down what you have for $`n`$, add what is new, and calculate until the formula for $`n + 1`$ stands there. You know what it has to look like, because you can put $`n + 1`$ into it.

## Both steps count

**Without the base case:** "$`n + 1 = n`$ for all $`n`$." Suppose $`n + 1 = n`$. Add 1 on both sides: $`n + 2 = n + 1`$. The step is fine! But no domino ever falls.

**Without the step:** $`n^2 + n + 41`$ is prime for the first 40 numbers, as you've seen in [DM6](/tracks/discrete-math/dm06-for-all-there-is). Forty dominoes fall, and then there's a gap.

> [!PITFALL]
> Say clearly where you use the assumption. If you never use it, then it wasn't a proof by induction, or something is wrong.

> [!TIP]
> `induction(2k - 1, k, 1, n^2)` ([try it](/math#induction%282k%20-%201%2C%20k%2C%201%2C%20n%5E2%29)) does both steps for a sum: first the terms, then their letter, then where it starts, and at last your formula. If the formula is wrong, it finds the first number where it fails: `induction(k^2, k, 1, n^2)` ([try it](/math#induction%28k%5E2%2C%20k%2C%201%2C%20n%5E2%29)).

## Practice

1. What's $`1 + 3 + 5 + \ldots + 19`$? (Those are the first 10 odd numbers.)
2. What's $`1 + 2 + 3 + \ldots + 60`$?

Take the claim $`1 + 2 + 4 + \ldots + 2^n = 2^{n + 1} - 1`$, with $`n`$ from 0 on.

3. What do both sides give in the base case?
4. What do you add in the induction step?
5. What does the formula say for $`n + 1`$?
6. Why is $`2^{n + 1} - 1 + 2^{n + 1}`$ the same as that?

And in general:

7. Somebody proves the base case and stops. What has been proved?
8. Somebody proves the step for all $`n \ge 1`$ and the base case for $`n = 5`$. For which numbers is it proved?
9. Is $`2 + 4 + 6 + \ldots + 2n = n(n + 1)`$ right?

:::solution Answers
1. $`100`$
2. $`1830`$
3. $`1`$ on both sides: $`2^0 = 1`$ and $`2^1 - 1 = 1`$.
4. $`2^{n + 1}`$
5. $`2^{n + 2} - 1`$
6. $`2 \cdot 2^{n + 1}`$ is $`2^{n + 2}`$.
7. Only the statement for the first number.
8. $`n \ge 5`$. The dominoes before the fifth one don't fall.
9. Yes. It's twice the sum of the first $`n`$ numbers.
:::

## Self-check

> [!CHECK]
> - What are the two steps of an induction?
> - Why don't you suppose what you want to prove?
> - What goes wrong without a base case?

## Checkpoint

Induction isn't only for sums. It works for stamps, for tilings and for chocolate, and once it even proves nonsense. See [DM14](/tracks/discrete-math/dm14-more-dominoes).
