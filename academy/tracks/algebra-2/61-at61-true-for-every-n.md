---
title: "AT61: True for every n"
group: "Unit 5: Sequences and series"
summary: With induction you prove endlessly many statements in two steps: the first one is true, and each one brings the next.
---
## What you'll learn

- why a hundred examples aren't a proof
- how a proof by induction works
- how to write one down

## Examples aren't enough

Work out $`n^2 + n + 41`$ for $`n = 1, 2, 3`$. You get 43, 47 and 53, all prime numbers. It goes on like that for a long time. A rule? No: for $`n = 40`$ it's $`1681 = 41 \cdot 41`$. After 39 examples in a row, it fails.

So how do you prove that $`1 + 2 + \dots + n = \frac{n(n+1)}{2}`$ holds for **every** $`n`$? You can't test them all.

## Dominoes

Set up dominoes in an endless row. All of them fall if you know two things:

1. **The first one falls.**
2. **Whenever one falls, it knocks over the next.**

That's a proof by **induction**:

1. **The start:** show that the statement is true for $`n = 1`$.
2. **The step:** suppose it's true for some $`n`$. Show that it's then true for $`n + 1`$, too.

From the start it's true for 1. By the step it's true for 2, so for 3, so for 4, and so on without end.

## A first proof

*The claim:* $`1 + 2 + \dots + n = \frac{n(n+1)}{2}`$.

**The start.** For $`n = 1`$ the left side is 1, and the right side is $`\frac{1 \cdot 2}{2} = 1`$. True.

**The step.** Suppose the claim is true for $`n`$. Then for $`n + 1`$ there's one more term, $`n + 1`$. Take the formula for everything before it:

```math
\begin{aligned}
1 + 2 + \dots + n + (n + 1) &= \frac{n(n+1)}{2} + (n + 1) \\
&= \frac{n(n+1) + 2(n+1)}{2} \\
&= \frac{(n+1)(n+2)}{2}
\end{aligned}
```

And that's the claim with $`n + 1`$ in place of $`n`$: $`\frac{(n+1)((n+1)+1)}{2}`$. So it's true for every $`n`$. ∎

The little box means "that's what I wanted to show".

> [!TIP]
> Before you start with the step, write down where you want to end: the claim, with $`n + 1`$ put in for every $`n`$. Then you know what to aim for.

## The squares

*The claim:* $`1^2 + 2^2 + \dots + n^2 = \frac{n(n+1)(2n+1)}{6}`$.

**The start.** $`\frac{1 \cdot 2 \cdot 3}{6} = 1`$, and $`1^2 = 1`$. True.

**The step.** The aim is $`\frac{(n+1)(n+2)(2n+3)}{6}`$. Add the next square, and take out $`n + 1`$:

```math
\begin{aligned}
\frac{n(n+1)(2n+1)}{6} + (n+1)^2 &= \frac{(n+1)(n(2n+1) + 6(n+1))}{6} \\
&= \frac{(n+1)(2n^2 + 7n + 6)}{6} \\
&= \frac{(n+1)(n+2)(2n+3)}{6}
\end{aligned}
```

That's the aim. ∎

## Not only sums

*The claim:* $`4^n - 1`$ is divisible by 3 for every $`n`$.

**The start.** $`4^1 - 1 = 3`$. True.

**The step.** Suppose that $`4^n - 1`$ is divisible by 3. Bring it into the next one:

```math
\begin{aligned}
4^{n+1} - 1 &= 4 \cdot 4^n - 1 \\
&= 3 \cdot 4^n + (4^n - 1)
\end{aligned}
```

The first part is 3 times a whole number. The second one is divisible by 3, as supposed. So the sum is, too. ∎

> [!PITFALL]
> You need **both** parts. Take the false claim "$`2n`$ is always odd". The step works: if $`2n`$ is odd, then $`2n + 2`$ is odd, too. But there's no start. Not one of the dominoes ever falls.

> [!NOTE]
> "Suppose it's true for $`n`$" isn't cheating. You don't claim that it **is** true there. You only show that **if** it is, the next one is, too.

## Practice

1. The claim is $`1 + 3 + 5 + \dots + (2n - 1) = n^2`$. Which term comes next on the left, when $`n`$ becomes $`n + 1`$?
2. For the same claim: what do you aim for on the right side?
3. Finish the step: what is $`n^2 + (2n + 1)`$ as a square?
4. The claim is $`1 + 2 + 4 + \dots + 2^{n-1} = 2^n - 1`$. What is $`(2^n - 1) + 2^n`$, as short as you can?
5. The claim is $`2 + 4 + \dots + 2n = n(n+1)`$. Factor $`n(n+1) + 2(n+1)`$.
6. The claim: $`5^n - 1`$ is divisible by 4. Write $`5^{n+1} - 1`$ as $`4 \cdot 5^n`$ plus something. What is the something?
7. The claim is $`2^n > n^2`$. For which $`n`$ from 1 to 6 is it true?
8. For which start $`n`$ can you prove $`2^n > n^2`$ by induction, for all $`n`$ from there on?
9. The claim is $`\frac{1}{1 \cdot 2} + \frac{1}{2 \cdot 3} + \dots + \frac{1}{n(n+1)} = \frac{n}{n+1}`$. Add the next term: what is $`\frac{n}{n+1} + \frac{1}{(n+1)(n+2)}`$ in lowest terms?
10. Prove that $`n^3 - n`$ is divisible by 3 for every $`n`$.

:::solution Answers
1. $`2n + 1`$, because $`2(n + 1) - 1 = 2n + 1`$.
2. $`(n + 1)^2`$
3. $`(n + 1)^2`$
4. $`2^{n+1} - 1`$
5. $`(n + 1)(n + 2)`$
6. $`5^n - 1`$, which is divisible by 4, as supposed.
7. For 1, 5 and 6. For 2 and 4 the two sides are equal, and for 3 it's $`8 < 9`$.
8. $`n = 5`$
9. $`\frac{n + 1}{n + 2}`$
10. The start: $`1^3 - 1 = 0`$ is divisible by 3. The step: $`(n+1)^3 - (n+1) = (n^3 - n) + 3(n^2 + n)`$. The first part is divisible by 3, as supposed, and the second one is 3 times a whole number.
:::

## Self-check

> [!CHECK]
> - What are the two parts of a proof by induction?
> - What may you suppose in the step?
> - Why is the start needed?
