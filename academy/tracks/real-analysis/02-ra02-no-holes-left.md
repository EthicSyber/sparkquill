---
title: "RA2: No holes left"
group: "Unit 1: Numbers and limits"
summary: One extra rule turns the fractions into the real numbers. It says that every edge is a number.
---
## What you'll learn

- the one rule that the real numbers have and the fractions don't
- why there's a real number whose square is 2
- why every bounded set has an infimum, too

## The rule

Fractions and real numbers follow the same rules for plus, times and smaller. There's just one more rule for the real numbers:

> [!NOTE]
> **Completeness.** Every set of real numbers that isn't empty and is bounded above has a supremum in $`\mathbb{R}`$.

Every set with a ceiling has an exact upper edge, and that edge is a number. For the fractions, this rule is wrong: the fractions with $`x^2 < 2`$ are bounded above by 2, but in [RA0](/tracks/real-analysis/ra00-a-gap-between-the-fractions), you saw that they have no edge among the fractions.

In this track, completeness is where we start. We don't prove it. Everything else follows from it, and nearly every large theorem of calculus uses it somewhere. (You can also build the real numbers out of fractions, and then it becomes a theorem.)

## A root appears

> [!NOTE]
> There's a real number $`s > 0`$ with $`s^2 = 2`$.

> **Why?** Let $`A`$ be the set of all real numbers $`x > 0`$ with $`x^2 < 2`$. It has the member 1, and 2 is an upper bound. So $`s = \sup A`$ exists. Now use the trick from [RA0](/tracks/real-analysis/ra00-a-gap-between-the-fractions) with $`y = \frac{2s + 2}{s + 2}`$.
>
> Suppose that $`s^2 < 2`$. Then $`y`$ is larger than $`s`$, and $`y^2 < 2`$. So $`y`$ is a member of $`A`$ above the supremum. That can't be.
>
> Suppose that $`s^2 > 2`$. Then $`y`$ is smaller than $`s`$, and still $`y^2 > 2`$. Every member of $`A`$ has a smaller square than that, so $`y`$ is an upper bound. But $`s`$ was the smallest one. That can't be, either.
>
> Only $`s^2 = 2`$ is left. ∎

That's how proofs with a supremum work: too small is wrong, too large is wrong, so it's exactly right. The same proof finds all roots of positive numbers.

## The other side

What about lower edges? You don't need another rule.

> [!NOTE]
> Every set that isn't empty and is bounded below has an infimum.

> **Why?** Mirror the set at 0: replace each member $`a`$ by $`-a`$. The mirrored set is bounded above, so it has a supremum $`s`$. Mirror back, and $`-s`$ is the largest lower bound. ∎

As a formula: $`\inf A = -\sup(-A)`$.

> [!PITFALL]
> Completeness needs both conditions. The set 1, 2, 3 and so on isn't bounded above, so it has no supremum. And the empty set has no supremum, because every number is an upper bound of it, and there's no smallest number.

> [!TIP]
> `supremum(x^2 < 2)` ([try it](/math#supremum%28x%5E2%20%3C%202%29)) gives the edge as an exact number, $`\sqrt{2}`$.

## Practice

Does the set have a supremum in $`\mathbb{R}`$?

1. All $`x`$ with $`x^2 < 10`$
2. All even whole numbers
3. All numbers $`-n`$ with $`n = 1, 2, 3, \dots`$
4. All $`x`$ with $`x^2 < -1`$

And now:

5. What's the supremum of all fractions with $`x^2 < 2`$, in the real numbers?
6. Does the set in problem 5 have a supremum among the fractions?
7. What's the supremum of all $`x`$ with $`x^3 < 8`$?
8. $`\sup A = 3`$ and $`\inf A = -5`$. What's the supremum of $`-A`$?
9. $`\sup A = 3`$ and $`\sup B = 7`$. What's the supremum of all members of $`A`$ and $`B`$ together?

:::solution Answers
1. Yes. It's $`\sqrt{10}`$.
2. No. They aren't bounded above.
3. Yes. It's $`-1`$.
4. No. It's empty.
5. $`\sqrt{2}`$. The fractions come as close to it as you like.
6. No. That's the hole from the first lesson.
7. $`2`$. $`2^3 = 8`$.
8. $`5`$. The lower edge $`-5`$ becomes the upper edge.
9. $`7`$. The larger one of both.
:::

## Self-check

> [!CHECK]
> - What does completeness say?
> - Why can't $`s^2`$ be smaller than 2 in the proof?
> - Why is there no extra rule for the infimum?
