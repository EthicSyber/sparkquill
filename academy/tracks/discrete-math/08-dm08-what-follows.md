---
title: "DM8: What follows"
group: "Unit 1: Logic and proofs"
summary: In a valid argument, the conclusion can't be false while everything you started with is true.
---
## What you'll learn

- what makes an argument valid
- the four steps that nearly every proof uses
- two popular mistakes, and how to catch them

## An argument

- If the battery is empty, the phone is off.
- The phone is on.
- So the battery isn't empty.

The first two lines are the **premises**. The last one is the **conclusion**. Is it a good argument? Write it with letters:

```math
\begin{aligned} & p \to q \\ & \neg q \\ & \therefore \neg p \end{aligned}
```

The three dots mean "so". The argument is **valid** if there's no row in which all the premises are true and the conclusion is false.

| $`p`$ | $`q`$ | $`p \to q`$ | $`\neg q`$ | $`\neg p`$ |
|---|---|---|---|---|
| T | T | T | F | F |
| T | F | F | T | F |
| F | T | T | F | T |
| F | F | T | T | T |

Both premises are true only in the last row, and there the conclusion is true. So it's valid.

## Four good steps

These four are valid, and you'll use them all the time. They have old Latin names, but it's enough to know how they work.

| Name | You know | So |
|---|---|---|
| modus ponens | $`p \to q`$ and $`p`$ | $`q`$ |
| modus tollens | $`p \to q`$ and $`\neg q`$ | $`\neg p`$ |
| chain | $`p \to q`$ and $`q \to r`$ | $`p \to r`$ |
| only one is left | $`p \lor q`$ and $`\neg p`$ | $`q`$ |

The last one is what detectives do. It was the cook or the gardener. It wasn't the cook. So it was the gardener.

A proof is a long chain of such small steps. Each one is easy, and together they can lead very far.

## Two bad steps

- If it rains, the street is wet.
- The street is wet.
- So it rains.

That sounds fine, but somebody may have washed a car. The table has a row where both premises are true and the conclusion is false: $`p`$ is false and $`q`$ is true. The arrow was read backwards.

Its sister is just as wrong:

- If it rains, the street is wet.
- It doesn't rain.
- So the street isn't wet.

| Mistake | You know | You can't say |
|---|---|---|
| reading the arrow backwards | $`p \to q`$ and $`q`$ | $`p`$ |
| turning over both ends | $`p \to q`$ and $`\neg p`$ | $`\neg q`$ |

Keep an eye on these two in the news. "All spies have secrets. Ben has a secret. So Ben is a spy."

## Valid isn't the same as true

- All fish can fly.
- A shark is a fish.
- So a shark can fly.

This argument is **valid**. If the premises were true, the conclusion would be, too. But the first premise is nonsense. Logic only checks the steps. You have to check the start yourself. A valid argument with true premises is called **sound**, and only that gives you a true conclusion for sure.

A conclusion can also be true after a bad argument. "If it's a dog, it's an animal. A cat is an animal. So a cat isn't a dog." The conclusion is right, and the argument proves nothing.

> [!PITFALL]
> If the premises contradict each other, then **everything** follows from them. There's no row where all of them are true, so no row can be a counterexample. That's why a single contradiction ruins a whole theory.

> [!TIP]
> Put the premises in square brackets, and the conclusion after them: `follows([p -> q, not q], not p)` ([try it](/math#follows%28%5Bp%20-%3E%20q%2C%20not%20q%5D%2C%20not%20p%29)). If something doesn't follow, you see a counterexample: `follows([p -> q, q], p)` ([try it](/math#follows%28%5Bp%20-%3E%20q%2C%20q%5D%2C%20p%29)).

## Practice

Valid or not?

1. $`p \to q`$, and $`p`$. So $`q`$.
2. $`p \to q`$, and $`\neg p`$. So $`\neg q`$.
3. $`p \lor q`$, and $`\neg q`$. So $`p`$.
4. $`p \lor q`$, and $`p`$. So $`\neg q`$.
5. $`p \land q`$. So $`p`$.

What follows from all the premises?

6. If I sleep badly, I drink coffee. If I drink coffee, I'm happy. I slept badly.
7. If the key is in the lock, Dan is home. Dan isn't home.
8. The code is 17 or 71. It's a multiple of 17.

And one more:

9. An argument is valid, and its conclusion is false. What do you know about the premises?

:::solution Answers
1. Valid.
2. Not valid. $`q`$ can be true for another reason.
3. Valid.
4. Not valid. Both can be true.
5. Valid.
6. I'm happy, because the arrows make a chain.
7. The key isn't in the lock.
8. The code is 17, because 71 is no multiple of 17.
9. At least one of them is false.
:::

## Self-check

> [!CHECK]
> - What does a counterexample to an argument look like?
> - Why is "the street is wet, so it rains" a bad step?
> - What's missing in an argument that is valid, but not sound?

## Checkpoint

You have the tools. In [DM9](/tracks/discrete-math/dm09-show-it-directly), you'll write your first real proof.
