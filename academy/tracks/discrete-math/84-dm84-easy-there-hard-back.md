---
title: "DM84: Easy there, hard back"
group: "Unit 6: The math behind encryption"
summary: Powers on a clock are quick to work out. To find the exponent again takes ages.
---
## What you'll learn

- what a discrete logarithm is
- why it's so much harder than an ordinary one
- a trick that turns 1,000,000 steps into 2,000

## The exponent, please

$`2^x = 1000`$ is no problem with ordinary numbers. The larger the exponent, the larger the power, so you can come closer and closer. The answer is about 9.97.

On a clock, that help is gone. Here are the powers of 2 modulo 29:

```graph
alt: One dot for each exponent from 1 to 28. Its height is the rest of 2 to this power for 29. The dots look scattered at random.
title: No pattern in sight
x: 0..29
y: 0..29
point (1, 2)
point (2, 4)
point (3, 8)
point (4, 16)
point (5, 3)
point (6, 6)
point (7, 12)
point (8, 24)
point (9, 19)
point (10, 9)
point (11, 18)
point (12, 7)
point (13, 14)
point (14, 28)
point (15, 27)
point (16, 25)
point (17, 21)
point (18, 13)
point (19, 26)
point (20, 23)
point (21, 17)
point (22, 5)
point (23, 10)
point (24, 20)
point (25, 11)
point (26, 22)
point (27, 15)
point (28, 1)
```

If you know that $`2^x \equiv 18 \pmod{29}`$, it doesn't help you that $`2^{10} \equiv 9`$ or $`2^{12} \equiv 7`$. No power tells you if you're close.

> [!NOTE]
> The **discrete logarithm** of $`h`$ to the base $`g`$ modulo $`p`$ is the smallest $`x \ge 0`$ with
>
> ```math
> g^x \equiv h \pmod p
> ```
>
> You write $`x = \log_g h`$, too.

Here, it's 11: $`2^{11} = 2048 = 70 \cdot 29 + 18`$ ✓.

If $`g`$ is a primitive root, every $`h`$ from 1 to $`p - 1`$ has a logarithm. If not, some have none. The powers of 3 modulo 11 are 1, 3, 9, 5 and 4, so $`3^x \equiv 2`$ has no solution.

## There and back

Say $`p`$ has 600 digits, and so does $`x`$.

- **There:** square and multiply ([DM77](/tracks/discrete-math/dm77-huge-powers-small-rests)) needs about 4,000 multiplications. That's milliseconds.
- **Back:** if you try one exponent after the other, you need up to $`10^{600}`$ steps. The universe has only about $`10^{80}`$ atoms.

A function that's easy to do and hard to undo is called a **one-way function**. It's the idea behind most of what follows.

## Big steps, small steps

You can do much better than trying all. *$`2^x \equiv 18 \pmod{29}`$:* there are 28 exponents. Take a number whose square is at least 28, so 6. Write $`x = 6i + j`$ with $`j`$ from 0 to 5. Then

```math
2^j \equiv 18 \cdot 2^{-6i}
```

**Small steps:** write down $`2^j`$ for $`j`$ from 0 to 5: 1, 2, 4, 8, 16, 3.

**Big steps:** $`2^6 \equiv 6`$, and its inverse is 5. So multiply 18 by 5 again and again: 18, then $`90 \equiv 3`$. That's in the list! It was $`i = 1`$, and 3 belongs to $`j = 5`$. So $`x = 6 \cdot 1 + 5 = 11`$ ✓.

> [!NOTE]
> **Baby-step giant-step** needs only about $`2 \cdot \sqrt{p}`$ steps instead of $`p`$. But it has to keep a list with $`\sqrt{p}`$ numbers.

For a million, that's 2,000 steps. For 600 digits, it's still a number with 300 digits. There are better methods for primes, so today people use $`p`$ with at least 2,048 bits, which is about 617 digits.

> [!PITFALL]
> **Nobody has proved** that it's hard. It's only that very many clever people have looked for a quick way for 50 years and haven't found one. And a large quantum computer could do it, as you'll see in [DM95](/tracks/discrete-math/dm95-prove-it-without-telling).

> [!PITFALL]
> If $`p - 1`$ has only small prime divisors, there's a shortcut: you find the exponent modulo each of them, and put it together with the Chinese remainder theorem. So people take primes with a very large prime divisor in $`p - 1`$, often $`p = 2q + 1`$.

> [!TIP]
> `dlog(2, 18, 29)` ([try it](/math#dlog%282%2C%2018%2C%2029%29)) tries one exponent after the other and shows the table.

## Practice

Find the smallest $`x \ge 0`$:

1. $`2^x \equiv 3 \pmod 5`$
2. $`3^x \equiv 6 \pmod 7`$
3. $`5^x \equiv 1 \pmod{23}`$
4. $`10^x \equiv 9 \pmod{11}`$, or is there none?
5. $`2^x \equiv 7 \pmod{11}`$

Think:

6. $`x = 4`$ solves $`g^x \equiv h \pmod{31}`$, and $`g`$ is a primitive root. What's the next solution?
7. How many small steps do you write down for a clock with 10,000 exponents?
8. $`\log_2 3 = 8`$ and $`\log_2 5 = 4`$ modulo 11. What's $`\log_2 4`$, if you use that $`3 \cdot 5 = 15 \equiv 4`$? Take the rest for 10.
9. Which prime divisors does $`p - 1`$ have for the "good" prime $`p = 23`$? Name the largest one.

:::solution Answers
1. $`3`$, because $`8 \equiv 3`$.
2. $`3`$, because $`27 = 3 \cdot 7 + 6`$.
3. $`0`$. After that, 22 would be the next one.
4. No. The powers of 10 are 1 and 10 only.
5. $`7`$, because $`128 = 11 \cdot 11 + 7`$.
6. $`34`$, because the powers repeat every 30 steps.
7. $`100`$, because $`100^2 = 10000`$.
8. $`2`$, because $`8 + 4 = 12 \equiv 2 \pmod{10}`$.
9. $`11`$, because $`22 = 2 \cdot 11`$.
:::

## Self-check

> [!CHECK]
> - Why can't you come closer and closer to the exponent on a clock?
> - What makes a function a one-way function?
> - How do big and small steps meet?

## Checkpoint

What's a lock good for that nobody can open? For something amazing: two people who've never met agree on a secret, and everybody may listen. On to [DM85](/tracks/discrete-math/dm85-a-secret-in-public).
