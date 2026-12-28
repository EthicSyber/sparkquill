---
title: "DM88: Sign here"
group: "Unit 6: The math behind encryption"
summary: A signature that everybody can check and nobody can fake.
---
## What you'll learn

- how to sign a message with your private key
- what a hash function is, and what it's for
- how the lock sign in your browser works

## The keys, turned around

Take the keys from [DM86](/tracks/discrete-math/dm86-the-lock-anyone-can-close): $`n = 55`$, $`e = 3`$ is public, and $`d = 27`$ is yours alone. $`ed = de`$, so you may use them in the other order:

> [!NOTE]
> ```math
> \text{sign: } s = m^d \bmod n \qquad \text{check: } s^e \bmod n = m
> ```

You sign the number 12: $`s = 12^{27} \equiv 23 \pmod{55}`$. You send 12 and the signature 23. Anybody can check it: $`23^3 = 12167 = 221 \cdot 55 + 12`$ ✓. Only somebody with $`d`$ could have made that.

And if someone changes the 12 to a 13 on its way? $`23^3`$ still gives 12, not 13. The change is noticed.

So a signature tells you two things: **who** it's from, and that **nothing was changed**. It doesn't hide the message.

## A fingerprint of the message

A message is long, and $`m`$ has to be less than $`n`$. So you don't sign the message, but a short **fingerprint** of it.

> [!NOTE]
> A **hash function** $`h`$ makes a number of a fixed length out of any message. A good one can't be turned around:
>
> 1. From a hash, nobody can find a message that fits.
> 2. Nobody can find two messages with the same hash.

SHA-256 gives 256 bits, for one letter just as for a whole film. If you change one single letter, about half of the bits change.

There **are** messages with the same hash. By the pigeonhole principle, there have to be: endless messages, and "only" $`2^{256}`$ hashes. Only finding two of them is out of reach.

## The birthday strikes again

How long would you have to try? By the birthday paradox from [statistics](/tracks/statistics/st31-surprises), two of 23 people share a birthday with a chance of over a half, although there are 365 days. In general, with $`N`$ possible values, you need about $`\sqrt{N}`$ tries.

So a hash with 256 bits resists about $`2^{128}`$ tries. With 64 bits, it would only be $`2^{32}`$, about 4 billion. A laptop does that.

> [!PITFALL]
> For safety against pairs, only **half** of the bits count. That's why hashes are so long.

## Faking and how to stop it

Without a hash, there's a trick. Pick any $`s`$, for example 2, and work out $`2^3 = 8`$. Now you have a valid signature 2 for the message 8, without a key! The message is nonsense, but the check says yes. With a hash, you'd need a message whose hash is 8, and by the first rule, you won't find one.

## The lock in your browser

When you open a page with https:

1. The server sends a **certificate**: "This public key belongs to example.com", signed by an office that your browser knows.
2. Your browser checks the signature with the office's public key. It has a list of about 150 of them on board.
3. Both sides make a key as in [DM85](/tracks/discrete-math/dm85-a-secret-in-public), and the server signs its part. So nobody can sit in the middle.
4. From here on, a fast cipher locks everything with that key.

So in a tenth of a second, half of this unit has been at work.

> [!PITFALL]
> The lock sign says that you're really talking to the address above, and that nobody listens. It doesn't say that the people there are honest.

> [!TIP]
> `powmod(12, 27, 55)` ([try it](/math#powmod%2812%2C%2027%2C%2055%29)) signs the 12, and `powmod(23, 3, 55)` ([try it](/math#powmod%2823%2C%203%2C%2055%29)) checks it.

## Practice

Take $`n = 33`$, $`e = 3`$ and $`d = 7`$.

1. Sign the 2.
2. Sign the 5.
3. The message is 8, the signature 2. Is it valid?
4. The message is 7, the signature 4. Is it valid?

Think:

5. A hash has 20 bits. How many different hashes are there?
6. About how many tries do you need until two messages share a hash with 20 bits?
7. The hash "sum of the digits" is a bad one. What does it give for 4711?
8. Which key do you need to check a signature, the public or the private one of the signer? Is it the private one?
9. $`s_1`$ is valid for $`m_1`$, and $`s_2`$ for $`m_2`$. Is $`s_1 \cdot s_2`$ valid for $`m_1 \cdot m_2`$, if you sign without a hash?

:::solution Answers
1. $`29`$, because $`2^7 = 128 = 3 \cdot 33 + 29`$.
2. $`14`$, because $`5^7 = 78125 = 2367 \cdot 33 + 14`$.
3. Yes, because $`2^3 = 8`$.
4. No. $`4^3 = 64 \equiv 31`$.
5. $`1048576`$, because that's $`2^{20}`$.
6. $`1024`$, because $`\sqrt{2^{20}} = 2^{10}`$.
7. $`13`$, just as for 1174. It's easy to find two messages with the same sum.
8. No, the public one. So everybody can check.
9. Yes, because $`(s_1 s_2)^e = s_1^e \cdot s_2^e`$. One more reason for a hash.
:::

## Self-check

> [!CHECK]
> - What does a signature prove, and what doesn't it hide?
> - Which two things must be impossible with a good hash function?
> - Why do you need only about $`\sqrt{N}`$ tries for a pair?

## Checkpoint

Next, back to pure numbers for a moment. Half of the numbers on a prime clock have a square root, the other half don't, and a coin flip over the phone comes out of it: [DM89](/tracks/discrete-math/dm89-numbers-with-a-root).
