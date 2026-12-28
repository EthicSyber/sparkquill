---
title: "DM95: Prove it without telling"
group: "Unit 6: The math behind encryption"
summary: Show that you know a secret and give nothing away, and what comes after today's locks.
---
## What you'll learn

- how to prove that you know something without showing it
- why quantum computers are a problem, and what helps
- how everything in this track fits together

## The cave

A cave has a path that splits, left and right. Deep inside, both sides meet at a door that opens only with a secret word. Ada says that she knows the word. Ben doesn't believe her, and she doesn't want to tell him.

So Ben waits outside. Ada goes in, left or right, as she likes. Then Ben calls: "Come out on the left!" If she knows the word, she always can. If she doesn't, she's on the right side only by luck, with a chance of $`\frac{1}{2}`$.

After 20 rounds without a mistake, the chance that she only had luck is $`\frac{1}{2^{20}}`$, less than one in a million. And Ben still doesn't know the word.

> [!NOTE]
> A **zero-knowledge proof** convinces you that something is true and tells you nothing else.

## With numbers

Ada's secret is $`x`$. Everybody knows $`p`$, $`g`$, the order $`q`$ of $`g`$, and $`h = g^x`$. By [DM84](/tracks/discrete-math/dm84-easy-there-hard-back), nobody gets $`x`$ from $`h`$. She wants to prove that she knows it.

Take $`p = 23`$ and $`g = 2`$, which has the order $`q = 11`$. Her secret is $`x = 7`$, so $`h = 2^7 = 128 \equiv 13`$.

1. Ada picks a random number, $`r = 5`$, and sends $`t = g^r = 32 \equiv 9`$.
2. Ben sends a random question, $`c = 3`$.
3. Ada answers $`s = r + c \cdot x = 5 + 21 = 26 \equiv 4 \pmod{11}`$.
4. Ben checks that $`g^s \equiv t \cdot h^c`$: on the left, $`2^4 = 16`$. On the right, $`9 \cdot 13^3 \equiv 9 \cdot 12 = 108 \equiv 16`$ ✓.

> *Why is it right?* $`g^s = g^{r + cx} = g^r \cdot (g^x)^c = t \cdot h^c`$. ∎

> *Why does it convince?* If Ada could answer two questions $`c`$ and $`c'`$ for the same $`t`$, then $`s - s' \equiv (c - c') \cdot x`$, and she could work out $`x`$ from it. So whoever can answer knows $`x`$.

> *Why does it tell nothing?* Ben could have made up the whole talk himself: first pick $`s`$ and $`c`$, and then work out the $`t`$ that fits. It would look the same. So he can't have learned anything from it.

It's **Schnorr's protocol** from 1989. If you let a hash function ask the question instead of Ben, it becomes a signature. Many programs sign like that.

> [!PITFALL]
> Never use the same $`r`$ twice! With two answers, everybody can work out $`x`$, as above. In 2010, that's how the signing key of a well-known game console came out: its "random" number was always the same.

## The quantum computer

In 1994, Peter Shor found a method for a computer that nobody could build: a quantum computer. It finds the **order** of a number quickly, by listening to all the powers at once, like to a chord. And with the order, you can split $`n`$, and find discrete logarithms, too. RSA, Diffie–Hellman and elliptic curves would all fall.

So far, these machines are much too small and make too many mistakes. But someone could record today's messages and open them later. So the world is changing its locks **now**. In 2024, the first new standards came out, and in the USA, RSA and elliptic curves are to be phased out by 2035.

The new locks use other hard questions, mostly this one: you know a matrix $`A`$ and a vector $`b \approx A \cdot x`$ with **small random mistakes** in it. Find $`x`$. Without the mistakes, it's the elimination from [linear algebra](/tracks/linear-algebra). With them, nobody knows a good way, not even for a quantum computer. The first one is called ML-KEM, and your browser may well use it today.

## Look back

You started this track with "and", "or" and "not". Look what became of it:

- **Logic** ([DM1](/tracks/discrete-math/dm01-and-or-not)) gave you proofs, and nothing in this unit would hold without them.
- **Sets and functions** ([DM16](/tracks/discrete-math/dm16-in-or-not-in)) said what "undo" means. A lock is a function whose inverse is hard to find.
- **Counting** ([DM32](/tracks/discrete-math/dm32-multiply-or-add)) tells you how many keys there are, and when two hashes meet.
- **Graphs** ([DM48](/tracks/discrete-math/dm48-dots-and-lines)) carry the messages from here to there.
- **Whole numbers** ([DM64](/tracks/discrete-math/dm64-nothing-left-over)) were useless for 2,000 years. The mathematician G. H. Hardy was proud of that in 1940. Today, they protect every message you send.

> [!TIP]
> `powmod(13, 3, 23)` ([try it](/math#powmod%2813%2C%203%2C%2023%29)) and `order(2, 23)` ([try it](/math#order%282%2C%2023%29)) check the numbers above.

## Practice

Take the numbers from above: $`p = 23`$, $`g = 2`$, $`q = 11`$, $`x = 7`$, $`h = 13`$.

1. Ada picks $`r = 3`$. What's $`t`$?
2. Ben asks $`c = 2`$. What's $`s`$, for $`r = 3`$?
3. What's $`t \cdot h^c`$ for this round, modulo 23?
4. For $`c = 0`$, what's $`s`$ if $`r = 9`$?

Think:

5. After how many rounds in the cave is a cheat's chance below $`\frac{1}{100}`$?
6. Ada uses the same $`r`$ for $`c = 1`$ and $`c = 2`$. Her answers are 4 and 9, modulo 11, with **another** secret. What's this secret?
7. Does Ben learn the word if he watches 1,000 rounds?
8. A cheat guesses that Ben asks $`c = 3`$, with 11 possible questions. In how many of 11 cases does the trick work?
9. Shor's method finds that 2 has the order 12 modulo 35. So $`2^6 = 64 \equiv 29`$. What's $`\gcd(29 - 1, 35)`$?

:::solution Answers
1. $`8`$, because $`2^3 = 8`$.
2. $`6`$, because $`3 + 14 = 17 \equiv 6 \pmod{11}`$.
3. $`18`$, because $`2^6 = 64 \equiv 18`$, and the check is right.
4. $`9`$, because $`9 + 0 \cdot 7 = 9`$. That question is useless, so $`c`$ has to be random.
5. $`7`$, because $`2^7 = 128`$.
6. $`5`$, because $`(2 - 1) \cdot x = 9 - 4 = 5`$.
7. No. He sees only that she comes out on the side he wanted.
8. $`1`$. With numbers of real size, it's 1 in $`2^{128}`$ or fewer.
9. $`7`$. And $`\gcd(30, 35) = 5`$. That's how the order splits 35.
:::

## Self-check

> [!CHECK]
> - Why does Ben believe Ada after 20 rounds?
> - Why must $`r`$ be new each time?
> - Which locks does a large quantum computer open, and which ones not?

## Checkpoint

That's the whole track, from "true or false" to the locks of the internet. Test yourself with the [math behind encryption deck](/decks/math-behind-encryption), and then with the quiz for all the lessons.

Do you want to see it at work? In the [Windows file forensics lab](/labs/windows-file-forensics), you check files by their hash. And the [Python projects](/tracks/python-projects) are a good start for your own Miller–Rabin test. For learning, that is. For real secrets, take a library.
