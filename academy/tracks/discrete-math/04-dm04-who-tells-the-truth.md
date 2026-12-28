---
title: "DM4: Who tells the truth?"
group: "Unit 1: Logic and proofs"
summary: A puzzle turns into statements, and the table finds the only case that fits.
---
## What you'll learn

- how to turn a puzzle into logic
- how to find the cases that fit
- how a computer solves a sudoku

## The island

On an island, there are two kinds of people. **Knights** always tell the truth, and **knaves** always lie. They all look the same.

You meet Ada and Ben. Ada says: "At least one of us is a knave." What are they?

Try both cases for Ada:

- If Ada is a knave, then "at least one of us is a knave" is true. But a knave can't say anything true. This case is out.
- So Ada is a knight, and the sentence is true. One of them is a knave, and it isn't Ada, so it's Ben.

Ada is a knight, and Ben is a knave.

## Turn it into a formula

Let $`a`$ be "Ada is a knight" and $`b`$ be "Ben is a knight". What does it mean that Ada says something?

If she's a knight, the sentence is true, and if she's a knave, it's false. So $`a`$ and the sentence always agree:

> **"Ada says S" means $`a \leftrightarrow S`$.**

Her sentence is $`\neg a \lor \neg b`$, so the puzzle is this statement:

```math
a \leftrightarrow (\neg a \lor \neg b)
```

Make a table and look for the rows with a T:

| $`a`$ | $`b`$ | $`\neg a \lor \neg b`$ | $`a \leftrightarrow (\neg a \lor \neg b)`$ |
|---|---|---|---|
| T | T | F | F |
| T | F | T | T |
| F | T | T | F |
| F | F | T | F |

There's only one, and it's the answer you found: Ada is a knight, and Ben isn't.

## More people

You meet Cleo and Dan. Cleo says: "Dan is a knave." Dan says: "We are both of the same kind." Both sentences have to fit at the same time, so join them with "and":

```math
(c \leftrightarrow \neg d) \land (d \leftrightarrow (c \leftrightarrow d))
```

| $`c`$ | $`d`$ | $`c \leftrightarrow \neg d`$ | $`d \leftrightarrow (c \leftrightarrow d)`$ |
|---|---|---|---|
| T | T | F | T |
| T | F | T | T |
| F | T | T | F |
| F | F | F | F |

Only the second row has two T. Cleo is a knight, and Dan is a knave.

A puzzle can also have several answers, or none. If someone says "I'm a knight", you learn nothing: $`a \leftrightarrow a`$ is always true. And nobody on this island can ever say "I'm a knave", because $`a \leftrightarrow \neg a`$ is never true.

## Satisfiable

A statement with at least one T in its column is **satisfiable**. That's the question behind many real problems. Is there a timetable without clashes? Can this train plan work? Does this puzzle have an answer?

For a sudoku, use a letter for each sentence such as "there's a 7 in row 2, column 5". That's $`9 \cdot 9 \cdot 9 = 729`$ letters. The rules are statements with "or" and "not". A table with $`2^{729}`$ rows would never be finished, but programs called **SAT solvers** skip nearly all of the cases. They find the answer in a blink.

Is there a method that is fast for **every** such statement? Nobody knows. It's the most famous open question of computer science, and there's a prize of a million dollars on it. It's called "P versus NP".

> [!PITFALL]
> "Ada says $`S`$" isn't $`a \to S`$. An arrow would allow a knave to say something true. You need both directions.

> [!TIP]
> `satisfy(a <-> not a or not b)` ([try it](/math#satisfy%28a%20%3C-%3E%20not%20a%20or%20not%20b%29)) lists the rows that fit. Several sentences are separated by commas: `satisfy(c <-> not d, d <-> (c <-> d))` ([try it](/math#satisfy%28c%20%3C-%3E%20not%20d%2C%20d%20%3C-%3E%20%28c%20%3C-%3E%20d%29%29)). Don't use the letters `e` and `i`, because they're numbers here.

## Practice

1. Ada says: "Ben is a knight." Ben says: "Ada is a knave." How many of the 4 cases fit?
2. Ada says: "We are both knaves." What is Ada?
3. And what is Ben then?
4. Ada says: "I'm a knave or Ben is a knight." What is Ada?
5. And what is Ben?
6. Ada says: "Ben and I are of different kinds." What is Ben?

And in general:

7. Is $`p \land (p \to q) \land \neg q`$ satisfiable?
8. In how many rows is $`p \leftrightarrow q`$ true?
9. How many letters does a sudoku with 4 rows, 4 columns and the numbers 1 to 4 need?

:::solution Answers
1. $`0`$. If Ada is a knight, so is Ben, but then Ada is a knave. If Ada is a knave, so is Ben, but then Ben tells the truth.
2. A knave. A knight can't say that.
3. A knight. The sentence is false, so not both are knaves.
4. A knight. A knave would tell the truth with "I'm a knave", and that can't be.
5. A knight. Ada's sentence is true, and Ada is no knave.
6. A knave. If Ada tells the truth, they're different, so Ben is a knave. If Ada lies, they're the same, so Ben is a knave, too.
7. No. If $`p`$ and the arrow are true, then $`q`$ is true.
8. $`2`$
9. $`64`$, from $`4 \cdot 4 \cdot 4`$.
:::

## Self-check

> [!CHECK]
> - How do you write "Ada says S" as a formula?
> - What does it mean if no row fits, or more than one?
> - Why doesn't anybody solve a sudoku with a truth table?

## Checkpoint

A machine can follow these rules without understanding them. In fact, every computer is built from "and", "or" and "not". See how in [DM5](/tracks/discrete-math/dm05-logic-in-wires).
