---
title: "DM86: The lock anyone can close"
group: "Unit 6: The math behind encryption"
summary: RSA has two keys: everybody may know the one that locks, and only you have the one that opens.
---
## What you'll learn

- how to make a pair of RSA keys
- how to lock and open a message with them
- which numbers must stay secret, and why

## Two keys

With all ciphers so far, whoever can lock can also open. RSA is different. Think of open padlocks that you give away to everybody. Anyone can snap one shut around a box. But only you have the key.

> [!NOTE]
> - The **public key** locks. You put it on your website.
> - The **private key** opens. Nobody else ever gets it.

## Make your keys

1. Pick two different primes: $`p = 5`$ and $`q = 11`$.
2. Multiply them: $`n = 55`$. That's the clock on which you'll calculate.
3. Count the numbers coprime to $`n`$ ([DM79](/tracks/discrete-math/dm79-strangers-to-n)): $`\varphi(n) = (p - 1)(q - 1) = 4 \cdot 10 = 40`$.
4. Pick an $`e`$ that's coprime to 40: $`e = 3`$.
5. Find its inverse on the clock with 40 places ([DM75](/tracks/discrete-math/dm75-divide-on-a-clock)): $`3 \cdot 27 = 81 \equiv 1 \pmod{40}`$, so $`d = 27`$.

The public key is $`(n, e) = (55, 3)`$. The private key is $`d = 27`$. Never show $`p`$, $`q`$ and $`\varphi(n)`$ to anyone.

## Lock and open

> [!NOTE]
> A message is a number $`m`$ from 0 to $`n - 1`$.
>
> ```math
> \text{lock: } c = m^e \bmod n \qquad \text{open: } m = c^d \bmod n
> ```

*Somebody wants to send you a 7.* They take your public key: $`7^3 = 343 = 6 \cdot 55 + 13`$. So they send 13.

You take $`13^{27} \bmod 55`$. With $`27 = 16 + 8 + 2 + 1`$:

| Power | Rest for 55 |
|---|---|
| $`13^1`$ | 13 |
| $`13^2`$ | 4 |
| $`13^4`$ | 16 |
| $`13^8`$ | 36 |
| $`13^{16}`$ | 31 |

$`31 \cdot 36 \equiv 16`$, then $`16 \cdot 4 = 64 \equiv 9`$, then $`9 \cdot 13 = 117 \equiv 7`$. There's the 7 ✓.

Why does it always come back? That's worth a lesson of its own, the next one.

## What an attacker sees

Everybody knows 55 and 3. To find $`d`$, you need $`\varphi(n)`$, and for that, you need $`p`$ and $`q`$. So the attacker has to split $`n`$ into its primes. For 55, that's a joke. For a number with 617 digits, that's 2,048 bits, nobody can do it.

> [!NOTE]
> RSA rests on this: multiplying two primes is easy, and splitting the product is hard. Again a one-way function, but this time with a back door for the one who knows $`p`$ and $`q`$.

It's named after Ron Rivest, Adi Shamir and Leonard Adleman, who published it in 1977. Clifford Cocks had found the same thing in 1973 for the British secret service.

> [!PITFALL]
> $`d`$ is the inverse of $`e`$ modulo $`\varphi(n)`$, **not** modulo $`n`$. As in [DM77](/tracks/discrete-math/dm77-huge-powers-small-rests), the exponents live on another clock.

> [!PITFALL]
> The message has to be smaller than $`n`$. If you lock 60 with $`n = 55`$, a 5 comes back.

## Real keys

$`p`$ and $`q`$ have about 300 digits each. Nearly everyone takes $`e = 65537 = 2^{16} + 1`$. It's prime, and in binary, it has only two ones, so locking takes 17 multiplications.

RSA is slow, though, and the messages are short. So you lock only a **key** with it, and with that key, AES locks the long message.

> [!TIP]
> `rsa(5, 11, 3)` ([try it](/math#rsa%285%2C%2011%2C%203%29)) gives $`n`$ and $`d`$, and `powmod(7, 3, 55)` ([try it](/math#powmod%287%2C%203%2C%2055%29)) locks the 7.

## Practice

Take $`p = 3`$ and $`q = 11`$.

1. What's $`n`$?
2. What's $`\varphi(n)`$?
3. $`e = 3`$. What's $`d`$?
4. Lock the message 2.
5. Open the message 4.

Think:

6. For $`p = 5`$ and $`q = 7`$, is $`e = 3`$ allowed?
7. What's the smallest $`e \ge 2`$ for $`p = 5`$ and $`q = 7`$?
8. Your enemy knows $`n = 77`$ and $`\varphi(n) = 60`$. What's $`p + q`$? Use that $`\varphi(n) = n - (p + q) + 1`$.
9. $`n = 91`$ and $`e = 5`$ are public. Break it: what's $`d`$?

:::solution Answers
1. $`33`$
2. $`20`$, because $`2 \cdot 10 = 20`$.
3. $`7`$, because $`21 \equiv 1 \pmod{20}`$.
4. $`8`$, because $`2^3 = 8`$.
5. $`16`$, because $`4^7 = 16384 = 496 \cdot 33 + 16`$. Check: $`16^3 = 4096 \equiv 4`$.
6. No. $`\varphi(35) = 24`$, and 3 divides that.
7. $`5`$, because 2, 3 and 4 share a factor with 24.
8. $`18`$, because $`77 - 60 + 1 = 18`$. So $`p`$ and $`q`$ are 7 and 11. Whoever has $`\varphi(n)`$ has the primes.
9. $`29`$. $`91 = 7 \cdot 13`$, so $`\varphi(n) = 72`$, and $`5 \cdot 29 = 145 = 2 \cdot 72 + 1`$.
:::

## Self-check

> [!CHECK]
> - Which numbers do you publish?
> - What do you need $`\varphi(n)`$ for?
> - Why can't an attacker simply calculate $`d`$?

## Checkpoint

7 became 13, and 13 became 7 again. Is that a coincidence, or does it work for every message? [DM87](/tracks/discrete-math/dm87-why-rsa-comes-back) proves it, and shows how people get it wrong all the same.
