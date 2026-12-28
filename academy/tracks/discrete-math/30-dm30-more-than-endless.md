---
title: "DM30: More than endless"
group: "Unit 2: Sets, functions and relations"
summary: No list can hold all the real numbers, and one changed digit in each row proves it.
---
## What you'll learn

- Cantor's diagonal proof
- why some endless sets are larger than others
- why there's no largest size

## A list that claims too much

Somebody hands you a list and says: "Here are **all** the numbers between 0 and 1." The list is endless, and each number has endlessly many digits. It starts like this:

| Place | Number |
|---|---|
| 0 | 0.**5**1034… |
| 1 | 0.3**3**333… |
| 2 | 0.14**1**59… |
| 3 | 0.750**0**0… |
| 4 | 0.9182**7**… |

You don't know the rest. But you can still show that a number is missing, whatever the list looks like.

Look at the bold digits on the diagonal: 5, 3, 1, 0, 7. Now build a new number with this rule: if the digit is a 4, write 5. If it's anything else, write 4.

```math
0.44444\dots
```

Is it on the list?

- It isn't at place 0, because the first digit is different.
- It isn't at place 1, because the second digit is different.
- It isn't at place $`n`$, because digit $`n + 1`$ is different.

So it's nowhere. The list wasn't complete.

"Then I'll add it", says the owner. Go ahead. That's a new list, and it has a diagonal of its own.

## What this proves

> [!NOTE]
> There's no list of all the real numbers. $`\mathbb{R}`$ is **uncountable**.

It's a proof by contradiction, as in [DM11](/tracks/discrete-math/dm11-suppose-its-false):

> Suppose there were a list of all the numbers between 0 and 1. Change each digit on the diagonal. The new number lies between 0 and 1, and it differs from each number on the list in at least one digit. So it isn't on the list. But the list had all of them. ∎

Before Georg Cantor, people thought that endless is endless. He showed in 1874 that it isn't, and in 1891 he found this short proof. Since then, we know at least two sizes: $`\mathbb{N}`$ and $`\mathbb{R}`$. The second one is truly larger.

> [!NOTE]
> Why 4 and 5, and not 0 and 9? Because $`0.4999\dots`$ and $`0.5000\dots`$ are the same number. If you stay away from 0 and 9, two different rows of digits are always two different numbers.

## What's in the gap?

$`\mathbb{Q}`$ is countable, and $`\mathbb{R}`$ isn't. So most real numbers aren't fractions. In [DM11](/tracks/discrete-math/dm11-suppose-its-false), it was hard work to find a single one, $`\sqrt{2}`$. Now you know that they're the normal case, and the fractions are the rare exception.

It goes further. There are only countably many computer programs, because a program is a text. So there are real numbers that **no** program can ever work out, digit by digit. Almost all of them are like that.

## Bigger and bigger

Is there something larger than $`\mathbb{R}`$? Yes. Take any set $`A`$ and its power set. For finite sets, you know that $`2^n > n`$. Cantor showed that it's true for **all** sets:

```math
|\mathcal{P}(A)| > |A|
```

The proof is the diagonal again, only without digits:

> Suppose there were a surjective function $`f: A \to \mathcal{P}(A)`$. It gives each member $`a`$ a subset $`f(a)`$. Now ask each member: are you in your own subset? Collect all those who say **no**:
>
> $`D = \{a \in A \mid a \notin f(a)\}`$
>
> $`D`$ is a subset of $`A`$, so there must be some $`d`$ with $`f(d) = D`$. Is $`d`$ in $`D`$?
>
> If yes, then by the rule for $`D`$, it isn't in $`f(d) = D`$. If no, then it fits the rule, so it's in $`D`$. Both are impossible. So there's no such function. ∎

Try it with a small one. Let $`A = \{1, 2, 3\}`$:

| $`a`$ | $`f(a)`$ | Is $`a`$ in $`f(a)`$? |
|---|---|---|
| 1 | $`\{1, 2\}`$ | yes |
| 2 | $`\{3\}`$ | no |
| 3 | $`\varnothing`$ | no |

$`D = \{2, 3\}`$, and this set doesn't come up in the middle column. It never will, whatever you write there.

So $`\mathcal{P}(\mathbb{N})`$ is larger than $`\mathbb{N}`$, and $`\mathcal{P}(\mathcal{P}(\mathbb{N}))`$ is larger again. There's no largest size. Endlessness has endlessly many floors.

> [!PITFALL]
> "Uncountable" doesn't mean "endless". $`\mathbb{N}`$ is endless and countable. Uncountable means that not even an endless list is enough.

## Practice

A list starts with 0.**2**718, 0.1**4**14, 0.57**7**2 and 0.693**1**. Use the rule with 4 and 5.

1. What are the first four digits of the new number?
2. Why can't it be the third number on the list?

Is the set countable or uncountable?

3. $`\mathbb{Q}`$
4. The real numbers between 0 and 0.001
5. All the endless rows of 0 and 1
6. The real numbers that aren't fractions

Work with $`D`$:

7. $`A = \{1, 2, 3\}`$ with $`f(1) = \{2\}`$, $`f(2) = \{1, 2\}`$ and $`f(3) = \{1, 2, 3\}`$. What's $`D`$?
8. $`f(a) = \{a\}`$ for each $`a`$. What's $`D`$?

And one more:

9. Somebody uses the diagonal on a list of all the **fractions** between 0 and 1. Does it prove that $`\mathbb{Q}`$ is uncountable?

:::solution Answers
1. $`4, 5, 4, 4`$, because the diagonal is 2, 4, 7, 1.
2. The third digits are different: 4 and 7.
3. Countable, as in [DM29](/tracks/discrete-math/dm29-a-hotel-with-no-end).
4. Uncountable. Stretch it by 1000, and you've got all the numbers between 0 and 1.
5. Uncountable. Swap each 0 and 1 on the diagonal.
6. Uncountable. If they were countable, $`\mathbb{R}`$ would be made of two countable sets.
7. $`\{1\}`$. Only 1 isn't in its own subset.
8. $`\varnothing`$. Each member is in its own subset.
9. No. The new number just isn't a fraction, because its digits never settle into a pattern that repeats. The list is still complete.
:::

## Self-check

> [!CHECK]
> - Why does the new number differ from **each** number on the list?
> - Why doesn't it help to add the new number to the list?
> - What does $`D`$ have to do with a diagonal?

## Checkpoint

The set of those who say "no" about themselves is dangerous. In 1901, it blew a hole into mathematics. [DM31](/tracks/discrete-math/dm31-the-barbers-problem) tells the story, and how it was repaired.
