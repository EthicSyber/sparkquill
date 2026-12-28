---
title: "DM22: From here to there"
group: "Unit 2: Sets, functions and relations"
summary: A function is an arrow from each member of one set to exactly one member of another.
---
## What you'll learn

- what a function is when there's no formula
- the words domain, codomain and image
- how many functions there are between two sets

## Arrows

In algebra, a function was a machine: put in $`x`$, get out $`f(x)`$. That's right, but too small. A function doesn't need numbers, and it doesn't need a formula.

A **function** $`f: A \to B`$ gives each member of $`A`$ exactly one member of $`B`$. Here's one from three children to their favorite colors:

```graph
alt: Three dots 1, 2, 3 on the left and three dots r, g, b on the right. Arrows go from 1 to r, from 2 to b and from 3 to r.
grid: none
x: -1.2..5.2
y: -1.7..1.7
vector (0.18, 1) (3.82, 1)
vector (0.17, -0.04) (3.83, -0.96)
vector (0.16, -0.92) (3.84, 0.92)
point (0, 1.0) "1"
point (0, 0.0) "2"
point (0, -1.0) "3"
point (4, 1.0) "r"
point (4, 0.0) "g"
point (4, -1.0) "b"
```

- $`A = \{1, 2, 3\}`$, where the arrows start, is the **domain**.
- $`B = \{r, g, b\}`$, where they may end, is the **codomain**.
- $`\{r, b\}`$, where they really end, is the **image**.

No arrow ends at $`g`$. That's allowed, so the image can be smaller than the codomain. Two arrows end at $`r`$. That's allowed, too.

## What isn't allowed

There's one rule, and it's only about the left side:

> [!NOTE]
> From each member of $`A`$ comes **exactly one** arrow. Not zero, and not two.

```graph
alt: Three dots 1, 2, 3 on the left and three dots r, g, b on the right. Arrows go from 1 to r, from 3 to g and from 3 to b. No arrow starts at 2.
title: Not a function
grid: none
x: -1.2..5.2
y: -1.7..1.7
vector (0.18, 1) (3.82, 1)
vector (0.17, -0.96) (3.83, -0.04)
vector (0.18, -1) (3.82, -1)
point (0, 1.0) "1"
point (0, 0.0) "2"
point (0, -1.0) "3"
point (4, 1.0) "r"
point (4, 0.0) "g"
point (4, -1.0) "b"
```

This isn't a function, for two reasons. Nothing comes from 2, and two arrows come from 3. If you ask "what's $`f(3)`$?", there's no clear answer.

It's the vertical line test in new clothes. A curve is the graph of a function if each $`x`$ in the domain has exactly one $`y`$.

## A function is a set

You can write down the arrows as pairs: $`\{(1, r), (2, b), (3, r)\}`$. It's a subset of $`A \times B`$ in which each member of $`A`$ is the first part of exactly one pair. For a mathematician, this set **is** the function. A formula is only a short way to describe it.

So two functions are equal when they have the same arrows. On the set $`\{0, 1\}`$, the functions $`f(x) = x`$ and $`g(x) = x^2`$ are the same, even though they look different.

Functions without numbers are everywhere:

- Each person has exactly one day of birth.
- Each word has a length. It's a function from words to $`\mathbb{N}`$.
- Each file has a checksum, a short number that a program works out from it.

"The sibling of" isn't a function from people to people: some have none, and some have several.

## Rules with cases

The **floor** $`\lfloor x \rfloor`$ rounds down to the next whole number, and the **ceiling** $`\lceil x \rceil`$ rounds up. They go from $`\mathbb{R}`$ to $`\mathbb{Z}`$:

- $`\lfloor 3.7 \rfloor = 3`$ and $`\lceil 3.7 \rceil = 4`$
- $`\lfloor -1.5 \rfloor = -2`$, because down means to the left
- $`\lfloor 5 \rfloor = \lceil 5 \rceil = 5`$

You need them whenever something comes in whole pieces. For 50 guests at tables of 8, you need $`\lceil 50 : 8 \rceil = \lceil 6.25 \rceil = 7`$ tables.

## How many functions?

How many functions are there from $`\{1, 2, 3\}`$ to $`\{r, g, b, y\}`$? The 1 has 4 choices for its arrow, so has the 2, and so has the 3. That's $`4 \cdot 4 \cdot 4 = 64`$.

```math
\text{functions from } A \text{ to } B: \quad |B|^{|A|}
```

Check it with something you know. A subset of $`A`$ is a function from $`A`$ to {in, out}. So there have to be $`2^{|A|}`$ of them, just as in [DM17](/tracks/discrete-math/dm17-boxes-in-boxes).

> [!PITFALL]
> The exponent is the size of the **domain**, because you choose once for each start of an arrow. From 3 members to 4, it's $`4^3 = 64`$ and not $`3^4 = 81`$.

> [!TIP]
> Type the pairs, the domain and the codomain: `mapping({(1, r), (2, b), (3, r)}, {1, 2, 3}, {r, g, b})` ([try it](/math#mapping%28%7B%281%2C%20r%29%2C%20%282%2C%20b%29%2C%20%283%2C%20r%29%7D%2C%20%7B1%2C%202%2C%203%7D%2C%20%7Br%2C%20g%2C%20b%7D%29)). The next lesson explains the words in the answer.

## Practice

Is it a function from $`\{1, 2, 3\}`$ to $`\{a, b\}`$?

1. $`\{(1, a), (2, a), (3, a)\}`$
2. $`\{(1, a), (2, b)\}`$
3. $`\{(1, a), (2, b), (3, a), (1, b)\}`$

What's the image?

4. $`f: \{-2, -1, 0, 1, 2\} \to \mathbb{Z}`$ with $`f(x) = x^2`$
5. $`g: \mathbb{N} \to \mathbb{N}`$, where $`g(n)`$ is the last digit of $`n`$

Work it out:

6. $`\lfloor -0.2 \rfloor`$
7. How many functions are there from a set with 2 members to one with 5?
8. How many functions are there from a set with 5 members to one with 2?
9. A bus has 45 seats. How many buses do you need for 200 people?

:::solution Answers
1. Yes. All arrows may end at the same place.
2. No. The 3 has no arrow.
3. No. The 1 has two arrows.
4. $`\{0, 1, 4\}`$
5. $`\{0, 1, 2, \dots, 9\}`$
6. $`-1`$
7. $`25`$, because $`5^2 = 25`$.
8. $`32`$, because $`2^5 = 32`$.
9. $`5`$, because $`200 : 45`$ is about 4.4, and you have to round up.
:::

## Self-check

> [!CHECK]
> - What's the one rule for the arrows of a function?
> - How do codomain and image differ?
> - Why is it $`|B|^{|A|}`$ and not the other way round?

## Checkpoint

A function may hit something twice, or miss it. The best ones do neither. [DM23](/tracks/discrete-math/dm23-no-arrow-twice) gives them names.
