---
title: "AB69: Seven bits for four"
group: "Unit 5: Fields and codes"
summary: In 1950, Richard Hamming was tired of a computer that stopped at every mistake. His code doesn't only find the wrong bit, it reads out its number.
---
## What you'll learn

- how three checks can point at one of seven places
- how to add the check bits
- why this code wastes nothing

## Ask three questions

You've met this code as a matrix in [LA46](/tracks/linear-algebra/la46-a-code-that-heals). Now build it from nothing. You send 7 bits, and at most one flips. So there are 8 cases: place 1 to 7 is wrong, or none. Three yes-or-no questions have 8 answers. That fits! Write the places in binary:

| Check | Looks at the places | Their binary number has a one |
|---|---|---|
| 1 | 1, 3, 5, 7 | at the end |
| 2 | 2, 3, 6, 7 | in the middle |
| 4 | 4, 5, 6, 7 | in front |

Each check wants an **even** number of ones at its places. If one bit is wrong, the checks that look at it fail. Add the names of the failed checks, and you have the number of the wrong place.

## Send four bits

The places 1, 2 and 4 are in only one check each. So they become the check bits, and the places 3, 5, 6 and 7 are free for data. Send 1011:

- The data 1, 0, 1, 1 goes to the places 3, 5, 6 and 7.
- Check 1 sees 1, 0 and 1 at 3, 5 and 7. That's even, so place 1 is 0.
- Check 2 sees 1, 1 and 1 at 3, 6 and 7. That's odd, so place 2 is 1.
- Check 4 sees 0, 1 and 1 at 5, 6 and 7. That's even, so place 4 is 0.

You send $`0110011`$.

## Repair it

Now $`0110111`$ arrives. Check 1 sees 0, 1, 1 and 1: it fails. Check 2 sees 1, 1, 1 and 1: fine. Check 4 sees 0, 1, 1 and 1: it fails. $`1 + 4 = 5`$, so place 5 is wrong. Flip it, and it's $`0110011`$ again.

> [!NOTE]
> The **Hamming code** $`[7, 4, 3]`$ has 16 words, and it repairs any single flipped bit.

It's perfect: the 16 balls from the last lesson have 8 words each, and $`16 \cdot 8 = 128`$. Every word of 7 bits is in exactly one ball.

> **Why is the distance 3?** One flip makes some check fail. Two flips at different places fail the same checks only if both places are in the same checks, and then they're the same place. So a word of the code never becomes another one with one or two flips. Three can do it: 1, 2 and 3. ∎

With $`r`$ checks, you get $`2^r - 1`$ places, and $`2^r - 1 - r`$ of them are for data. The larger it is, the less you pay: with 7 checks, there are 120 free bits in 127. The memory of servers uses such codes, with one more bit that notices a second flip.

> [!PITFALL]
> If two bits flip, the checks point at a third place. You "repair" it and have three wrong bits.

> [!TIP]
> `checkbits([1, 0, 1, 1])` ([try it](/math#checkbits%28%5B1%2C%200%2C%201%2C%201%5D%29)) adds the checks, and `repairbits([0, 1, 1, 0, 1, 1, 1])` ([try it](/math#repairbits%28%5B0%2C%201%2C%201%2C%200%2C%201%2C%201%2C%201%5D%29)) finds the wrong place.

## Practice

Which place is wrong?

1. $`1110110`$
2. $`0000100`$
3. $`1111110`$

And now:

4. Which word do you send for the data $`0110`$? Write its seven digits.
5. Which data does $`1010101`$ hold, if no bit is wrong?
6. How many words does the code have?
7. With 4 checks, how many places are there in all?
8. How many of them are for data?
9. $`0000000`$ was sent, and the places 1 and 2 flip. Which place do the checks point at?

:::solution Answers
1. $`3`$. The ones are at 1, 2, 3, 5 and 6. The checks 1 and 2 fail.
2. $`5`$. The checks 1 and 4 fail.
3. $`7`$. All three checks fail.
4. $`1100110`$. The data goes to 3, 5, 6 and 7. Check 1 sees 0, 1, 0, check 2 sees 0, 1, 0, and check 4 sees 1, 1, 0.
5. $`1101`$. The places 3, 5, 6 and 7.
6. $`16`$. $`2^4 = 16`$.
7. $`15`$. $`2^4 - 1 = 15`$.
8. $`11`$. $`15 - 4 = 11`$.
9. $`3`$. $`1 + 2 = 3`$.
:::

## Self-check

> [!CHECK]
> - How do the checks point at the wrong place?
> - Which places are for data, and why?
> - What does it mean that this code is perfect?
