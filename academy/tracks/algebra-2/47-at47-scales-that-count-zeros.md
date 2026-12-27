---
title: "AT47: Scales that count zeros"
group: "Unit 4: Exponentials and logarithms"
summary: Sound, acid, earthquakes and passwords: when numbers get too different, people measure their logarithm instead.
---
## What you'll learn

- why some scales go up by 1 when the thing gets 10 times as large
- how to read decibels, pH and magnitudes
- how to compare two values on such a scale

## Too large for a ruler

The quietest sound you can hear and a rock concert differ by a factor of about 1,000,000,000,000 in power. On an ordinary scale, everything except the concert would sit at 0. The logarithm of that factor is just 12. So people take the logarithm, and the numbers become handy.

> **On a logarithmic scale, equal steps mean equal factors.**

For each scale, you only need to know one thing: which step stands for which factor.

| Scale | One step | means |
|---|---|---|
| decibels (dB) | 10 more | 10 times the power |
| pH | 1 **less** | 10 times as acidic |
| earthquake magnitude | 1 more | the ground shakes 10 times as far |
| bits | 1 more | twice as many possibilities |

## Decibels

```math
L = 10 \cdot \log \frac{P}{P_0}
```

$`P`$ is the power, and $`P_0`$ is the one you compare with. A thousand times the power gives $`10 \cdot \log 1000 = 30`$ dB more.

And twice the power? $`10 \cdot \log 2 \approx 3.0`$. So two machines that each make 70 dB make 73 dB together, not 140.

## pH

The pH tells how many ions of hydrogen there are, in moles per liter:

```math
\text{pH} = -\log h
```

Pure water has $`h = 10^{-7}`$, so its pH is 7. Vinegar is around 3. The minus makes the numbers positive, and it turns the scale around: a **lower** pH is **more** acidic.

*How much more acidic is pH 3 than pH 7?* 4 steps, so the factor is $`10^4 = 10000`$.

## Compare two values

Never divide the numbers on the scale. **Subtract** them, and turn the difference back into a factor.

*An earthquake of magnitude 7, compared to one of magnitude 5?* The difference is 2, so the ground shakes $`10^2 = 100`$ times as far. It isn't "a bit stronger, 7 is 1.4 times 5".

> [!NOTE]
> For the **energy** of an earthquake, one step is a factor of about 32, and two steps are a factor of 1,000. A question has to say what it compares.

## Bits

A password made of 8 random lowercase letters has $`26^8`$ possibilities. Written as a power of 2, that's

```math
\log_2 26^8 = 8 \cdot \log_2 26 \approx 37.6
```

You say that it has 37.6 bits of **entropy**. Each additional bit doubles the work for somebody who tries them all, and each letter adds 4.7 bits. That's why long beats complicated.

## Practice

1. A lemon has $`h = 0.01`$. What's its pH?
2. Something has a pH of 5. What's $`h`$?
3. How many times as acidic is pH 4 as pH 7?
4. By how many decibels does the level rise, if the power is a million times as large?
5. By how many decibels does the level rise, if the power is 5 times as large? Round to one decimal.
6. One sound has 70 dB, the other 50 dB. How many times as large is the power of the first one?
7. The ground shakes 1,000 times as far in earthquake A as in B. B has magnitude 4. What's the magnitude of A?
8. How many bits do you need at least, to give 1,000 things different numbers?
9. A password has 10 random lowercase letters. How many bits is that? Round to one decimal.
10. What's the pH for $`h = 0.0002`$? Round to one decimal.

:::solution Answers
1. 2, because $`-\log 0.01 = 2`$.
2. 0.00001, because $`10^{-5} = 0.00001`$.
3. 1000, because $`10^{7 - 4} = 1000`$.
4. 60, because $`10 \cdot \log 1000000 = 60`$.
5. 7.0, because $`10 \cdot \log 5 \approx 7.0`$.
6. 100, because $`10^{(70 - 50)/10} = 100`$.
7. 7, because $`4 + \log 1000 = 7`$.
8. 10, because $`\log_2 1000 \approx 9.97`$, and 9 would be too few.
9. 47.0, because $`10 \cdot \log_2 26 \approx 47.0`$.
10. 3.7, because $`-\log 0.0002 \approx 3.7`$.
:::

## Self-check

> [!CHECK]
> - What do equal steps on a logarithmic scale mean?
> - Why don't two sounds of 70 dB make 140 dB?
> - Why is a lower pH more acidic?
