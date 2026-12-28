---
title: "DM79: Strangers to n"
group: "Unit 5: Whole numbers and primes"
summary: Count the numbers that share no factor with n. The result is the exponent that brings every power back to 1.
---
## What you'll learn

- what $`\varphi(n)`$ counts, and how to calculate it
- Euler's theorem, Fermat's big sister
- why it's hard if you don't know the primes

## Count the coprime ones

Which numbers from 1 to 12 share no factor with 12? 1, 5, 7 and 11. That's four of them.

> [!NOTE]
> **Euler's phi function** $`\varphi(n)`$ is the number of integers from 1 to $`n`$ that are coprime to $`n`$.

You know them already: they're exactly the numbers that have an inverse modulo $`n`$, by [DM75](/tracks/discrete-math/dm75-divide-on-a-clock).

- For a prime, everything below it is coprime: $`\varphi(p) = p - 1`$.
- For a power of a prime, only the multiples of $`p`$ drop out, one number in $`p`$: $`\varphi(p^k) = p^k - p^{k-1}`$. So $`\varphi(8) = 8 - 4 = 4`$.
- For **coprime** $`m`$ and $`n`$: $`\varphi(mn) = \varphi(m) \cdot \varphi(n)`$.

The last one is the Chinese remainder theorem from [DM76](/tracks/discrete-math/dm76-two-clocks-at-once). A number up to $`mn`$ is a pair of rests, and it's coprime to $`mn`$ exactly when each rest is coprime to its own modulus. So you choose the first one and the second one, and you multiply.

> [!NOTE]
> If $`n`$ has the primes $`p, q, \dots`$, each counted once, then
>
> ```math
> \varphi(n) = n \cdot \left(1 - \frac{1}{p}\right) \cdot \left(1 - \frac{1}{q}\right) \cdots
> ```

$`\varphi(360) = 360 \cdot \frac{1}{2} \cdot \frac{2}{3} \cdot \frac{4}{5} = 96`$. It's inclusion and exclusion from [DM41](/tracks/discrete-math/dm41-everybody-gets-the-wrong-hat) in a short form.

## Euler's theorem

> [!NOTE]
> If $`a`$ and $`n`$ are coprime, then
>
> ```math
> a^{\varphi(n)} \equiv 1 \pmod n
> ```

For a prime $`n`$, that's Fermat's theorem. And the proof is the same one. Take only the coprime rests, multiply all of them by $`a`$, and they're shuffled. For 12 and 5: 1, 5, 7, 11 become 5, 1, 11, 7. Compare the products, cancel, done. ∎

*What are the last two digits of $`3^{2026}`$?* $`\varphi(100) = 100 \cdot \frac{1}{2} \cdot \frac{4}{5} = 40`$. $`2026 \equiv 26 \pmod{40}`$, so it's $`3^{26}`$. With $`3^{10} = 59049 \equiv 49`$ and $`3^{20} \equiv 49^2 = 2401 \equiv 1`$, that's $`3^6 = 729`$. The last two digits are 29.

> [!PITFALL]
> $`\varphi(n)`$ isn't always the **order**, only a multiple of it. Modulo 8, $`\varphi(8) = 4`$, but $`3^2 = 9 \equiv 1`$ already.

## The secret in phi

Take two primes $`p`$ and $`q`$. Then

```math
\varphi(pq) = (p - 1)(q - 1)
```

For $`n = 77 = 7 \cdot 11`$, it's $`6 \cdot 10 = 60`$. Whoever knows $`p`$ and $`q`$ gets $`\varphi(n)`$ in a second. But if you only see $`n`$, and it has 600 digits, you have to take it apart first. And nobody knows how to do that in a lifetime.

One number that everybody may see, and a second one that only you know. Take this thought with you. It's how the lock in your browser works.

> [!TIP]
> `totient(360)` ([try it](/math#totient%28360%29)) calculates it from the primes.

## Practice

1. $`\varphi(10)`$
2. $`\varphi(17)`$
3. $`\varphi(27)`$
4. $`\varphi(100)`$
5. $`\varphi(5 \cdot 13)`$

What's the rest?

6. $`7^{41}`$ for 10
7. $`5^{25}`$ for 12

Think:

8. How many fractions between 0 and 1 with the denominator 24 can't be reduced?
9. $`n = pq`$ is 55. Which $`\varphi(n)`$ belongs to it?

:::solution Answers
1. $`4`$: 1, 3, 7 and 9.
2. $`16`$, because 17 is prime.
3. $`18`$, because $`27 - 9 = 18`$.
4. $`40`$
5. $`48`$, because $`4 \cdot 12 = 48`$.
6. $`7`$, because $`\varphi(10) = 4`$, and $`41 \equiv 1 \pmod 4`$.
7. $`5`$, because $`\varphi(12) = 4`$, and $`25 \equiv 1 \pmod 4`$.
8. $`8`$, because $`\varphi(24) = 24 \cdot \frac{1}{2} \cdot \frac{2}{3} = 8`$.
9. $`40`$, because $`4 \cdot 10 = 40`$.
:::

## Self-check

> [!CHECK]
> - Which numbers does $`\varphi(n)`$ count?
> - Where does the Chinese remainder theorem come in?
> - Why is $`\varphi(n)`$ hard to find for a huge $`n = pq`$?

## Checkpoint

You've come from cookies to a theorem about all moduli. Test yourself with the [whole numbers and primes deck](/decks/whole-numbers-and-primes). In the last unit, all of it comes together: secret messages, keys that you can exchange in public, and signatures that nobody can fake.
