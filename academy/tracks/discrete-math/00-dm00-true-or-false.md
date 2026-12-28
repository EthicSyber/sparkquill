---
title: "DM0: True or false"
group: "Unit 1: Logic and proofs"
summary: Logic works with sentences that are either true or false, and nothing else.
---
## What you'll learn

- what counts as a statement in math
- why "x is larger than 3" isn't one yet
- how to say the opposite of a statement

## Sentences that can be wrong

Look at these four sentences:

- 7 is a prime number.
- 10 is a prime number.
- Is 7 a prime number?
- Please close the door.

The first one is true, and the second one is false. The other two are neither: you can't say "that's false" to a question or a request.

A sentence that is either true or false is called a **statement**. It never has to be true. "10 is a prime number" is a perfectly good statement that happens to be false.

You don't even need to know which of the two it is. "There is life on another planet" is a statement. It's true or it's false, and nobody has found out yet.

## Sentences with a gap

What about $`x > 3`$? It depends. For $`x = 5`$ it's true, and for $`x = 1`$ it's false. As long as nobody says what $`x`$ is, it's a sentence with a gap. Move the point and fill the gap:

```graph
alt: A number line with a point P that can be moved. The part to the right of 3 is marked, with a hollow end at 3.
title: Fill the gap
number line: -2..8
mark x > 3
drag P = (1, 0) step 1
show "x" = P_x
```

A sentence with a gap becomes a statement in two ways. You put in a number, or you say "for all" or "there is". "There is a number $`x`$ with $`x > 3`$" is true, whoever reads it. You'll see more of these two in [DM6](/tracks/discrete-math/dm06-for-all-there-is).

## The opposite

Take a statement $`p`$. Its **negation**, "not $`p`$", is true exactly when $`p`$ is false. It's written $`\neg p`$.

| $`p`$ | $`\neg p`$ |
|---|---|
| T | F |
| F | T |

T is short for true, and F for false. This is your first **truth table**: one row for each case.

The negation has to cover **everything** else. Careful with these:

| Statement | Not its negation | Its negation |
|---|---|---|
| $`x > 3`$ | $`x < 3`$ | $`x \le 3`$ |
| The cat is black. | The cat is white. | The cat isn't black. |
| All the lights are on. | All the lights are off. | At least one light is off. |

The cat could be gray. Then "black" and "white" are both false, so they can't be opposites in the sense of logic. Of a statement and its negation, one is always true and the other one is false.

> [!PITFALL]
> "This sentence is false" isn't a statement. If it were true, it would be false, and if it were false, it would be true. Logic keeps out of sentences that talk about themselves.

> [!TIP]
> `negate(x > 3)` ([try it](/math#negate%28x%20%3E%203%29)) turns a statement around. Type `not p` for $`\neg p`$.

## Practice

Is it a statement? If it is, say whether it's true or false.

1. $`2 + 2 = 5`$
2. Do you like math?
3. $`x + 1 = 7`$
4. There is a number $`x`$ with $`x + 1 = 7`$.

What's the negation?

5. $`x \ge 10`$
6. $`x = 4`$
7. The door is open.
8. All the students passed.

And one more:

9. $`p`$ is false. Is $`\neg(\neg p)`$ true or false?

:::solution Answers
1. A statement, and it's false.
2. No statement. It's a question.
3. No statement. It has a gap, because nobody says what $`x`$ is.
4. A statement, and it's true: take 6.
5. $`x < 10`$
6. $`x \ne 4`$
7. The door isn't open.
8. At least one student didn't pass.
9. False. $`\neg p`$ is true, and its opposite is false again.
:::

## Self-check

> [!CHECK]
> - Why can a false sentence be a statement?
> - What does $`x > 3`$ need before it's true or false?
> - Why is "white" not the negation of "black"?

## Checkpoint

One statement alone is a bit lonely. In [DM1](/tracks/discrete-math/dm01-and-or-not), you'll join two of them with small words.
