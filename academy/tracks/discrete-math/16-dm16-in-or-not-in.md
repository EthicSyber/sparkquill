---
title: "DM16: In or not in"
group: "Unit 2: Sets, functions and relations"
summary: A set is a collection where only one question matters: is it in there or not?
---
## What you'll learn

- how to write a set, and what doesn't count in it
- how to describe a set with a rule
- why there's a set with nothing in it

## A bag with one question

A **set** is a collection of things. The things in it are its **members**. You write them between curly brackets:

```math
A = \{2, 3, 5, 7\}
```

For each thing in the world, a set answers one question: is it in there? For 3, the answer is yes, and that's written $`3 \in A`$. For 4 it's no: $`4 \notin A`$. The sign $`\in`$ looks like an E for "element", which is another word for member.

That's all a set knows. It doesn't know an order, and it can't have a member twice. So these three are the **same** set:

- $`\{2, 3, 5\}`$
- $`\{5, 2, 3\}`$
- $`\{2, 2, 3, 5, 5\}`$

Two sets are **equal** when they have the same members. Think of a guest list: you're on it or you aren't. Your name can be on it twice by accident, but you're still one guest.

The number of members is the **size** of the set. It's written with bars: $`|\{2, 3, 5\}| = 3`$.

## Sets with a rule

You can't write down all the even numbers. So you say which rule the members follow:

```math
B = \{x \in \mathbb{Z} \mid x \text{ is even}\}
```

Read it as "all $`x`$ in the whole numbers **such that** $`x`$ is even". The bar means "such that". In front of it is where you look, and behind it is the test.

The rule is a sentence with a gap, like in [DM0](/tracks/discrete-math/dm00-true-or-false). The set collects everything that makes it true.

Some sets are needed so often that they have a letter of their own:

| Sign | Set | Members |
|---|---|---|
| $`\mathbb{N}`$ | natural numbers | 0, 1, 2, 3 and so on |
| $`\mathbb{Z}`$ | whole numbers | also −1, −2, −3 and so on |
| $`\mathbb{Q}`$ | rational numbers | all fractions |
| $`\mathbb{R}`$ | real numbers | everything on the number line |

> [!NOTE]
> Some books start $`\mathbb{N}`$ at 1. Here it starts at 0, as in most programming languages. If it matters, a good text says so.

## Turn a rule into a list

Write down all members of $`\{x \in \mathbb{N} \mid x^2 < 20\}`$.

Try the natural numbers one after another: $`0, 1, 4, 9, 16`$ are below 20, but $`25`$ isn't. So the set is $`\{0, 1, 2, 3, 4\}`$, and its size is 5.

The first part matters. With $`\mathbb{Z}`$ in place of $`\mathbb{N}`$, the numbers $`-1, -2, -3, -4`$ would be in there, too, and the size would be 9.

## Nothing at all

Which natural numbers have $`x + 5 = 2`$? None. The set of them still exists, but it's empty. It's called the **empty set** and written $`\varnothing`$ or $`\{\}`$. Its size is 0.

There's only one empty set. The set of square circles and the set of months with 40 days have the same members, namely none.

> [!PITFALL]
> $`\{\varnothing\}`$ isn't empty. It's a bag with an empty bag in it, so its size is 1. In the same way, $`5`$ and $`\{5\}`$ are different: a number, and a bag with a number in it.

> [!TIP]
> The math tools tidy up a set for you: `{5, 2, 2, 3}` ([try it](/math#%7B5%2C%202%2C%202%2C%203%7D)). With `size({5, 2, 2, 3})` ([try it](/math#size%28%7B5%2C%202%2C%202%2C%203%7D%29)) you get its size, and `sameset({1, 2}, {2, 1, 1})` ([try it](/math#sameset%28%7B1%2C%202%7D%2C%20%7B2%2C%201%2C%201%7D%29)) compares two sets.

## Practice

Write down all the members.

1. $`\{x \in \mathbb{N} \mid x < 4\}`$
2. $`\{x \in \mathbb{Z} \mid x^2 = 9\}`$
3. $`\{x \in \mathbb{N} \mid x \text{ divides } 12\}`$
4. $`\{x \in \mathbb{N} \mid 2x + 1 = 6\}`$

What's the size?

5. $`\{4, 4, 7, 7, 7\}`$
6. $`\{x \in \mathbb{Z} \mid -3 \le x \le 3\}`$
7. $`\{1, \{2, 3\}\}`$

True or false?

8. $`6 \in \{x \in \mathbb{Z} \mid x \text{ is a multiple of } 4\}`$
9. $`\{1, 2, 3\} = \{3, 1, 2\}`$

:::solution Answers
1. $`\{0, 1, 2, 3\}`$
2. $`\{-3, 3\}`$
3. $`\{1, 2, 3, 4, 6, 12\}`$
4. $`\varnothing`$, because $`x`$ would have to be 2.5.
5. $`2`$
6. $`7`$, because 0 counts, too.
7. $`2`$. One member is a number, and the other one is a set.
8. False. 6 divided by 4 leaves a rest.
9. True. The order doesn't count.
:::

## Self-check

> [!CHECK]
> - When are two sets equal?
> - What do the parts before and after the bar tell you?
> - Why does $`\{\varnothing\}`$ have one member?

## Checkpoint

A bag can lie in another bag. [DM17](/tracks/discrete-math/dm17-boxes-in-boxes) looks at sets inside of sets, and counts how many there can be.
