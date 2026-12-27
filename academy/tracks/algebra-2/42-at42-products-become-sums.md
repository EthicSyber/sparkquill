---
title: "AT42: Products become sums"
group: "Unit 4: Exponentials and logarithms"
summary: The logarithm of a product is the sum of the logarithms. It's the rule for exponents, seen from the other side.
---
## What you'll learn

- why $`\log (u v) = \log u + \log v`$
- the same for a quotient
- how to take a logarithm apart, and how to put two together

## Why it has to be true

A logarithm is an exponent, and when you multiply powers, you **add** the exponents. That's the whole idea:

```math
\begin{aligned}
8 \cdot 32 &= 2^3 \cdot 2^5 = 2^{3 + 5} \\
\log_2 (8 \cdot 32) &= 3 + 5 = \log_2 8 + \log_2 32
\end{aligned}
```

Nothing is special about 8 and 32. Every positive $`u`$ and $`v`$ is some power of $`b`$. When you multiply them, the exponents add up. When you divide, they are subtracted:

> **$`\log_b (u \cdot v) = \log_b u + \log_b v`$**
>
> **$`\log_b \dfrac{u}{v} = \log_b u - \log_b v`$**
>
> The base is the same everywhere, and $`u`$ and $`v`$ are positive.

## Put together

Two numbers that aren't nice alone can be nice together:

```math
\begin{aligned}
\log_6 4 + \log_6 9 &= \log_6 (4 \cdot 9) = \log_6 36 = 2 \\
\log 300 - \log 3 &= \log \frac{300}{3} = \log 100 = 2
\end{aligned}
```

And with letters:

```math
\ln x + \ln 5 = \ln (5x)
```

## Take apart

The other direction pulls out what you know. For $`x > 0`$:

```math
\log_2 (8x) = \log_2 8 + \log_2 x = 3 + \log_2 x
```

> [!PITFALL]
> The rule is about a **product** inside. For a sum inside, there's no rule at all: $`\log (u + v)`$ isn't $`\log u + \log v`$. Test it: $`\log (50 + 50) = \log 100 = 2`$, but $`\log 50 + \log 50 \approx 3.40`$. And $`\dfrac{\log 8}{\log 2}`$ isn't $`\log 8 - \log 2`$, either. That's a quotient **of** logarithms, not the logarithm of a quotient.

> [!NOTE]
> For 300 years, this rule was the fastest way to multiply. You looked up two logarithms in a book, added them, and looked up which number belongs to the sum. A slide rule does the same with two rulers: it adds lengths, and it reads as a product.

## Practice

All letters are positive.

1. What is $`\log_6 12 + \log_6 3`$?
2. What is $`\log 200 - \log 2`$?
3. What is $`\log_2 48 - \log_2 3`$?
4. What is $`\log 5 + \log 20`$?
5. Take $`\log_3 (9x)`$ apart, as far as you can.
6. Take $`\ln (x/y)`$ apart, as far as you can.
7. Write $`\ln x + \ln 7`$ as one logarithm.
8. Write $`\log x + \log y - \log 2`$ as one logarithm.
9. $`\log 2 \approx 0.301`$ and $`\log 3 \approx 0.477`$. What is $`\log 6`$, with three decimals and no logarithm key?
10. $`\log 2 \approx 0.301`$. What is $`\log 5`$, with three decimals and no logarithm key?

:::solution Answers
1. $`2`$
2. $`2`$
3. $`4`$
4. $`2`$
5. $`\log_3 x + 2`$
6. $`\ln x - \ln y`$
7. $`\ln (7x)`$
8. $`\log \dfrac{xy}{2}`$
9. 0.778, the sum of the two, because $`6 = 2 \cdot 3`$.
10. 0.699, because $`5 = 10 \div 2`$, so it's $`1 - 0.301 = 0.699`$.
:::

## Self-check

> [!CHECK]
> - Which rule for powers is behind $`\log (u v) = \log u + \log v`$?
> - What can you do with $`\log (x + 3)`$?
> - Why must the bases be the same?
