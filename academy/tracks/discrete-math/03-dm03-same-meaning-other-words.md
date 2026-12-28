---
title: "DM3: Same meaning, other words"
group: "Unit 1: Logic and proofs"
summary: Two statements with the same column in their truth tables can replace each other everywhere.
---
## What you'll learn

- when two statements are equivalent
- how "not" goes into a bracket
- how to calculate with statements

## Equal columns

Two statements are **equivalent** if they agree in every row of the table. The sign is $`\equiv`$. You know one pair already:

```math
p \to q \equiv \neg q \to \neg p
```

Here's a very useful one. It turns an arrow into an "or":

```math
p \to q \equiv \neg p \lor q
```

"If you park here, you need a ticket" says the same as "Don't park here, or have a ticket".

## Not both, not either

What's the opposite of "I have a dog and a cat"? It isn't "no dog and no cat". It's enough that one of them is missing.

| $`p`$ | $`q`$ | $`\neg(p \land q)`$ | $`\neg p \lor \neg q`$ | $`\neg p \land \neg q`$ |
|---|---|---|---|---|
| T | T | F | F | F |
| T | F | T | T | F |
| F | T | T | T | F |
| F | F | T | T | T |

These two rules are named after Augustus De Morgan:

```math
\neg(p \land q) \equiv \neg p \lor \neg q
```

```math
\neg(p \lor q) \equiv \neg p \land \neg q
```

When "not" goes into a bracket, it turns every part around, **and it swaps "and" with "or"**.

You use this all the time. The opposite of $`2 < x < 7`$, which means $`x > 2`$ and $`x < 7`$, is $`x \le 2`$ **or** $`x \ge 7`$:

```graph
alt: A number line. The part up to 2 and the part from 7 on are marked, both with filled ends.
title: Not between 2 and 7
number line: 0..9
mark x <= 2 or x >= 7
```

## The opposite of an arrow

What does it take to break a promise? The first part has to be true, and the second one false:

```math
\neg(p \to q) \equiv p \land \neg q
```

So the opposite of "if" is an "and", and **never another "if"**. The opposite of "If it rains, we stay home" is "It rains, and we don't stay home".

## Algebra with statements

Statements have rules of their own, and many look familiar:

| Rule | With "and" | With "or" |
|---|---|---|
| order doesn't count | $`p \land q \equiv q \land p`$ | $`p \lor q \equiv q \lor p`$ |
| multiply out | $`p \land (q \lor r) \equiv (p \land q) \lor (p \land r)`$ | $`p \lor (q \land r) \equiv (p \lor q) \land (p \lor r)`$ |
| twice is once | $`p \land p \equiv p`$ | $`p \lor p \equiv p`$ |
| swallow | $`p \land (p \lor q) \equiv p`$ | $`p \lor (p \land q) \equiv p`$ |

With them, you can simplify without a table:

```math
\neg(\neg p \land q) \land q \equiv (p \lor \neg q) \land q \equiv (p \land q) \lor (\neg q \land q) \equiv p \land q
```

In the last step, $`\neg q \land q`$ is never true, so it can go. Programmers do the same with their conditions. A short "if" has fewer places for mistakes.

> [!PITFALL]
> $`\neg(p \land q)`$ is **not** $`\neg p \land \neg q`$. Compare the last two columns of the table above: they differ in two rows.

> [!TIP]
> `negate(p and (q -> r))` ([try it](/math#negate%28p%20and%20%28q%20-%3E%20r%29%29)) moves "not" inside, one step at a time. `minimize(not (not p and q) and q)` ([try it](/math#minimize%28not%20%28not%20p%20and%20q%29%20and%20q%29)) finds the shortest form.

## Practice

Write it without a "not" in front of a bracket.

1. $`\neg(p \lor \neg q)`$
2. $`\neg(\neg p \land \neg q)`$
3. $`\neg(p \to \neg q)`$

Say the opposite.

4. $`x > 0`$ and $`y > 0`$
5. $`x < 1`$ or $`x > 6`$
6. If the light is green, the cars go.

Simplify.

7. $`p \land (p \lor r)`$
8. $`(p \land q) \lor (p \land \neg q)`$
9. $`\neg p \to q`$, as an "or"

:::solution Answers
1. $`\neg p \land q`$
2. $`p \lor q`$
3. $`p \land q`$
4. $`x \le 0`$ or $`y \le 0`$
5. $`x \ge 1`$ and $`x \le 6`$, so $`1 \le x \le 6`$.
6. The light is green, and the cars don't go.
7. $`p`$
8. $`p`$, because $`q`$ doesn't matter.
9. $`p \lor q`$
:::

## Self-check

> [!CHECK]
> - What happens to "and" when "not" goes into the bracket?
> - What's the opposite of "if p, then q"?
> - How can you be sure that two statements are equivalent?

## Checkpoint

Now you can calculate with truth. Time for a puzzle: on an island, some people always lie. [DM4](/tracks/discrete-math/dm04-who-tells-the-truth)
