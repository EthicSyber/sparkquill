---
title: "DM11: Suppose it's false"
group: "Unit 1: Logic and proofs"
summary: Assume the opposite, and follow it until something impossible happens.
---
## What you'll learn

- how a proof by contradiction works
- why $`\sqrt{2}`$ isn't a fraction
- why there are infinitely many prime numbers

## The idea

You want to prove a statement $`p`$. Suppose for a moment that it's false. Then go on with clean steps. If you arrive at something that can't be true, one thing must have been wrong, and it can only be what you supposed. So $`p`$ is true.

As a formula: if $`\neg p`$ leads to something false, then $`p`$ is true.

```math
(\neg p \to (q \land \neg q)) \equiv p
```

This is a **proof by contradiction**. You use it in daily life. "If the shop were closed, the lights would be off. But they're on."

## A root that is no fraction

**$`\sqrt{2}`$ isn't a fraction.**

This one is more than 2000 years old.

> Suppose that it is one. Then $`\sqrt{2} = \frac{a}{b}`$ with whole numbers $`a`$ and $`b`$, and you may cancel until they have no common factor. Square it: $`2b^2 = a^2`$.
>
> So $`a^2`$ is even, and by [DM10](/tracks/discrete-math/dm10-from-the-other-side), $`a`$ is even, too: $`a = 2c`$. Then $`2b^2 = 4c^2`$, so $`b^2 = 2c^2`$. So $`b^2`$ is even, and $`b`$ is even.
>
> Now both $`a`$ and $`b`$ are even, so they have the common factor 2. But they had none left. That's a contradiction, so $`\sqrt{2}`$ isn't a fraction. ∎

Look at what this says. You can take fractions that are as close as you like, and you'll never hit it:

| Fraction | $`\frac{3}{2}`$ | $`\frac{7}{5}`$ | $`\frac{17}{12}`$ | $`\frac{41}{29}`$ | $`\frac{99}{70}`$ |
|---|---|---|---|---|---|
| $`a^2 - 2b^2`$ | 1 | $`-1`$ | 1 | $`-1`$ | 1 |

The difference gets down to 1, but it's never 0.

```graph
alt: The points with whole numbers a and b, and the line a = b times the square root of 2. A point P can be moved from one grid point to the next, but none of them lies on the line.
title: The line that misses every grid point
x: 0..14
y: 0..19
xstep: 1
ystep: 1
y = sqrt(2)*x for 0..13.4
drag P = (5, 7) step 1
show "a^2 - 2b^2" = P_y^2 - 2*P_x^2
show "a / b" = P_y/P_x
```

Move $`P`$. Here $`b`$ goes to the right and $`a`$ goes up. Apart from the corner at 0, no grid point lies on the line.

## The primes never end

**There are infinitely many prime numbers.**

> Suppose there are only finitely many, and write them all down: $`p_1, p_2, \ldots, p_n`$. Multiply them all and add 1:
>
> $`N = p_1 \cdot p_2 \cdot \ldots \cdot p_n + 1`$.
>
> $`N`$ is larger than 1, so some prime number divides it. But each prime on the list leaves the rest 1. So the prime that divides $`N`$ isn't on the list, and the list wasn't complete. That's a contradiction. ∎

This proof is by Euclid, and many people think it's the most beautiful one of all. A computer could try for a million years and never be sure.

$`N`$ itself doesn't have to be prime:

```math
2 \cdot 3 \cdot 5 \cdot 7 \cdot 11 \cdot 13 + 1 = 30031 = 59 \cdot 509
```

But 59 and 509 are new, just as the proof says.

## Which one do I take?

Try the direct way first, then the contrapositive, and a contradiction last. It's the strongest tool, but also the easiest one to get lost in: if you find something impossible, it may just be a mistake in your calculation. It's good for statements that say that something **doesn't** exist, or that something never ends.

> [!PITFALL]
> Say what you suppose, in the first line. A reader who comes in the middle would think that you believe it.

> [!TIP]
> `factor(30031)` ([try it](/math#factor%2830031%29)) finds the two new primes. `exists(isprime(n) and mod(30031, n) = 0, n, 2, 60)` ([try it](/math#exists%28isprime%28n%29%20and%20mod%2830031%2C%20n%29%20%3D%200%2C%20n%2C%202%2C%2060%29)) looks for the first one.

## Practice

What do you suppose at the beginning?

1. Prove that there's no largest whole number.
2. Prove that $`\sqrt{3}`$ isn't a fraction.
3. Prove that $`x^2 + 1 = 0`$ has no real solution.

What's the contradiction?

4. Suppose $`n`$ is the largest whole number. Look at $`n + 1`$.
5. Suppose that there's a smallest positive number $`x`$. Look at $`\frac{x}{2}`$.
6. Suppose that $`5 + \sqrt{2}`$ is a fraction. Take away 5.

And now for the primes:

7. What's $`2 \cdot 3 \cdot 5 + 1`$?
8. Is it prime?
9. Is $`3 \cdot 5 \cdot 7 + 1`$ prime?

:::solution Answers
1. There is a largest whole number.
2. $`\sqrt{3}`$ is a fraction.
3. There is a real number $`x`$ with $`x^2 + 1 = 0`$.
4. $`n + 1`$ is a whole number, and it's larger than the largest one.
5. $`\frac{x}{2}`$ is positive, and it's smaller than the smallest one.
6. Then $`\sqrt{2}`$ would be a fraction less 5, and that's a fraction again. But it isn't one.
7. $`31`$
8. Yes.
9. No. It's 106, so it's even.
:::

## Self-check

> [!CHECK]
> - What's wrong at the end of such a proof, and what does that tell you?
> - Where does the proof about $`\sqrt{2}`$ use that the fraction can't be canceled?
> - Why does $`N`$ leave the rest 1 for every prime on the list?

## Checkpoint

Some statements split into a few cases, and each case is easy. That's next, in [DM12](/tracks/discrete-math/dm12-case-by-case).
