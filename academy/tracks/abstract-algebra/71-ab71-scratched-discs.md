---
title: "AB71: Scratched discs"
group: "Unit 5: Fields and codes"
summary: A disc has a scratch, and the music plays on. The idea fits into one sentence: two points make a line, so send more than two.
---
## What you'll learn

- how to hide a message in a polynomial
- why lost numbers don't matter
- how to find the wrong ones

## Send points, not numbers

You want to send two numbers, 3 and 2. Make a line of them: $`p(x) = 3 + 2x`$. Don't send 3 and 2, but send points of the line, and more of them than you need. Calculate on $`Z_7`$, so that the numbers stay small:

| $`x`$ | 0 | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|---|
| $`p(x)`$ | 3 | 5 | 0 | 2 | 4 | 6 |

If four of the six numbers get lost, two points are left. And two points are enough for a line. The message is saved!

> [!NOTE]
> A **Reed-Solomon code** makes a message of $`k`$ numbers into a polynomial with a degree below $`k`$, and sends its values at $`n`$ different places. **Any** $`k`$ of the values are enough.

By [AB62](/tracks/abstract-algebra/ab62-split-a-ring), there's exactly one polynomial with a degree below $`k`$ through $`k`$ points, over any field.

## When numbers are wrong

It's worse if a number is wrong and you don't know which one. Say $`3, 5, 0, 2, 6, 6`$ arrives:

```graph
alt: Six points of a line on a clock with 7 numbers: (0, 3), (1, 5), (2, 0), (3, 2), (4, 4) and (5, 6). The point (4, 6) is also there, away from the line, marked as wrong.
title: Values of 3 + 2x on the clock with 7 numbers
x: -0.5..5.9
y: -0.5..7.4
point (0, 3)
point (1, 5)
point (2, 0)
point (3, 2)
point (4, 4)
point (5, 6)
point (4, 6) "wrong"
```

Five points are on one line, and one isn't. So the point at 4 is wrong. Could another line fit as well?

> [!NOTE]
> The smallest distance is $`d = n - k + 1`$. So $`n - k`$ lost numbers are no problem, and neither are $`\frac{n - k}{2}`$ wrong ones, rounded down.

> **Why?** The difference of two different polynomials with degrees below $`k`$ has at most $`k - 1`$ zeros, as in [AB55](/tracks/abstract-algebra/ab55-divide-and-count-the-zeros). So they agree at $`k - 1`$ places at most, and differ at $`n - k + 1`$ places or more. ∎

Here, $`n = 6`$ and $`k = 2`$. So $`d = 5`$, and two wrong numbers can be repaired. No code with the same length and as many words has a larger distance: it's as good as it gets.

## Why bytes?

You need at least $`n`$ different places, so the field can't be too small. Computers take $`\mathbb{F}_{256}`$, where each member is a byte. And that has a second advantage: a scratch flips many bits in a row, but these are only a few bytes. If all 8 bits of a byte are wrong, it's still **one** mistake.

An audio CD has two such codes, with 28 bytes for 24 and 32 bytes for 28. And it spreads neighbors far apart, so a scratch hits many words only a little. That way, a scratch of 2 millimeters is repaired completely.

QR codes do the same, so they can still be read with a logo on them. So did Voyager 2, when it sent its pictures from Uranus and Neptune.

> [!PITFALL]
> The clock needs a prime number of hours, or it has to be another field such as $`\mathbb{F}_{256}`$. On $`Z_{256}`$, a line can have the value 0 at 128 places, and nothing works any more.

> [!TIP]
> `reedsolomon([3, 2], 6, Z_7)` ([try it](/math#reedsolomon%28%5B3%2C%202%5D%2C%206%2C%20Z_7%29)) sends the message, and `rsrepair([3, 5, 0, 2, 6, 6], 2, Z_7)` ([try it](/math#rsrepair%28%5B3%2C%205%2C%200%2C%202%2C%206%2C%206%5D%2C%202%2C%20Z_7%29)) gets it back.

## Practice

Calculate on $`Z_7`$.

1. The message is 1 and 3, so $`p(x) = 1 + 3x`$. What's the value at 4?
2. A line has the values 2 at 0 and 5 at 1. What's its value at 3?
3. A line should have the values $`1, 3, 5, 0, 6`$ at 0 to 4, but one is wrong. At which place?
4. How many messages with two numbers are there?

And now:

5. $`n = 7`$ and $`k = 3`$. What's the smallest distance?
6. How many lost numbers are no problem there?
7. How many wrong numbers can you repair there?
8. Satellites use 255 bytes for 223. How many wrong bytes can they repair?
9. At how many places can two different polynomials with a degree below 4 agree at most?

:::solution Answers
1. $`6`$. $`1 + 12 = 13`$, and that leaves 6.
2. $`4`$. The line is $`2 + 3x`$, and $`2 + 9 = 11`$ leaves 4.
3. $`4`$. It's $`1 + 2x`$, and $`1 + 8 = 9`$ leaves 2, not 6.
4. $`49`$. $`7^2 = 49`$.
5. $`5`$. $`7 - 3 + 1 = 5`$.
6. $`4`$. $`7 - 3 = 4`$.
7. $`2`$. Half of 4.
8. $`16`$. $`\frac{255 - 223}{2} = 16`$.
9. $`3`$. Their difference has at most 3 zeros.
:::

## Self-check

> [!CHECK]
> - Why are any $`k`$ values enough?
> - Why does a repair need two extra numbers for each mistake?
> - What's good about bytes when there's a scratch?
