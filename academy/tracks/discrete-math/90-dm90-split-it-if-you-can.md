---
title: "DM90: Split it, if you can"
group: "Unit 6: The math behind encryption"
summary: Three ways to take a number apart, and why they give up on 600 digits.
---
## What you'll learn

- how to split a number whose primes are close together
- how two runners on a circle find a divisor
- how large a number has to be today

## Trying takes too long

To split $`n`$, you can try all primes up to $`\sqrt{n}`$ ([DM69](/tracks/discrete-math/dm69-the-sieve)). For 20 digits, a computer does that in seconds. But with every **two** more digits, it takes ten times as long. For 40 digits, it's years.

## Fermat: look for two squares

Every odd number $`n = ab`$ is a difference of two squares: $`n = x^2 - y^2 = (x - y)(x + y)`$, with $`x`$ in the middle between $`a`$ and $`b`$.

*Split 8051.* Start with the first $`x`$ whose square is larger: $`90^2 = 8100`$. The gap is $`8100 - 8051 = 49 = 7^2`$. Done!

```math
8051 = 90^2 - 7^2 = 83 \cdot 97
```

> [!NOTE]
> **Fermat's method:** for $`x`$ from $`\sqrt{n}`$ up, test whether $`x^2 - n`$ is a square. It's quick if the two factors are close together.

So for RSA, $`p`$ and $`q`$ must not be too close. In 2022, a researcher found printers whose keys fell to this method in a moment, 379 years after Fermat thought of it.

## Pollard: two runners on a circle

Take a number, square it, add 1, and keep the rest for $`n`$. Do it again and again. It has to repeat at some time, so the path runs into a circle. Drawn on paper, it looks like the Greek letter $`\rho`$, "rho".

Modulo an unknown prime $`p`$ of $`n`$, it repeats **much earlier**, by the birthday paradox after about $`\sqrt{p}`$ steps. You don't see it, but the gcd does. Let two runners go, one twice as fast:

| Step | Slow | Fast | gcd of the difference and 8051 |
|---|---|---|---|
| 0 | 2 | 2 | |
| 1 | 5 | 26 | 1 |
| 2 | 26 | 7474 | 1 |
| 3 | 677 | 871 | **97** |

After three steps: $`871 - 677 = 194 = 2 \cdot 97`$. On the clock of 97, both runners are in the same place, and so 97 divides the difference.

> [!NOTE]
> **Pollard's rho method** finds a prime divisor $`p`$ after about $`\sqrt{p}`$ steps. For a number $`n`$ with two primes of the same size, that's about $`\sqrt[4]{n}`$.

Your math tools use it for large numbers. 40 digits take $`10^{10}`$ steps instead of $`10^{20}`$.

## How far do people get?

The best methods collect many squares that fit together, as in [DM89](/tracks/discrete-math/dm89-numbers-with-a-root). The champion is the **number field sieve**. Here's what has been split in public, among numbers built like RSA keys:

| Year | Digits | Bits |
|---|---|---|
| 1994 | 129 | 426 |
| 2009 | 232 | 768 |
| 2020 | 250 | 829 |
| 2026 | 270 | 896 |

In 1977, a magazine printed the number with 129 digits, and its inventors thought that it would take 40 quadrillion years. It took 17.

> [!NOTE]
> So 1,024 bits aren't enough any more. Today, 2,048 bits is the least, and 3,072 or more is better.

> [!PITFALL]
> "Hard" means "nobody knows how". It isn't proved. That's why key sizes grow, and why there are plans for the day when somebody finds a better way.

> [!TIP]
> `fermatsplit(8051)` ([try it](/math#fermatsplit%288051%29)) and `rho(8051)` ([try it](/math#rho%288051%29)) show every step. `primefactors(8051)` ([try it](/math#primefactors%288051%29)) just splits it.

## Practice

Split with Fermat's method. Name the smaller factor:

1. 91
2. 2773
3. 3599
4. 5959 (it takes three tries)

Think:

5. $`n = 21`$. The runners start at 2 with $`x^2 + 1`$. Where's the slow one after 2 steps?
6. In the same run, the fast one is at 5 after two of its steps, and the slow one at 5 after one step. Is it true that $`2^2 + 1 = 5`$?
7. A number has two primes with 10 digits each. About how many steps does Pollard need? Name the power of 10.
8. Why does Fermat's method take ages for $`3 \cdot p`$ with a huge $`p`$? For $`3 \cdot 101 = 303`$, which $`x`$ does it find?
9. A number with 100 digits takes a method one day, and every 5 more digits double the time. How many days does it need for 150 digits?

:::solution Answers
1. $`7`$, because $`10^2 - 91 = 9 = 3^2`$.
2. $`47`$, because $`53^2 - 2773 = 36 = 6^2`$.
3. $`59`$, because $`60^2 - 3599 = 1`$.
4. $`59`$. $`78^2`$ gives 125, $`79^2`$ gives 282, and $`80^2`$ gives $`441 = 21^2`$.
5. $`5`$. It goes 2, 5, 26, and $`26 \equiv 5 \pmod{21}`$.
6. Yes. So the rests are 2, 5, 5, 5: this run ends at once in a circle with one place.
7. $`5`$, because $`\sqrt{10^{10}} = 10^5`$. (10 digits means about $`10^{10}`$.)
8. $`52`$, because $`x`$ is the middle of 3 and 101. It starts at 18, and has to go all the way.
9. $`1024`$, because 50 digits are 10 doublings.
:::

## Self-check

> [!CHECK]
> - When is Fermat's method quick?
> - Why does the gcd notice that two runners meet on a hidden clock?
> - Why do people change the size of their keys every few years?

## Checkpoint

Everything so far happened on clocks. But the tricks only needed a few rules, and other things follow the same rules. That's the idea of a **group**: [DM91](/tracks/discrete-math/dm91-same-rules-other-things).
