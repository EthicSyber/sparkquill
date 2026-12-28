---
title: "DM80: Shift the alphabet"
group: "Unit 6: The math behind encryption"
summary: The oldest secret writing is a small calculation with 26 letters, and it shows what makes a lock weak.
---
## What you'll learn

- how to lock and open a message with $`ax + b`$
- how many keys there are, and why that number matters
- how to break such a code without the key

## Letters are numbers

Write A as 0, B as 1, and so on up to Z, which is 25. After Z comes A again. So the alphabet is a clock with 26 places, and you can calculate on it as in [DM73](/tracks/discrete-math/dm73-around-the-clock).

Julius Caesar moved every letter 3 places on:

```math
f(x) = (x + 3) \bmod 26
```

M is 12 and becomes 15, that's P. The word MATH becomes PDWK. To open it, go 3 back.

> [!NOTE]
> Four words for this unit:
>
> - The readable text is the **plaintext**, the locked one the **ciphertext**.
> - The method is the **cipher**, and the number that only the two of you know is the **key**.

Good ciphers aren't secret, only the keys are. If everybody may study a method and still nobody breaks it, you can trust it. This is **Kerckhoffs's principle**, from 1883, and all of today's encryption follows it.

## Too few keys

A shift has 25 useful keys. An attacker tries all of them in a minute. So take a second number:

```math
f(x) = (ax + b) \bmod 26
```

With $`a = 5`$ and $`b = 8`$, F is 5 and becomes $`33 \bmod 26 = 7`$, that's H. FIRE becomes HWPC.

Which $`a`$ can you take? Two letters must never become the same one. So $`a`$ needs an inverse, and by [DM75](/tracks/discrete-math/dm75-divide-on-a-clock), it has to be coprime to 26. There are $`\varphi(26) = 12`$ of these. Together with 26 choices for $`b`$, that's $`12 \cdot 26 = 312`$ keys. One of them, $`a = 1`$ and $`b = 0`$, changes nothing.

## The way back

Solve $`y \equiv 5x + 8 \pmod{26}`$ for $`x`$. The inverse of 5 is 21, because $`5 \cdot 21 = 105 = 4 \cdot 26 + 1`$:

```math
x \equiv 21 \cdot (y - 8) \equiv 21y + 14 \pmod{26}
```

Check it with H, which is 7: $`21 \cdot 7 + 14 = 161 = 6 \cdot 26 + 5`$. And 5 is F ✓.

## Count the letters

312 keys are still few. But what about any table that swaps the 26 letters? That's $`26!`$ keys, a number with 27 digits. Nobody can try them all. And yet such a code is a puzzle for children. Look at this text:

```text
XPPE XP LE ESP ECPP
```

P comes up most, 6 times out of 15. In English, that's nearly always **E**. If the code is a shift, then E (4) became P (15), so the key is 11. Go 11 back: MEET ME AT THE TREE.

> [!NOTE]
> If a letter always becomes the same letter, the ciphertext still shows how often each one comes up. This is the attack by **frequency**. Al-Kindi wrote it down in Baghdad more than 1,100 years ago.

So a lock needs two things: too many keys to try, **and** a ciphertext that shows no pattern.

> [!PITFALL]
> Many keys alone don't make a cipher strong. $`26!`$ is far more than a computer can try, and the code still falls in ten minutes with a pencil.

> [!TIP]
> `affine(5, 8)` ([try it](/math#affine%285%2C%208%29)) shows the whole alphabet for $`5x + 8`$ and the rule that goes back.

## Practice

1. Which number does the letter K have?
2. Which number does Y (24) become with $`(x + 3) \bmod 26`$?
3. Which number does D (3) become with $`(7x + 2) \bmod 26`$?
4. What's the inverse of 3 modulo 26?
5. $`y \equiv 3x + 1`$, and $`y = 16`$. What's $`x`$?

Think:

6. Is $`a = 13`$ allowed in $`ax + b`$?
7. How many keys would $`ax + b`$ have for an alphabet with 29 letters? ($`a`$ can't be 0.)
8. You shift by 9, and then by 20. Which single shift does the same?
9. In a long English text that was shifted, the letter with the number 10 comes up most. What's the key, probably?

:::solution Answers
1. $`10`$
2. $`1`$, because $`27 \bmod 26 = 1`$. That's B.
3. $`23`$, because $`7 \cdot 3 + 2 = 23`$.
4. $`9`$, because $`27 \equiv 1`$.
5. $`5`$, because $`9 \cdot 15 = 135 = 5 \cdot 26 + 5`$.
6. No. 13 and 26 aren't coprime. A and C would both become the letter $`b`$.
7. $`812`$, because $`28 \cdot 29 = 812`$. 29 is prime, so every $`a`$ from 1 to 28 works.
8. $`3`$, because $`29 \equiv 3 \pmod{26}`$. Two shifts aren't safer than one.
9. $`6`$, because E is 4, and $`10 - 4 = 6`$.
:::

## Self-check

> [!CHECK]
> - Why must $`a`$ be coprime to 26?
> - Why can the method be public?
> - What does the attack by frequency look at?

## Checkpoint

There is a cipher that can't be broken at all, not by any computer, ever. It needs one line of math and a very long key: [DM81](/tracks/discrete-math/dm81-a-key-as-long-as-the-message).
