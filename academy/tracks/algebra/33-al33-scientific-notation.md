---
title: "AL33: Scientific notation"
group: "Unit 4: Powers and roots"
summary: A number from 1 to 10 times a power of ten. It shows the size at a glance and makes huge calculations short.
---
## What you'll learn

- how to write very large and very small numbers
- how to read the size without counting zeros
- how to multiply, divide, compare and add them

## Too many zeros

Light travels about 300,000,000 meters in a second. A chip's smallest parts are about 0.000000005 meters wide. Did you count the zeros? Nobody does, and that's how mistakes happen.

Multiplying by 10 moves the decimal point one place, so a power of ten can hold all the zeros:

- $`300000000 = 3 \cdot 10^8`$
- $`0.000000005 = 5 \cdot 10^{-9}`$

This is **scientific notation**: a number **from 1 up to, but not including, 10**, times a power of ten.

## Into scientific notation

1. Move the decimal point until exactly one figure other than 0 stands in front of it.
2. Count the places. That's the exponent.
3. A large number has a positive exponent, a number below 1 has a negative one.

$`45600`$: the point moves 4 places, to 4.56. The number is large, so it's $`4.56 \cdot 10^4`$.

$`0.00073`$: the point moves 4 places, to 7.3. The number is below 1, so it's $`7.3 \cdot 10^{-4}`$.

> [!TIP]
> Don't learn "left is plus". Ask whether the number is large or small, and give the exponent the sign that fits.

## Back again

$`2.05 \cdot 10^3`$ is a large number, so the point moves 3 places to make it larger: $`2050`$. And $`6 \cdot 10^{-5}`$ is a small one: $`0.00006`$.

## Multiply and divide

The numbers in front with each other, the powers of ten with each other:

```math
\begin{aligned}
(4 \cdot 10^5) \cdot (3 \cdot 10^{-2}) &= (4 \cdot 3) \cdot 10^{5 + (-2)} \\
&= 12 \cdot 10^3 \\
&= 1.2 \cdot 10^4
\end{aligned}
```

The last step is easy to forget. 12 isn't below 10, so the point moves one more place, and the exponent goes up by 1 to make up for it.

```math
\begin{aligned}
\frac{3 \cdot 10^4}{6 \cdot 10^{-3}} &= \frac{3}{6} \cdot 10^{4 - (-3)} \\
&= 0.5 \cdot 10^7 \\
&= 5 \cdot 10^6
\end{aligned}
```

## Compare

Look at the exponent **first**. $`2 \cdot 10^7`$ is larger than $`9.9 \cdot 10^6`$, although 2 is less than 9.9. The numbers in front only matter when the exponents are equal.

## Add

Adding needs the **same power of ten**, for the same reason that you can only collect like terms:

```math
\begin{aligned}
3 \cdot 10^5 + 4 \cdot 10^4 &= 30 \cdot 10^4 + 4 \cdot 10^4 \\
&= 34 \cdot 10^4 \\
&= 3.4 \cdot 10^5
\end{aligned}
```

> [!NOTE]
> Calculators and programming languages write `4.2e-4` or `4.2E-4` for $`4.2 \cdot 10^{-4}`$. That e stands for "times ten to the", and has nothing to do with the number $`e`$ from later math.

## Guess before you count

An attacker tries $`10^{10}`$ passwords a second. A password with 12 small letters is one of $`26^{12} \approx 9.5 \cdot 10^{16}`$. How long does it take to try them all?

$`\frac{9.5 \cdot 10^{16}}{10^{10}} = 9.5 \cdot 10^6`$ seconds. A day has about $`8.6 \cdot 10^4`$ seconds, so that's a bit more than $`10^2`$ days. For four more letters, multiply by about $`4.6 \cdot 10^5`$. The exponents do all the work.

## Practice

Write 1 to 5 in scientific notation, and 6 to 7 as ordinary numbers. Then work out 8 to 11, and give the results in scientific notation.

1. $`52000`$, in scientific notation
2. $`0.0091`$, in scientific notation
3. $`7300000`$, in scientific notation
4. $`0.000004`$, in scientific notation
5. $`38 \cdot 10^4`$, in scientific notation
6. $`1.4 \cdot 10^5`$
7. $`8.02 \cdot 10^{-3}`$
8. $`(2 \cdot 10^6) \cdot (4.5 \cdot 10^3)`$, in scientific notation
9. $`(5 \cdot 10^{-4}) \cdot (6 \cdot 10^9)`$, in scientific notation
10. $`\frac{2 \cdot 10^3}{8 \cdot 10^7}`$, in scientific notation
11. $`6 \cdot 10^{-3} + 5 \cdot 10^{-4}`$, in scientific notation

:::solution Answers
1. $`5.2 \cdot 10^4`$
2. $`9.1 \cdot 10^{-3}`$
3. $`7.3 \cdot 10^6`$
4. $`4 \cdot 10^{-6}`$
5. $`3.8 \cdot 10^5`$. 38 isn't below 10.
6. $`140000`$
7. $`0.00802`$
8. $`9 \cdot 10^9`$
9. $`3 \cdot 10^6`$, from $`30 \cdot 10^5`$.
10. $`2.5 \cdot 10^{-5}`$, from $`0.25 \cdot 10^{-4}`$.
11. $`6.5 \cdot 10^{-3}`$, because $`5 \cdot 10^{-4} = 0.5 \cdot 10^{-3}`$.
:::

## Self-check

> [!CHECK]
> - Why isn't $`42 \cdot 10^3`$ in scientific notation?
> - Which is larger, $`8 \cdot 10^{-6}`$ or $`2 \cdot 10^{-5}`$?
> - What do you have to do before you add two such numbers?

## Checkpoint

You can handle numbers of any size. Next: [AL34](/tracks/algebra/al34-square-roots), the way back from a square.
