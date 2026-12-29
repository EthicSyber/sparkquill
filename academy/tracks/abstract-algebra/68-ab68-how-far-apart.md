---
title: "AB68: How far apart?"
group: "Unit 5: Fields and codes"
summary: A message has a typo, and you still understand it. The trick is that real words are far apart. Now build it on purpose.
---
## What you'll learn

- how to measure the distance between two words
- how the smallest distance decides what can be repaired
- how many words a good code can have

## Say it three times

A wire flips a bit now and then. How does the other side notice? Send every bit three times: 0 becomes 000, and 1 becomes 111. If 010 arrives, somebody flipped a bit. And you can even repair it: 000 is closer than 111.

It works, but it costs a lot: three bits for one. Better codes need an idea of "closer".

> [!NOTE]
> The **Hamming distance** of two words of the same length is the number of places where they differ.

For example, $`10110`$ and $`11011`$ differ at the places 2, 3 and 5, so their distance is 3. It behaves like a real distance: a detour over a third word is never shorter.

## The smallest distance

A **code** is a set of words, all with the same length. Let $`d`$ be the smallest distance between two different words of the code.

> [!NOTE]
> A code with the smallest distance $`d`$
>
> - notices up to $`d - 1`$ flipped bits, and
> - repairs up to $`\frac{d - 1}{2}`$ of them, rounded down.

> **Why?** With at most $`d - 1`$ flips, you can't get from one word of the code to another one. So you see that something is wrong. Now let $`t`$ bits flip, with $`2t < d`$. The sent word is $`t`$ away. If another one were that close, too, the two would be at most $`2t`$ apart, and that's less than $`d`$. So the sent word is the only one that's so close. ∎

"Three times" has $`d = 3`$: it repairs 1. One check bit that makes the number of ones even has $`d = 2`$: it notices 1 and repairs none.

## Codes that are groups

It's hard to compare all pairs. But if the sum of two words is a word again, the code is a subgroup of $`Z_2 \times \dots \times Z_2`$. It's also called a **linear code**. Then the distance of $`u`$ and $`v`$ is the number of ones in $`u - v`$, and that's a word of the code, too.

> [!NOTE]
> In a linear code, the smallest distance is the smallest number of ones in a word that isn't 0.

So a linear code with $`k`$ free bits has $`2^k`$ words, and you look at each one only once. You write $`[n, k, d]`$ for the length, the free bits and the distance. "Three times" is $`[3, 1, 3]`$.

## There's only so much room

Draw a ball around each word: the word itself, and the $`n`$ words with one flipped bit. If the code repairs one mistake, the balls don't touch. So $`2^k(n + 1)`$ is at most $`2^n`$. For the length 7, that leaves room for $`\frac{128}{8} = 16`$ words. Is there a code that fills it completely? The next lesson has one.

> [!PITFALL]
> A code can't do both at the same time. With $`d = 3`$, you notice two flips or you repair one. If you repair, two flips lead you to the wrong word.

> [!TIP]
> `hamming([1, 0, 1, 1, 0], [1, 1, 0, 1, 1])` ([try it](/math#hamming%28%5B1%2C%200%2C%201%2C%201%2C%200%5D%2C%20%5B1%2C%201%2C%200%2C%201%2C%201%5D%29)) counts the places, and `code([[1, 0, 0, 1, 1], [0, 1, 1, 0, 1]], Z_2)` ([try it](/math#code%28%5B%5B1%2C%200%2C%200%2C%201%2C%201%5D%2C%20%5B0%2C%201%2C%201%2C%200%2C%201%5D%5D%2C%20Z_2%29)) gives the three numbers of a code.

## Practice

1. What's the distance of $`110100`$ and $`011110`$?
2. How many flipped bits does a code with $`d = 5`$ repair?
3. How many does it notice?
4. Which smallest distance do you need to repair 3 flipped bits?
5. Send every bit five times. How many flips in these five can you repair?

A code has the words $`000000`$, $`111000`$, $`000111`$ and $`111111`$.

6. What's its smallest distance?
7. How many free bits does it have?

And now:

8. A code has the length 15 and repairs one mistake. How many words can it have at most?
9. Can a code with the length 6 and 16 words repair one mistake?

:::solution Answers
1. $`3`$. They differ at the places 1, 3 and 5.
2. $`2`$. $`\frac{5 - 1}{2} = 2`$.
3. $`4`$. $`5 - 1 = 4`$.
4. $`7`$. $`2 \cdot 3 + 1 = 7`$.
5. $`2`$. The smallest distance is 5.
6. $`3`$. $`111000`$ has three ones.
7. $`2`$. $`4 = 2^2`$.
8. $`2048`$. $`\frac{2^{15}}{16} = 2^{11}`$.
9. No. $`16 \cdot 7 = 112`$, and there are only 64 words of the length 6.
:::

## Self-check

> [!CHECK]
> - What does $`d`$ say about noticing and repairing?
> - Why is it enough to count ones in a linear code?
> - Why can't a code have as many words as you like?
