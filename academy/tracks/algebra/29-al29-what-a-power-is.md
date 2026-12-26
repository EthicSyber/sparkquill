---
title: "AL29: What a power is"
group: "Unit 4: Powers and roots"
summary: Multiplying the same number again and again gets a short way to write it, and grows faster than anything you've seen so far.
---
## What you'll learn

- what the two parts of $`x^n`$ say
- why $`x^2`$ and $`2x`$ have nothing to do with each other
- where a minus sign belongs, and where it doesn't

## Multiplying again and again

Adding the same number again and again has a short form: $`5 + 5 + 5 = 3 \cdot 5`$. Multiplying the same number has one too:

```math
5 \cdot 5 \cdot 5 = 5^3
```

5 is the **base**, what gets multiplied. 3 is the **exponent**, how many of them there are. The whole thing is a **power**, "5 to the third".

The exponent counts **factors**. It isn't a number you multiply by: $`5^3 = 125`$, but $`5 \cdot 3 = 15`$.

Two exponents have names from geometry. A square with the side $`x`$ has the area $`x^2`$, "x squared". A cube with the edge $`x`$ has the volume $`x^3`$, "x cubed". And $`x^1`$ is one factor, so it's just $`x`$.

## x squared is not two x

```graph
alt: The line y = 2x and the curve y = x^2. They meet at x = 0 and x = 2. Between them the line is higher, and to the right of 2 the curve climbs away.
title: y = 2x and y = x^2
x: -3..6
y: -4..24
xstep: 1
ystep: 4
y = 2x "2x"
y = x^2 "x^2"
point (2, 4) "(2, 4)"
```

They agree at 0 and at 2, and nowhere else. At 10, $`2x`$ is 20 and $`x^2`$ is 100. If you ever test a rule for powers with a number, **don't take 0, 1 or 2**. Too many wrong rules look right there.

So $`x^2`$ and $`2x`$ aren't like terms, and neither are $`x^2`$ and $`x^3`$. You can collect only the same power of the same letter, as in [AL2](/tracks/algebra/al02-like-terms-and-parentheses):

```math
\begin{aligned}
4x^2 + 3x + 5x^2 - x &= 4x^2 + 5x^2 + 3x - x \\
&= 9x^2 + 2x
\end{aligned}
```

There it stops. $`9x^2 + 2x`$ can't become one term.

## The exponent holds on to one thing

An exponent belongs only to what's **directly in front of it**. If it's meant for more, there are parentheses.

| Written | Means | Value for x = 3 |
|---|---|---|
| $`2x^2`$ | $`2 \cdot x \cdot x`$ | 18 |
| $`(2x)^2`$ | $`2x \cdot 2x`$ | 36 |
| $`-x^2`$ | $`-(x \cdot x)`$ | $`-9`$ |
| $`(-x)^2`$ | $`(-x) \cdot (-x)`$ | 9 |

> [!PITFALL]
> When you put a negative number in for a letter, it needs parentheses. For $`x = -3`$, $`x^2`$ is $`(-3)^2 = 9`$. Without them you'd write $`-3^2 = -9`$.

## The sign of a power

Two minus signs make a plus. So count them:

- $`(-2)^4 = 16`$. Four minus signs make two pairs. An **even** exponent never gives a negative result.
- $`(-2)^5 = -32`$. One is left over. With an **odd** exponent, the sign of the base stays.

## Powers get big

Fold a sheet of paper, and it's two layers thick. Fold it again, and there are 4, then 8. After 10 folds there are $`2^{10} = 1024`$ layers, and after 20 more than a million.

A password of 8 small letters has 26 choices for each place: $`26^8`$, about 209 billion. Four more letters multiply that by $`26^4 = 456976`$. That's why **longer** beats "with a special character": length is the exponent.

## Practice

Work out or make shorter.

1. $`2^5`$
2. $`(-3)^4`$
3. $`-3^4`$
4. $`(-1)^7`$
5. $`5 \cdot 2^3`$
6. $`7x^2 - 4x + 2x^2 + x`$
7. $`x^3 + 2x^2 + 3x^3 - 2x^2`$
8. $`\left(\frac{2}{3}\right)^3`$
9. What is $`2x^3`$ for $`x = -2`$?

:::solution Answers
1. $`32`$
2. $`81`$. Four minus signs, two pairs.
3. $`-81`$. The exponent belongs only to the 3.
4. $`-1`$
5. $`40`$. The power comes first: $`5 \cdot 8`$.
6. $`9x^2 - 3x`$
7. $`4x^3`$. The squares cancel.
8. $`\frac{8}{27}`$. All three factors are $`\frac{2}{3}`$.
9. $`-16`$, because $`(-2)^3 = -8`$, and then times 2.
:::

## Self-check

> [!CHECK]
> - What does the exponent count?
> - Why is 2 a bad number for testing a rule about powers?
> - What's the difference between $`-x^2`$ and $`(-x)^2`$?

## Checkpoint

You can read a power and work it out. Next: [AL30](/tracks/algebra/al30-multiply-and-divide-powers), where counting factors gives you the first two rules for free.
