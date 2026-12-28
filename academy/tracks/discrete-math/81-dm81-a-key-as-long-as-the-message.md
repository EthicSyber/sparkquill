---
title: "DM81: A key as long as the message"
group: "Unit 6: The math behind encryption"
summary: XOR locks a message perfectly, if you use the key only once.
---
## What you'll learn

- how to lock bits with XOR
- why the one-time pad can't be broken
- what goes wrong if you use a key twice

## A switch for every bit

A computer stores a text as bits. H is 72, in binary 01001000. Now throw a coin 8 times. That's your key, say 01101011. Compare both rows with the **XOR** from [DM5](/tracks/discrete-math/dm05-logic-in-wires): two different digits give 1, two equal ones give 0.

| | |
|---|---|
| Message | 01001000 |
| Key | 01101011 |
| Locked | 00100011 |

> [!NOTE]
> XOR has the sign $`\oplus`$, and three rules make it the perfect lock:
>
> ```math
> a \oplus a = 0 \qquad a \oplus 0 = a \qquad (a \oplus b) \oplus c = a \oplus (b \oplus c)
> ```

So the same key opens the message again: $`(m \oplus k) \oplus k = m \oplus (k \oplus k) = m \oplus 0 = m`$. A key bit 1 flips the bit, and a second flip undoes it.

XOR is nothing but addition modulo 2, for each place on its own: $`1 + 1 \equiv 0`$.

## It can't be broken

Say you catch the locked byte 00100011, and you can try all 256 keys. What do you get? All 256 bytes, each one once. H is among them, but so is every other letter. Nothing tells you which one is right.

> [!NOTE]
> A **one-time pad** is a random key that's as long as the message and is used once. For every message of that length, there's exactly one key that leads to the same ciphertext. So the ciphertext tells an attacker nothing apart from the length.

Claude Shannon proved this in the 1940s, and he proved the other half, too: for perfect secrecy, there must be **at least as many keys as messages**. The perfect lock can't be had with a short key.

## Never twice

Say you lock two messages with the same key:

```math
(m_1 \oplus k) \oplus (m_2 \oplus k) = m_1 \oplus m_2
```

The key is gone! What's left are two texts on top of each other, and people can take those apart. In the 1940s, Soviet offices reused some pages of their pads, and American codebreakers read thousands of messages for that reason. The project was called Venona.

> [!PITFALL]
> "One-time" is the whole secret. With a second use, the perfect lock turns into a weak one.

## What computers do instead

For a movie with 5 GB, you'd need a key of 5 GB, and a safe way to bring it to the other side. That isn't practical. So today's ciphers take a **short** key, such as 256 bits, and make a long row of bits from it that looks random. Then they XOR. That's what ChaCha20 does, and AES in most of its modes.

It isn't perfect in Shannon's sense, because an attacker could try all $`2^{256}`$ keys. But that's a number with 78 digits. Nobody will.

> [!PITFALL]
> XOR hides a message, but it doesn't protect it from **changes**. If you flip a bit of the ciphertext, the same bit of the message flips. So real programs always add a check that notices this. Use a finished library for it, and never your own cipher.

> [!TIP]
> `xor(72, 107)` ([try it](/math#xor%2872%2C%20107%29)) shows the three rows for the letter H.

## Practice

Work out:

1. $`12 \oplus 10`$, with 1100 and 1010
2. $`25 \oplus 25`$
3. $`37 \oplus 0`$
4. $`7 \oplus 8`$, with 0111 and 1000
5. $`x \oplus 9 = 14`$. What's $`x`$?

Think:

6. How many keys with 10 bits are there?
7. The key 5 locks two messages, and you get 3 and 12. What's the XOR of the two messages?
8. A message has 200 bytes. How many bits does a one-time pad for it need?
9. Is a one-time pad still perfect if you take the text of a book as the key?

:::solution Answers
1. $`6`$, because it's 0110.
2. $`0`$
3. $`37`$
4. $`15`$, because it's 1111.
5. $`7`$, because $`14 \oplus 9`$ is 0111.
6. $`1024`$, because $`2^{10} = 1024`$.
7. $`15`$, because $`3 \oplus 12`$ is 1111. You don't need the key.
8. $`1600`$
9. No. A book isn't random. Its letters have the same frequencies as every text, and that shows.
:::

## Self-check

> [!CHECK]
> - Why does the same key open the message?
> - Why don't you learn anything if you try all keys?
> - What do you see if a key is used twice?

## Checkpoint

All of this needs a key that both sides have. How do they get it, if they've never met? The way there needs huge primes, and so you first need a good way to find them: [DM82](/tracks/discrete-math/dm82-is-it-really-a-prime).
