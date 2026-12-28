---
title: "LA46: A code that heals"
group: "Unit 3: Spaces and bases"
summary: A message loses one digit on its way, and a matrix finds out which one it was.
---
## What you'll learn

- how to calculate in a world with only 0 and 1
- how a nullspace becomes a code
- how to find and repair a wrong digit

## Noise on the line

Computers send zeros and ones. Sometimes one of them flips on its way: a scratch on a disc, a cosmic ray in a memory chip, a weak radio signal. How does the receiver notice? And how do they know **which** digit is wrong, without asking again?

You could send everything three times. But that's three times the work. In 1950, Richard Hamming found something better. He was annoyed that his computer kept stopping at every mistake over the weekend.

## A world with two numbers

Calculate only with 0 and 1, and take the remainder after dividing by 2:

| + | 0 | 1 |
|---|---|---|
| **0** | 0 | 1 |
| **1** | 1 | 0 |

So one and one give zero. That's the only new rule, and minus is the same as plus here. Everything else stays: vectors, matrices, elimination, rank, nullspace. Even the balance from [LA37](/tracks/linear-algebra/la37-nothing-disappears) holds.

## The matrix

Write the numbers 1 to 7 in binary, one in each column:

```math
H = \begin{bmatrix}0 & 0 & 0 & 1 & 1 & 1 & 1 \\ 0 & 1 & 1 & 0 & 0 & 1 & 1 \\ 1 & 0 & 1 & 0 & 1 & 0 & 1\end{bmatrix}
```

Column 6 is $`(1, 1, 0)`$, because 6 is 110 in binary.

> **A list of 7 digits is a code word if** $`H`$ **sends it to zero.** The code is the nullspace of $`H`$.

$`H`$ has the rank 3, so the nullspace has the dimension $`7 - 3 = 4`$. So 4 digits are free, and that's your message. The other 3 are for safety. There are $`2^4 = 16`$ code words.

## Send something

The digits at the places 3, 5, 6 and 7 are the message. The ones at the places 1, 2 and 4 follow from the three rows of $`H`$:

- place 4 makes the number of ones at the places 4, 5, 6, 7 even
- place 2 makes the number of ones at the places 2, 3, 6, 7 even
- place 1 makes the number of ones at the places 1, 3, 5, 7 even

*Send 1011.* So places 3, 5, 6 and 7 hold 1, 0, 1 and 1. Among 5, 6, 7, there are two ones, so place 4 gets a 0. Among 3, 6, 7, there are three, so place 2 gets a 1. Among 3, 5, 7, there are two, so place 1 gets a 0. The code word is **0110011**.

## Repair it

On its way, the digit at place 6 flips. What arrives is 0110001. The receiver multiplies by $`H`$, so they count the ones:

| Places | Ones | Remainder |
|---|---|---|
| 4, 5, 6, 7 | 1 | 1 |
| 2, 3, 6, 7 | 3 | 1 |
| 1, 3, 5, 7 | 2 | 0 |

The result is 110, and in binary that's **6**. The digit at place 6 is wrong! Flip it back, and the message is healed.

Is this magic? No, it's linear. What arrives is a code word $`\vec{c}`$ plus an error $`\vec{e}`$ with a single 1 in it:

```math
H(\vec{c} + \vec{e}) = H\vec{c} + H\vec{e} = \vec{0} + H\vec{e}
```

The code word disappears, since it's in the nullspace. What's left is $`H\vec{e}`$, and that's the column of $`H`$ at the place of the error. And column 6 is the number 6. The machine loses the message and keeps the mistake.

> [!NOTE]
> Codes like this one are in the memory of servers, in QR codes, on discs, and in the signals of space probes. They use larger matrices and can heal many mistakes at once.

> [!PITFALL]
> If **two** digits flip, this code repairs the wrong one. It's made for one mistake in seven digits.

## Practice

Calculate with 0 and 1 only.

1. What's $`(1, 0, 1, 1)`$ plus $`(1, 1, 0, 1)`$?
2. What do you get if you add a vector to itself?
3. Is 1110000 a code word?
4. Is 1111111 a code word?
5. The message is 1000. So place 3 is 1, and places 5, 6, 7 are 0. What's the code word?
6. The message is 0101. What's the code word?
7. 0010000 arrives. Which place is wrong?
8. 1110010 arrives. Which place is wrong?
9. The next larger code has 15 digits, and its matrix has 4 rows. How many digits are left for the message?

:::solution Answers
1. $`(0, 1, 1, 0)`$
2. The zero vector
3. Yes. The three counts are 0, 2 and 2.
4. Yes. Each count is 4.
5. 1110000
6. 0100101
7. $`3`$. The counts are 0, 1 and 1, and 011 is 3.
8. $`6`$. The counts are 1, 3 and 2, so 110. The code word was 1110000.
9. $`11`$
:::

## Self-check

> [!CHECK]
> - What does one plus one give in this world?
> - Why is the code a nullspace, and how large is it?
> - Why does the result say exactly which place is wrong?

## Checkpoint

One more use of the rank, and it saves space instead of mistakes: [LA47](/tracks/linear-algebra/la47-fewer-numbers-same-table).
