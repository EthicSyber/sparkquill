---
title: "DM6: For all, there is"
group: "Unit 1: Logic and proofs"
summary: Two words turn a sentence with a gap into a statement about all numbers at once.
---
## What you'll learn

- how to read $`\forall`$ and $`\exists`$
- how one example can decide a question
- when an example isn't enough

## Fill the gap for everybody

$`x^2 \ge 0`$ has a gap, so it's neither true nor false. But you can say how the gap is to be filled:

- **For all** real numbers $`x`$: $`x^2 \ge 0`$. That's true.
- **There is** a real number $`x`$ with $`x^2 = 2`$. That's true, too.

There are signs for these words, an A and an E turned around:

```math
\forall x \in \mathbb{R}: x^2 \ge 0
```

```math
\exists x \in \mathbb{R}: x^2 = 2
```

$`\in`$ means "is one of". The letter after it says where $`x`$ comes from:

| Sign | Numbers |
|---|---|
| $`\mathbb{N}`$ | 0, 1, 2, 3 and so on. Some books start at 1 |
| $`\mathbb{Z}`$ | the whole numbers, the negative ones too |
| $`\mathbb{Q}`$ | the fractions |
| $`\mathbb{R}`$ | all numbers on the number line |

It matters where you look. "There is an $`x`$ with $`x^2 = 2`$" is true in $`\mathbb{R}`$, but false in $`\mathbb{Q}`$, as you'll prove in [DM11](/tracks/discrete-math/dm11-suppose-its-false).

## One is enough

To show that "**there is**" is true, find one. $`n^2 = 2n + 15`$ for some whole number? Yes: 5. You don't have to say how you found it.

To show that "**for all**" is false, also find one: a **counterexample**. "All odd numbers are prime" falls to a single 9.

| | to show that it's true | to show that it's false |
|---|---|---|
| $`\forall x`$ | a proof for every $`x`$ | one counterexample |
| $`\exists x`$ | one example | a proof for every $`x`$ |

## Many are not enough

Look at $`n^2 + n + 41`$. For $`n = 0, 1, 2, 3`$ you get 41, 43, 47, 53, and all of them are prime. Is it always a prime number?

It goes well for 40 numbers in a row. Then comes $`n = 40`$:

```math
40^2 + 40 + 41 = 1681 = 41 \cdot 41
```

Forty examples said yes, and the statement is still false. And that's nothing: there are statements that are right for the first billion numbers and fail later. So examples can never prove a "for all" about infinitely many numbers. You need a proof, and the second half of this unit is about how to find one.

```graph
alt: A line with one dot for each number n from 0 on. The parabola n^2 + n + 41 rises through them, and a point on it can be moved with a slider.
title: The numbers n^2 + n + 41
x: 0..45
y: 0..2200
xstep: 5
ystep: 200
slider n = 7 (0..44 step 1)
y = x^2 + x + 41
point (n, n^2 + n + 41)
show "value" = n^2 + n + 41
show "rest after dividing by 41" = n^2 + n + 41 - 41*floor((n^2 + n + 41)/41)
```

Move $`n`$ to 40, 41 and 44, and look at the rest. For 40 and 41 it's 0. For 44 it isn't, but the value 2021 is $`43 \cdot 47`$.

## "For all" with an "if"

"All prime numbers above 2 are odd" has an arrow inside:

```math
\forall n \in \mathbb{N}: (n \text{ is prime} \land n > 2) \to n \text{ is odd}
```

Now you see why an arrow has to be true if its first part is false. The sentence talks about all numbers, but 8 isn't prime, so it has nothing to say about 8. It mustn't count as a counterexample.

And if there's nothing to look at? "All my elephants are pink" is true if I have no elephants. Nobody can show me one that isn't pink.

> [!PITFALL]
> "For all" goes with an arrow, and "there is" goes with "and". "There is a bird that can't fly" is $`\exists x: x \text{ is a bird} \land x \text{ can't fly}`$. With an arrow, any stone would be an example.

> [!TIP]
> `forall(isprime(n^2 + n + 41), n, 0, 50)` ([try it](/math#forall%28isprime%28n%5E2%20%2B%20n%20%2B%2041%29%2C%20n%2C%200%2C%2050%29)) tries every number from 0 to 50, and `exists(n^2 = 2n + 15, n, 0, 10)` ([try it](/math#exists%28n%5E2%20%3D%202n%20%2B%2015%2C%20n%2C%200%2C%2010%29)) looks for one. That finds counterexamples. It's no proof.

## Practice

True or false? $`x`$ is any real number.

1. $`\forall x: x^2 > 0`$
2. $`\exists x: x^2 = x`$
3. $`\exists x: x^2 = -1`$
4. $`\forall x: x + 1 > x`$

Find a counterexample.

5. All multiples of 3 are odd.
6. For all numbers, $`(a + b)^2 = a^2 + b^2`$.
7. For all whole numbers $`n`$, $`2^n > n^2`$.

And in general:

8. Somebody checked a statement about all whole numbers up to a million. Is it proved?
9. "All even prime numbers above 10 end in 7." Is that true?

:::solution Answers
1. False. For 0, the square isn't larger than 0.
2. True. 0 and 1 are examples.
3. False. No square is negative.
4. True.
5. $`6`$, for example.
6. $`a = 1`$ and $`b = 1`$: 4 isn't 2.
7. $`2`$, because $`4 = 4`$. For 3, it's $`8 < 9`$, and 4 doesn't work, either.
8. No. The next number could be a counterexample.
9. Yes. There are no such numbers, so there's no counterexample.
:::

## Self-check

> [!CHECK]
> - What does one example prove, and what doesn't it?
> - How do you show that "there is" is false?
> - Why does "for all" go with an arrow?

## Checkpoint

What's the opposite of "for all"? And does the order matter if there are two of these words? Go on with [DM7](/tracks/discrete-math/dm07-turn-it-around).
