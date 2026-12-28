---
title: "DM18: Both, either, only one"
group: "Unit 2: Sets, functions and relations"
summary: Two sets can be joined, crossed and cut, and circles show what's left.
---
## What you'll learn

- the four ways to make a new set out of two
- how to read and draw a Venn diagram
- how each of them belongs to a word of logic

## Two overlapping circles

Let $`A = \{1, 2, 3, 4\}`$ and $`B = \{3, 4, 5\}`$. Draw each set as a circle. The members that are in both go where the circles overlap. A picture like this is a **Venn diagram**.

```graph
alt: Two overlapping circles A and B in a frame. 1 and 2 are only in A, 3 and 4 are in the overlap, 5 is only in B. The overlap is filled.
title: The intersection: in both
venn A and B
text (-1.7, 0) "1  2"
text (0, 0) "3  4"
text (1.7, 0) "5"
```

The filled part is the **intersection** $`A \cap B`$: everything that's in both. Here it's $`\{3, 4\}`$.

The **union** $`A \cup B`$ is everything that's in at least one of them: $`\{1, 2, 3, 4, 5\}`$. The 3 and the 4 are there once, because a set has no doubles.

```graph
alt: Two overlapping circles A and B in a frame. Both circles are filled completely.
title: The union: in at least one
venn A or B
```

The **difference** $`A \setminus B`$ is what's in $`A`$ but not in $`B`$: $`\{1, 2\}`$. Here the order matters, because $`B \setminus A = \{5\}`$.

```graph
alt: Two overlapping circles A and B in a frame. Only the part of A outside of B is filled.
title: The difference: only in A
venn A and not B
```

## Everything else

What's **not** in $`A`$? That only makes sense if you say what you're talking about. A pear isn't in $`A`$ either.

So fix a set $`U`$ with everything that can come up. Let $`U = \{1, 2, \dots, 8\}`$. Then the **complement** $`\overline{A}`$ is the rest of $`U`$: $`\{5, 6, 7, 8\}`$. In the picture, $`U`$ is the frame.

```graph
alt: Two overlapping circles A and B in a frame. Everything outside of A is filled, also the part of B that isn't in A.
title: The complement: not in A
venn not A of 2
```

## The words behind the signs

You've met all of this before, with other signs:

| Set | A member $`x`$ fits if | Logic |
|---|---|---|
| $`A \cap B`$ | $`x \in A`$ **and** $`x \in B`$ | $`\land`$ |
| $`A \cup B`$ | $`x \in A`$ **or** $`x \in B`$ | $`\lor`$ |
| $`\overline{A}`$ | **not** $`x \in A`$ | $`\neg`$ |
| $`A \setminus B`$ | $`x \in A`$ **and not** $`x \in B`$ | $`\land \neg`$ |

The signs even look alike: $`\cap`$ and $`\land`$ are both open at the bottom, $`\cup`$ and $`\lor`$ at the top.

"In exactly one of them" is the exclusive or from [DM1](/tracks/discrete-math/dm01-and-or-not). The set is called the **symmetric difference**, $`A \mathbin{\triangle} B`$. For our two sets, it's $`\{1, 2, 5\}`$.

Two sets with nothing in common are called **disjoint**. Then $`A \cap B = \varnothing`$, and the circles don't touch.

## Three circles

With three sets there are eight parts: seven inside the circles and one outside. Which part is $`(A \cap B) \setminus C`$?

```graph
alt: Three overlapping circles A, B and C in a frame. The part where A and B overlap is filled, except where C covers it.
title: In A and B, but not in C
venn (A and B) and not C
```

Brackets matter. $`A \cap (B \setminus C)`$ is the same part, but $`A \setminus (B \setminus C)`$ is a different one: you start with all of $`A`$ and cut out what's in $`B`$ and not in $`C`$.

> [!PITFALL]
> "Everyone who likes tea and coffee" can mean two things in everyday words. If you invite the tea drinkers **and** the coffee drinkers, you want the union. If you look for people who like tea **and** coffee, you want the intersection. Ask for one person at a time: which test does this person have to pass?

> [!TIP]
> The tools are called `union`, `intersect`, `difference`, `symdiff` and `complement`: `symdiff({1, 2, 3, 4}, {3, 4, 5})` ([try it](/math#symdiff%28%7B1%2C%202%2C%203%2C%204%7D%2C%20%7B3%2C%204%2C%205%7D%29)). All parts at once come from `regions({1, 2, 3, 4}, {3, 4, 5})` ([try it](/math#regions%28%7B1%2C%202%2C%203%2C%204%7D%2C%20%7B3%2C%204%2C%205%7D%29)).

## Practice

Let $`A = \{1, 3, 5, 7\}`$, $`B = \{3, 4, 5, 6\}`$ and $`U = \{1, 2, \dots, 8\}`$.

1. $`A \cap B`$
2. $`A \cup B`$
3. $`A \setminus B`$
4. $`B \setminus A`$
5. $`\overline{B}`$
6. $`A \mathbin{\triangle} B`$
7. $`\overline{A} \cap \overline{B}`$

Think about any set $`A`$:

8. What's $`A \cap \varnothing`$? What's $`A \cup \varnothing`$?
9. $`A \cup B = B`$. What does that tell you about $`A`$?

:::solution Answers
1. $`\{3, 5\}`$
2. $`\{1, 3, 4, 5, 6, 7\}`$
3. $`\{1, 7\}`$
4. $`\{4, 6\}`$
5. $`\{1, 2, 7, 8\}`$
6. $`\{1, 4, 6, 7\}`$
7. $`\{2, 8\}`$
8. $`\varnothing`$ and $`A`$.
9. $`A \subseteq B`$, because $`A`$ adds nothing new.
:::

## Self-check

> [!CHECK]
> - Which word of logic belongs to $`\cup`$?
> - Why does a complement need a set $`U`$?
> - How many parts does a drawing with three circles have?

## Checkpoint

If sets are logic in disguise, then the rules of logic must work for sets, too. [DM19](/tracks/discrete-math/dm19-proofs-with-sets) shows how to prove them.
