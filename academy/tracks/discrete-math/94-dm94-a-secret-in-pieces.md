---
title: "DM94: A secret in pieces"
group: "Unit 6: The math behind encryption"
summary: Give a secret to five people so that any three can open it, and two know nothing at all.
---
## What you'll learn

- how a line hides a number
- how to share a secret so that a few people can be missing
- why too few pieces tell you nothing

## The safe

Three people run a shop. The safe should open only if at least **two** of them are there. If everybody knows the number, one alone can open it. If each one gets a part of it, all three have to come. What you want is "any two of three".

Adi Shamir's idea from 1979 fits into one sentence: **two points fix a line, and one point doesn't.**

## Two of three

The secret is 7. Draw a line that has the height 7 at $`x = 0`$, with any slope, say 2:

```math
f(x) = 7 + 2x
```

```graph
alt: The line y = 7 + 2x. It meets the y-axis at the height 7, which is the secret. The three pieces are the points (1, 9), (2, 11) and (3, 13).
x: -1..4.5
y: 0..16
y = 2x + 7
point (0, 7) "secret"
point (1, 9) "1"
point (2, 11) "2"
point (3, 13) "3"
```

Give the first person $`f(1) = 9`$, the second one $`f(2) = 11`$, and the third one $`f(3) = 13`$.

Two of them put their points together, draw the line, and read off the height at 0. One of them alone has a point, and through one point, there's a line to **every** height at 0.

## On a clock

With ordinary numbers, a piece still gives something away. Whoever has the 9 and knows that the slope is a positive whole number knows that the secret is less than 9. So take everything modulo a prime $`p`$, and pick the slope at random.

Take $`p = 17`$, the secret 7 and the slope 1: the pieces are $`f(1) = 8`$, $`f(2) = 9`$ and $`f(3) = 10`$.

> [!NOTE]
> **Shamir's secret sharing**, any $`k`$ of $`n`$: take a polynomial with a degree of at most $`k - 1`$, with random coefficients, and the secret as its value at 0:
>
> ```math
> f(x) = s + a_1 x + a_2 x^2 + \ldots + a_{k-1} x^{k-1} \pmod p
> ```
>
> Person $`i`$ gets $`f(i)`$. Any $`k`$ of them can find $`f(0) = s`$.

It works because $`k`$ points with different $`x`$ fix exactly one such polynomial, in every field.

## Get it back

You don't need the whole polynomial, only its value at 0. There's a formula, by Lagrange again. For two pieces at $`x_1`$ and $`x_2`$:

```math
s = y_1 \cdot \frac{x_2}{x_2 - x_1} + y_2 \cdot \frac{x_1}{x_1 - x_2}
```

*The first and the third person come, with 8 and 10, modulo 17.*

- Weight of the first one: $`\frac{3}{3 - 1} = \frac{3}{2}`$. The inverse of 2 is 9, so $`27 \equiv 10`$.
- Weight of the third one: $`\frac{1}{1 - 3} = \frac{1}{-2}`$, and that's $`-9 \equiv 8`$.
- Together: $`8 \cdot 10 + 10 \cdot 8 = 160 = 9 \cdot 17 + 7`$. There's the 7 ✓.

The weights depend only on **who** is there. So everybody may know them.

## Nothing at all

What does one person know alone, with the piece 8 at $`x = 1`$? For **every** secret $`s`$ from 0 to 16, there's exactly one slope that fits: $`8 - s`$. All 17 secrets are equally likely, just as before. It's as perfect as the one-time pad in [DM81](/tracks/discrete-math/dm81-a-key-as-long-as-the-message): no computer helps.

It's used for the root keys of the internet's address book, for keys of companies that nobody should hold alone, and for passwords of wallets.

> [!PITFALL]
> A wrong piece gives a wrong secret, and nobody notices at first. If you don't trust everybody, you need more pieces than necessary, or signatures on them.

> [!PITFALL]
> No person may get the piece for $`x = 0`$. That's the secret itself.

> [!TIP]
> `secret(17, (1, 8), (3, 10))` ([try it](/math#secret%2817%2C%20%281%2C%208%29%2C%20%283%2C%2010%29%29)) puts the pieces together. The first number is the prime.

## Practice

Without a clock, with a line:

1. The pieces are $`(1, 5)`$ and $`(2, 8)`$. What's the secret?
2. The pieces are $`(1, 10)`$ and $`(3, 4)`$. What's the secret?

Modulo 11, with a line:

3. The secret is 4 and the slope 5. What does person 3 get?
4. The pieces are $`(1, 3)`$ and $`(2, 9)`$. What's the secret?

Think:

5. "Any 4 of 10": which degree does the polynomial have at most?
6. You want "any 3 of 5", and one person loses the piece. How many can still be missing?
7. How many groups of exactly 3 can open a "3 of 5" lock?
8. Modulo 101 with a line, you have one piece. How many secrets are still possible?
9. Can you give a new person a piece later, without changing the others?

:::solution Answers
1. $`2`$, because the slope is 3, and $`5 - 3 = 2`$.
2. $`13`$, because the slope is $`-3`$, and $`10 + 3 = 13`$.
3. $`8`$, because $`4 + 15 = 19 \equiv 8`$.
4. $`8`$, because the slope is 6, and $`3 - 6 = -3 \equiv 8`$.
5. $`3`$
6. $`1`$. Four pieces are left, and three are enough.
7. $`10`$, because $`\binom{5}{3} = 10`$.
8. $`101`$, all of them.
9. Yes. The polynomial stays, and the person gets its value at a new $`x`$.
:::

## Self-check

> [!CHECK]
> - Why do two people need a line, and three a parabola?
> - Why is a random slope important?
> - What does one piece alone tell you?

## Checkpoint

You can lock, sign, and share. One last trick is left, and it sounds the craziest: prove that you know a secret, without telling it. [DM95](/tracks/discrete-math/dm95-prove-it-without-telling) shows how, and looks at what comes next.
