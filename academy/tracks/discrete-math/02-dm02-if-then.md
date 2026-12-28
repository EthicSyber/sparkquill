---
title: "DM2: If, then"
group: "Unit 1: Logic and proofs"
summary: An arrow is a promise, and there's only one way to break it.
---
## What you'll learn

- when "if $`p`$, then $`q`$" is true
- why it doesn't work backwards
- which version of it means the same

## A promise

"If it rains, I'll take you home by car." When did I break my promise?

- It rains, and I take you home. Fine.
- It rains, and I don't. **Broken.**
- It doesn't rain, and I take you home anyway. Nice of me, and nothing is broken.
- It doesn't rain, and you walk. Nothing is broken, either.

"If $`p`$, then $`q`$" is written $`p \to q`$. It's false in exactly one case.

| $`p`$ | $`q`$ | $`p \to q`$ |
|---|---|---|
| T | T | T |
| T | F | F |
| F | T | T |
| F | F | T |

The last two rows look strange at first. "If 2 is odd, then the moon is made of cheese" is true, because 2 isn't odd. The promise was never put to the test. Mathematicians say it's **vacuously** true.

It has to be like that. "If $`x > 5`$, then $`x > 2`$" is certainly right for every number, so it also has to be right for 3 (false, true) and for 1 (false, false).

```graph
alt: A number line. One ray starts at 5, and one above it starts at 2. A point P can be moved.
title: Whoever is past 5 is past 2
number line: 0..9
y: -1..2
ray (5, 0.4) (9, 0.4)
ray (2, 0.9) (9, 0.9)
text (6, 0.65) "x > 5"
text (3.5, 1.25) "x > 2"
drag P = (3, 0) step 1
show "x" = P_x
```

## Turned around, turned over

Take "If it's a dog, then it's an animal". You can build three more sentences from it:

| Name | Form | Sentence |
|---|---|---|
| statement | $`p \to q`$ | If it's a dog, then it's an animal. |
| converse | $`q \to p`$ | If it's an animal, then it's a dog. |
| inverse | $`\neg p \to \neg q`$ | If it's no dog, then it's no animal. |
| contrapositive | $`\neg q \to \neg p`$ | If it's no animal, then it's no dog. |

The converse is wrong, because there are cats. The contrapositive is right, and that's no accident:

| $`p`$ | $`q`$ | $`p \to q`$ | $`\neg q \to \neg p`$ | $`q \to p`$ |
|---|---|---|---|---|
| T | T | T | T | T |
| T | F | F | F | T |
| F | T | T | T | F |
| F | F | T | T | T |

The columns of the statement and of the contrapositive are the same, so **both say the same thing**. The converse is something else.

## Both ways

Sometimes both directions are true. "A number is even if and only if its last digit is even" makes two promises at once. It's written $`p \leftrightarrow q`$, and it's true when both sides agree.

| $`p`$ | $`q`$ | $`p \leftrightarrow q`$ |
|---|---|---|
| T | T | T |
| T | F | F |
| F | T | F |
| F | F | T |

## Many ways to say it

All of these mean $`p \to q`$:

- If $`p`$, then $`q`$.
- $`q`$ if $`p`$.
- $`p`$ only if $`q`$.
- $`p`$ is **sufficient** for $`q`$: it's enough.
- $`q`$ is **necessary** for $`p`$: it can't be missing.

Only "only if" sounds odd. "It's a dog only if it's an animal": without being an animal, it can't be a dog.

> [!PITFALL]
> $`p \to q`$ doesn't say that $`p`$ is the reason for $`q`$. It only says that the case "p, but not q" doesn't happen.

> [!TIP]
> Type `->` and `<->` for the arrows. `equiv(p -> q, not q -> not p)` ([try it](/math#equiv%28p%20-%3E%20q%2C%20not%20q%20-%3E%20not%20p%29)) puts both columns side by side.

## Practice

True or false?

1. If $`2 + 2 = 4`$, then $`3 > 5`$.
2. If $`2 + 2 = 5`$, then $`3 > 5`$.
3. For every number: if $`x > 3`$, then $`x > 1`$.
4. For every number: if $`x > 1`$, then $`x > 3`$.

Take "If a number ends in 0, then you can divide it by 5".

5. What's its converse?
6. Is the converse true?
7. What's its contrapositive?
8. Is the contrapositive true?

And at last:

9. In which case is "If you fail, I'll eat my hat" broken?

:::solution Answers
1. False. The first part is true, and the second one isn't.
2. True, because the first part is false.
3. True.
4. False. Take 2.
5. If you can divide a number by 5, then it ends in 0.
6. No. 15 is a counterexample.
7. If you can't divide a number by 5, then it doesn't end in 0.
8. Yes. It says the same as the sentence itself, and that one is true.
9. You fail, and I don't eat my hat.
:::

## Self-check

> [!CHECK]
> - In which row is an arrow false?
> - Which of the three relatives of $`p \to q`$ means the same?
> - What does "if and only if" promise?

## Checkpoint

Two different sentences had the same column. How do you find more of these pairs, and what are they good for? Go on with [DM3](/tracks/discrete-math/dm03-same-meaning-other-words).
