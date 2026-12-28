---
title: "DM17: Boxes in boxes"
group: "Unit 2: Sets, functions and relations"
summary: A subset takes some of the members, and there are more ways to do that than you'd think.
---
## What you'll learn

- what a subset is, and how it differs from a member
- how to prove that one set lies in another one
- how many subsets a set has

## A part of a set

$`A`$ is a **subset** of $`B`$ if every member of $`A`$ is also in $`B`$. You write $`A \subseteq B`$.

$`\{1, 3\} \subseteq \{1, 2, 3\}`$ is true. $`\{1, 5\} \subseteq \{1, 2, 3\}`$ is false, because 5 isn't in the second set. One member that's missing is enough to break it.

The number sets lie in each other like boxes:

- $`\mathbb{N} \subseteq \mathbb{Z}`$
- $`\mathbb{Z} \subseteq \mathbb{Q}`$
- $`\mathbb{Q} \subseteq \mathbb{R}`$

Each box holds the one before it and something new: negative numbers, then fractions, then numbers like $`\sqrt{2}`$.

## Two corner cases

**Every set is a subset of itself.** The definition doesn't ask for less. If you want to say "a part, but not all of it", then it's a **proper** subset: $`A \subset B`$.

**The empty set is a subset of every set.** Is every member of $`\varnothing`$ in $`B`$? To say no, you'd have to show a member of $`\varnothing`$ that's missing in $`B`$. There isn't one. You know this from [DM6](/tracks/discrete-math/dm06-for-all-there-is): a "for all" about nothing is true.

> [!PITFALL]
> $`\in`$ and $`\subseteq`$ aren't the same. $`2 \in \{1, 2\}`$ says that 2 lies in the bag. $`\{2\} \subseteq \{1, 2\}`$ says that everything in the small bag is in the big one, too. But $`2 \subseteq \{1, 2\}`$ makes no sense, because 2 isn't a bag.

## Prove it

Let $`A`$ be the multiples of 6 and $`B`$ the multiples of 3. Show that $`A \subseteq B`$.

"Every member of $`A`$ is in $`B`$" is a "for all" with an arrow in it: for all $`x`$, if $`x \in A`$, then $`x \in B`$. So it's a direct proof, as in [DM9](/tracks/discrete-math/dm09-show-it-directly).

> Let $`x`$ be a multiple of 6. Then $`x = 6k`$ with a whole number $`k`$. So $`x = 3 \cdot 2k`$, and $`2k`$ is a whole number. That makes $`x`$ a multiple of 3. ∎

To show that two sets are **equal**, do it in both directions: $`A \subseteq B`$ and $`B \subseteq A`$. It's "if and only if" again, in the language of sets.

## All subsets

Which subsets does $`\{1, 2, 3\}`$ have?

| Size | Subsets | How many |
|---|---|---|
| 0 | $`\varnothing`$ | 1 |
| 1 | $`\{1\}, \{2\}, \{3\}`$ | 3 |
| 2 | $`\{1, 2\}, \{1, 3\}, \{2, 3\}`$ | 3 |
| 3 | $`\{1, 2, 3\}`$ | 1 |

That's 8. The set of all of them is called the **power set**, $`\mathcal{P}(A)`$. Its members are sets themselves: boxes in a box.

Why 8? Walk along the members and decide for each one: in or out? Three members give $`2 \cdot 2 \cdot 2`$ ways to decide, and each way makes a different subset.

> [!NOTE]
> A set with $`n`$ members has $`2^n`$ subsets.
>
> ```math
> |\mathcal{P}(A)| = 2^{|A|}
> ```

It's the same count as the rows of a truth table, and that's no accident. "In or out" is "true or false".

This grows fast. A pizza place with 10 toppings has $`2^{10} = 1024`$ pizzas, if you count the one with nothing on it.

## Boxes in boxes in boxes

What's $`\mathcal{P}(\varnothing)`$? The empty set has one subset, itself. So the power set is $`\{\varnothing\}`$, with $`2^0 = 1`$ member. Take the power set again, and you get $`\{\varnothing, \{\varnothing\}\}`$, with two members.

You can go on forever, and you've started with nothing. This is how mathematicians build the numbers out of sets: 0 is $`\varnothing`$, 1 is $`\{\varnothing\}`$, and 2 is $`\{\varnothing, \{\varnothing\}\}`$.

> [!TIP]
> `powerset({1, 2, 3})` ([try it](/math#powerset%28%7B1%2C%202%2C%203%7D%29)) lists all subsets, and `subset({1, 5}, {1, 2, 3})` ([try it](/math#subset%28%7B1%2C%205%7D%2C%20%7B1%2C%202%2C%203%7D%29)) tells you which member is missing.

## Practice

True or false?

1. $`\{2, 4\} \subseteq \{1, 2, 3, 4\}`$
2. $`\{1\} \in \{1, 2\}`$
3. $`\varnothing \subseteq \{7\}`$
4. $`\{a, b\} \subseteq \{a, b\}`$

Count:

5. How many subsets does $`\{a, b, c, d, f\}`$ have?
6. How many **proper** subsets does a set with 6 members have?
7. A set has 128 subsets. How many members does it have?

And one more:

8. Write down $`\mathcal{P}(\{4, 9\})`$.
9. Let $`A`$ be the numbers of the form $`4k + 2`$, and $`B`$ the even numbers. Is $`A \subseteq B`$? Is $`B \subseteq A`$?

:::solution Answers
1. True.
2. False. The members are 1 and 2, and $`\{1\}`$ is a bag. It would be true with $`\subseteq`$.
3. True. The empty set is a subset of every set.
4. True. Every set is a subset of itself.
5. $`32`$, because $`2^5 = 32`$.
6. $`63`$. Of the 64 subsets, only the set itself isn't proper.
7. $`7`$, because $`2^7 = 128`$.
8. $`\{\varnothing, \{4\}, \{9\}, \{4, 9\}\}`$
9. Yes, because $`4k + 2 = 2(2k + 1)`$. But not the other way round: 4 is even, and it isn't of the form $`4k + 2`$.
:::

## Self-check

> [!CHECK]
> - What's the difference between $`\in`$ and $`\subseteq`$?
> - Why is the empty set a subset of every set?
> - Where does the 2 in $`2^n`$ come from?

## Checkpoint

You can take parts of one set. In [DM18](/tracks/discrete-math/dm18-both-either-only-one), two sets meet, and you'll combine them in four ways.
