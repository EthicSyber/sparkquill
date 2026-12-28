---
title: "DM87: Why RSA comes back"
group: "Unit 6: The math behind encryption"
summary: The proof that opening undoes locking, and four ways to get RSA wrong.
---
## What you'll learn

- why $`m^{ed}`$ is $`m`$ again, for every message
- how to open messages four times faster
- why nobody should use RSA as plainly as in [DM86](/tracks/discrete-math/dm86-the-lock-anyone-can-close)

## The proof

Locking and opening together give $`(m^e)^d = m^{ed}`$. By the choice of $`d`$, you have $`ed = 1 + k \cdot (p-1)(q-1)`$ for some $`k`$.

> [!NOTE]
> For every $`m`$ from 0 to $`n - 1`$: $`m^{ed} \equiv m \pmod n`$.

> *Why?* Look at $`p`$ alone first.
>
> - If $`p`$ doesn't divide $`m`$, then by Fermat, $`m^{p-1} \equiv 1 \pmod p`$. So $`m^{ed} = m \cdot (m^{p-1})^{k(q-1)} \equiv m \cdot 1 = m`$.
> - If $`p`$ divides $`m`$, both sides are 0 modulo $`p`$.
>
> So $`p`$ divides $`m^{ed} - m`$ in any case. With $`q`$, it's the same. $`p`$ and $`q`$ are coprime, so $`pq = n`$ divides it, too. ∎

Everything from the last unit comes together in this one proof: Fermat ([DM78](/tracks/discrete-math/dm78-fermats-little-theorem)), coprime numbers ([DM68](/tracks/discrete-math/dm68-two-jugs-of-water)), and the inverse on a clock ([DM75](/tracks/discrete-math/dm75-divide-on-a-clock)).

## A smaller key

The proof only needs that $`ed - 1`$ is a multiple of $`p - 1`$ **and** of $`q - 1`$. The least common multiple is enough. For 5 and 11, that's $`\text{lcm}(4, 10) = 20`$ instead of 40. So $`d = 7`$ opens the same messages as $`d = 27`$: $`3 \cdot 7 = 21 \equiv 1 \pmod{20}`$. Real programs often use this one.

## Faster with two clocks

You know $`p`$ and $`q`$, so you can open the message on both small clocks, and put the rests together as in [DM76](/tracks/discrete-math/dm76-two-clocks-at-once).

*Open 13 with $`p = 5`$, $`q = 11`$ and $`d = 27`$.*

- Modulo 5: $`13 \equiv 3`$, and $`27 \equiv 3 \pmod 4`$. So $`3^3 = 27 \equiv 2`$.
- Modulo 11: $`13 \equiv 2`$, and $`27 \equiv 7 \pmod{10}`$. So $`2^7 = 128 \equiv 7`$.
- Which number has the rests 2 and 7? It's 7 ✓.

Numbers with half the digits and exponents with half the digits: that's about four times faster.

## How to get it wrong

**1. Guess the message.** You know that the message is "yes" or "no". Then lock both with the public key, and look which one fits. Plain RSA always locks the same message the same way.

**2. Take a root.** With $`e = 3`$ and a small message, $`m^3`$ may be less than $`n`$. Then there's no clock at all: somebody sends $`c = 125`$ with a huge $`n`$, and everybody sees $`m = \sqrt[3]{125} = 5`$.

**3. Multiply.** $`(m_1 \cdot m_2)^e = m_1^e \cdot m_2^e`$. So an attacker can take your locked message and turn it into another valid one, without opening it.

**4. Share a prime.** If two people's $`n`$ share the prime $`p`$, then $`\gcd(n_1, n_2) = p`$. Euclid finds it in a moment, and both keys are broken. In 2012, researchers did that with millions of keys from the internet, and thousands fell. The devices had made their primes with bad randomness.

> [!NOTE]
> That's why real programs mix random bits into every message before they lock it. This is called **padding**. OAEP is the usual way.

> [!PITFALL]
> The math of RSA is right, and still plain RSA isn't safe. Never write encryption yourself for real data. Use a well-known library, and there, the finished functions with padding.

> [!TIP]
> `crt([2, 7], [5, 11])` ([try it](/math#crt%28%5B2%2C%207%5D%2C%20%5B5%2C%2011%5D%29)) puts the two rests together, and `gcd(8633, 9797)` ([try it](/math#gcd%288633%2C%209797%29)) finds a shared prime.

## Practice

Take $`p = 5`$, $`q = 11`$ and $`e = 3`$.

1. What's $`2^{81}`$ modulo 55?
2. Lock the message 4.
3. What does the locked message 1 open to, without calculating?

Think:

4. $`p = 7`$ and $`q = 13`$. What's the lcm of $`p - 1`$ and $`q - 1`$?
5. $`e = 3`$, and $`n`$ has 600 digits. Somebody sends $`c = 1728`$. What's the message?
6. Two keys are $`n_1 = 143`$ and $`n_2 = 187`$. Which prime do they share?
7. Message 2 is locked to 8, and message 3 to 27, both modulo 55. What's 6 locked to?
8. Why must $`p`$ and $`q`$ be different? For $`p = q = 5`$ and $`m = 5`$, what's $`m^{ed} \bmod 25`$ for any $`ed \ge 2`$?
9. How many of the messages from 0 to 54 come back unchanged after locking and opening?

:::solution Answers
1. $`2`$, because $`81 = 3 \cdot 27 = ed`$.
2. $`9`$, because $`64 = 55 + 9`$.
3. $`1`$. 0 and 1 are never hidden by plain RSA.
4. $`12`$, because $`\text{lcm}(6, 12) = 12`$.
5. $`12`$, because $`12^3 = 1728`$.
6. $`11`$, because $`143 = 11 \cdot 13`$ and $`187 = 11 \cdot 17`$.
7. $`51`$, because $`8 \cdot 27 = 216 = 3 \cdot 55 + 51`$. Nobody needed the private key.
8. $`0`$, because 25 divides every such power. The 5 is lost.
9. $`55`$, all of them. That's what the proof says.
:::

## Self-check

> [!CHECK]
> - Why is it enough to look at $`p`$ and $`q`$ one at a time?
> - What happens to a message that $`p`$ divides?
> - What's padding for?

## Checkpoint

What if you use the keys the other way around, and lock with the **private** one? Then everybody can open it, and that's more useful than it sounds: [DM88](/tracks/discrete-math/dm88-sign-here).
