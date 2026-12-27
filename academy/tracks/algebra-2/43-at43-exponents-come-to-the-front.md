---
title: "AT43: Exponents come to the front"
group: "Unit 4: Exponentials and logarithms"
summary: An exponent inside a logarithm turns into a factor in front of it. That's what makes logarithms so useful.
---
## What you'll learn

- why $`\log u^n = n \cdot \log u`$
- how to take any product of powers apart
- how to count the digits of a huge number

## Down to the ground

$`u^3`$ is $`u \cdot u \cdot u`$, and a product becomes a sum:

```math
\log u^3 = \log u + \log u + \log u = 3 \log u
```

It works for every exponent, for negative ones and for fractions as well:

> **$`\log_b u^n = n \cdot \log_b u`$, for $`u > 0`$.**

An exponent becomes a plain factor. Remember this one: in two lessons, it will bring an unknown $`x`$ down from the exponent.

```math
\begin{aligned}
\log_2 8^5 &= 5 \cdot \log_2 8 = 5 \cdot 3 = 15 \\
\ln \sqrt{e} &= \ln e^{1/2} = \frac{1}{2}
\end{aligned}
```

## All three rules together

*Take $`\ln \dfrac{x^2 y}{5}`$ apart.* First the product and the quotient, then the exponent:

```math
\begin{aligned}
\ln \frac{x^2 y}{5} &= \ln x^2 + \ln y - \ln 5 \\
&= 2 \ln x + \ln y - \ln 5
\end{aligned}
```

*Write $`2 \log x - 3 \log y`$ as one logarithm.* Now backward: first the factors go up into the exponent, then put it together:

```math
\begin{aligned}
2 \log x - 3 \log y &= \log x^2 - \log y^3 \\
&= \log \frac{x^2}{y^3}
\end{aligned}
```

> [!PITFALL]
> Look at what the exponent belongs to. In $`\log x^2`$, only $`x`$ is squared, and the rule works. In $`(\log x)^2`$, the whole logarithm is squared, and nothing comes to the front. For $`x = 100`$, the first is 4, and so is the second. For $`x = 1000`$, they are 6 and 9.

> [!PITFALL]
> $`\ln x^2`$ also has a value for negative $`x`$, but $`2 \ln x`$ doesn't. For any $`x \ne 0`$, the right way is $`\ln x^2 = 2 \ln \vert x \vert`$. When a letter is positive, you don't need the bars.

## How many digits?

How long is $`2^{100}`$, if you write it out? A number with 31 digits is at least $`10^{30}`$ and below $`10^{31}`$, so its logarithm is between 30 and 31. And that's easy to find:

```math
\log 2^{100} = 100 \cdot \log 2 \approx 30.1
```

So it has 31 digits. The logarithm of base 10 knows the size of a number without writing it down.

> [!NOTE]
> Security people do the same with keys. A key of 128 bits has $`2^{128}`$ possible values, and $`128 \cdot \log 2 \approx 38.5`$. That's a number with 39 digits. Trying them all isn't a plan.

## Practice

All letters are positive.

1. What is $`\log_2 4^{10}`$?
2. What is $`\ln \frac{1}{e^3}`$?
3. What is $`\log \sqrt{10}`$?
4. Take $`\ln (x^2 y)`$ apart, as far as you can.
5. Take $`\log_2 (x^3/8)`$ apart, as far as you can.
6. Take $`\log (100 \sqrt{x})`$ apart, as far as you can.
7. Write $`2 \ln x + \ln 3`$ as one logarithm.
8. Write $`3 \log x - 2 \log y`$ as one logarithm.
9. What is $`2 \log 5 + \log 4`$?
10. How many digits does $`3^{100}`$ have, if $`\log 3 \approx 0.4771`$?

:::solution Answers
1. $`20`$
2. $`-3`$
3. $`\dfrac{1}{2}`$
4. $`2 \ln x + \ln y`$
5. $`3 \log_2 x - 3`$
6. $`2 + \dfrac{1}{2} \log x`$
7. $`\ln (3x^2)`$
8. $`\log \dfrac{x^3}{y^2}`$
9. $`2`$
10. 48, because $`100 \cdot \log 3 \approx 47.7`$.
:::

## Self-check

> [!CHECK]
> - Why does an exponent turn into a factor?
> - What's the difference between $`\log x^2`$ and $`(\log x)^2`$?
> - How do you put $`\ln x + 2 \ln y`$ into one logarithm?
