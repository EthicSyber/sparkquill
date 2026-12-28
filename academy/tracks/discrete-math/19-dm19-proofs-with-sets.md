---
title: "DM19: Proofs with sets"
group: "Unit 2: Sets, functions and relations"
summary: Follow one member around, and every rule of logic turns into a rule for sets.
---
## What you'll learn

- how to prove that two sets are equal
- De Morgan's rules for sets
- when a picture is enough, and when it isn't

## Draw it first

Is $`\overline{A \cup B}`$ the same as $`\overline{A} \cup \overline{B}`$? Fill both:

```graph
alt: Two overlapping circles A and B in a frame. Only the part outside of both circles is filled.
title: Not in the union
venn not (A or B)
```

```graph
alt: Two overlapping circles A and B in a frame. Everything is filled except the overlap of the two circles.
title: Not in A, or not in B
venn not A or not B
```

They're different. The second picture is everything but the overlap, so it's $`\overline{A \cap B}`$. You've just seen one of **De Morgan's rules**:

```math
\begin{aligned} \overline{A \cup B} &= \overline{A} \cap \overline{B} \\ \overline{A \cap B} &= \overline{A} \cup \overline{B} \end{aligned}
```

They're the same rules as in [DM3](/tracks/discrete-math/dm03-same-meaning-other-words): "not" goes in, and "and" swaps with "or".

## Follow one member

A picture is a good idea, but it isn't a full proof. Here's one for the first rule. Take any $`x`$ and ask when it's in the set:

> $`x \in \overline{A \cup B}`$
>
> means: not ($`x \in A`$ or $`x \in B`$),
>
> which means: $`x \notin A`$ and $`x \notin B`$,
>
> which means: $`x \in \overline{A} \cap \overline{B}`$. ∎

Each step works in both directions, so the two sets have the same members. In the middle, there's only logic. That's the whole trick:

> [!NOTE]
> Take any member $`x`$, translate the set signs into words, use a rule of logic, and translate back.

So every rule about "and" and "or" gives you a rule about sets for free:

| Name | Rule |
|---|---|
| Order | $`A \cap B = B \cap A`$ |
| Sharing out | $`A \cap (B \cup C) = (A \cap B) \cup (A \cap C)`$ |
| Sharing out | $`A \cup (B \cap C) = (A \cup B) \cap (A \cup C)`$ |
| Swallowing | $`A \cup (A \cap B) = A`$ |
| Minus is "and not" | $`A \setminus B = A \cap \overline{B}`$ |

## Calculate with sets

With these rules, you can shorten a set like a term in algebra. What's $`(A \setminus B) \cup (A \cap B)`$?

```math
\begin{aligned} & (A \cap \overline{B}) \cup (A \cap B) \\ ={} & A \cap (\overline{B} \cup B) \\ ={} & A \cap U \\ ={} & A \end{aligned}
```

The second line takes out $`A`$, and "in $`B`$ or not in $`B`$" is everything. In words: what's only in $`A`$, together with what's shared, is all of $`A`$.

## How to break a rule

Is $`A \setminus (B \setminus C) = (A \setminus B) \setminus C`$ always true? With numbers, $`5 - (3 - 1)`$ isn't $`(5 - 3) - 1`$, so you should be suspicious.

One counterexample is enough. Look at the pictures to find it: where are they different?

```graph
alt: Three overlapping circles A, B and C in a frame. All of A is filled except the part that is in B and not in C.
title: A without (B without C)
venn A and not (B and not C)
```

```graph
alt: Three overlapping circles A, B and C in a frame. Only the part of A that is outside of B and outside of C is filled.
title: (A without B) without C
venn (A and not B) and not C
```

A member of $`A`$ and $`C`$ makes the difference. So put one there: $`A = \{1\}`$, $`B = \varnothing`$, $`C = \{1\}`$. The left side is $`\{1\}`$, and the right side is $`\varnothing`$.

> [!PITFALL]
> $`A \cup B = A \cup C`$ doesn't give you $`B = C`$. You can't "take away $`A`$ on both sides". Try $`A = \{1, 2\}`$, $`B = \{1\}`$, $`C = \{2\}`$.

> [!TIP]
> Let logic check a rule for sets. Write `a` for "in $`A`$" and so on: `equiv(not (a or b), not a and not b)` ([try it](/math#equiv%28not%20%28a%20or%20b%29%2C%20not%20a%20and%20not%20b%29)). For two sets with numbers, there's `sameset({1, 2}, union({1}, {2}))` ([try it](/math#sameset%28%7B1%2C%202%7D%2C%20union%28%7B1%7D%2C%20%7B2%7D%29%29)).

## Practice

Write it shorter.

1. $`A \cap A`$
2. $`A \cup \overline{A}`$
3. $`A \cap (A \cup B)`$
4. $`\overline{\overline{A} \cap B}`$
5. $`(A \cup B) \setminus B`$

Is it always true? If not, give a counterexample.

6. $`A \setminus B = B \setminus A`$
7. $`(A \cup B) \setminus C = (A \setminus C) \cup (B \setminus C)`$
8. If $`A \subseteq B`$, then $`\overline{B} \subseteq \overline{A}`$.
9. $`A \cup (B \setminus A) = B`$

:::solution Answers
1. $`A`$
2. $`U`$, which is everything.
3. $`A`$
4. $`A \cup \overline{B}`$
5. $`A \setminus B`$
6. No. $`A = \{1\}`$ and $`B = \varnothing`$ give $`\{1\}`$ and $`\varnothing`$.
7. Yes. "($`a`$ or $`b`$) and not $`c`$" shares out like multiplication.
8. Yes. It's the contrapositive: if everything in $`A`$ is in $`B`$, then what's not in $`B`$ isn't in $`A`$ either.
9. No. $`A = \{1\}`$ and $`B = \varnothing`$ give $`\{1\}`$. It's $`A \cup B`$.
:::

## Self-check

> [!CHECK]
> - What does "take any member $`x`$" do in a proof?
> - Which rule of logic is behind $`\overline{A \cup B}`$?
> - How do you find a counterexample with a drawing?

## Checkpoint

You know what's in a union. [DM20](/tracks/discrete-math/dm20-dont-count-twice) asks how many, and there's a trap in it.
