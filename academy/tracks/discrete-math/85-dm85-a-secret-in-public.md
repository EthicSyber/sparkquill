---
title: "DM85: A secret in public"
group: "Unit 6: The math behind encryption"
summary: Two people agree on a key while everybody listens, and still nobody else knows it.
---
## What you'll learn

- how the Diffie–Hellman key exchange works
- why a listener can't follow
- why you still have to know who's at the other end

## The problem

For [DM81](/tracks/discrete-math/dm81-a-key-as-long-as-the-message), both sides need the same key. For thousands of years, that meant that somebody had to carry it there. But you open a web page on the other side of the world, and a second later, both sides have a key. All the messages before went through strangers' computers, for everybody to read. How?

## Mix it twice

Ada and Ben choose a prime $`p`$ and a primitive root $`g`$. Everybody may know them. Take $`p = 17`$ and $`g = 3`$.

| | Ada | Ben |
|---|---|---|
| picks a secret | $`a = 5`$ | $`b = 7`$ |
| sends | $`3^5 \equiv 5`$ | $`3^7 \equiv 11`$ |
| gets | 11 | 5 |
| works out | $`11^5 \equiv 10`$ | $`5^7 \equiv 10`$ |

Both have 10, and nobody ever sent a 10!

> [!NOTE]
> **Diffie–Hellman key exchange:** one side sends $`A = g^a`$, the other one $`B = g^b`$. The key is
>
> ```math
> B^a = (g^b)^a = g^{ab} = (g^a)^b = A^b
> ```

It works because it doesn't matter which power you take first.

## What a listener knows

Eve hears everything: $`p = 17`$, $`g = 3`$, 5 and 11. To get the key, she'd need one of the secrets. So she has to solve $`3^a \equiv 5 \pmod{17}`$, and that's the discrete logarithm from [DM84](/tracks/discrete-math/dm84-easy-there-hard-back). For 17, she needs a minute. For a prime with 617 digits, she'd need longer than the universe is old.

> [!PITFALL]
> What if Eve multiplies what she has? $`g^a \cdot g^b = g^{a+b}`$. That's a sum in the exponent, not the product. It doesn't help her.

It was published in 1976 by Whitfield Diffie and Martin Hellman, who built on ideas of Ralph Merkle. The British secret service had found it a few years earlier and told nobody until 1997.

## The person in the middle

There's a hole, though. How does Ada know that the 11 is really from Ben? Mallory could sit between them:

- Mallory catches both messages, and sends Ada and Ben a number of her own.
- Now she shares one key with Ada and another one with Ben.
- She opens each message, reads it, locks it again and passes it on. Nobody notices.

> [!PITFALL]
> Diffie–Hellman protects you from people who **listen**. It doesn't protect you from someone who **changes** the messages. For that, the numbers have to be signed ([DM88](/tracks/discrete-math/dm88-sign-here)). In your browser, that's what the certificate behind the lock sign is for.

## A new key every time

Your browser throws the secrets $`a`$ and $`b`$ away after each visit. So if somebody records everything today and steals the server's keys next year, the old recordings stay locked. This is called **forward secrecy**.

> [!TIP]
> `diffie(3, 17, 5, 7)` ([try it](/math#diffie%283%2C%2017%2C%205%2C%207%29)) plays both sides at once.

## Practice

Take $`p = 23`$ and $`g = 5`$.

1. Ada's secret is 4. What does she send?
2. Ben's secret is 3. What does he send?
3. What's their key?

Take $`p = 11`$ and $`g = 2`$.

4. Ada sends 5, Ben sends 8. Eve finds out that $`2^3 = 8`$. What's the key?
5. What would the key be if Ada's secret were 10?

Think:

6. Why isn't $`g = 1`$ a good choice? Which key would come out?
7. Four people each want a key with every other one. How many exchanges is that?
8. $`p = 101`$, and $`g`$ is a primitive root. How many secrets are there from 1 to $`p - 1`$?
9. Does Diffie–Hellman tell Ada who she's talking to?

:::solution Answers
1. $`4`$, because $`5^4 = 625 = 27 \cdot 23 + 4`$.
2. $`10`$, because $`125 = 5 \cdot 23 + 10`$.
3. $`18`$, because $`10^4 = 10000 = 434 \cdot 23 + 18`$. And $`4^3 = 64 \equiv 18`$, too.
4. $`4`$, because $`5^3 = 125 = 11 \cdot 11 + 4`$.
5. $`1`$, because every number to the power of 10 is 1, by Fermat. That's a bad secret.
6. $`1`$. All powers of 1 are 1, and everybody knows the key.
7. $`6`$, because $`\binom{4}{2} = 6`$.
8. $`100`$
9. No. It could be anybody.
:::

## Self-check

> [!CHECK]
> - What's public, and what's secret?
> - Why do both get the same key?
> - What can somebody in the middle do?

## Checkpoint

Here, both sides had to send something first. There's also a lock that you can hang out on the street, open, and anyone can close it: [DM86](/tracks/discrete-math/dm86-the-lock-anyone-can-close).
