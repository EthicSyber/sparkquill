---
title: "DM21: In this order"
group: "Unit 2: Sets, functions and relations"
summary: A pair remembers who came first, and all pairs of two sets make a grid.
---
## What you'll learn

- how a pair differs from a set with two members
- what the product of two sets is, and how large it is
- where you've been using it all along

## Pairs

$`\{3, 5\}`$ and $`\{5, 3\}`$ are the same set. But the points $`(3, 5)`$ and $`(5, 3)`$ are at different places. A **pair** $`(a, b)`$ has a first and a second part, and the order counts.

```math
(a, b) = (c, d)
```

is only true if $`a = c`$ **and** $`b = d`$. The two parts may be the same: $`(4, 4)`$ is a fine pair, while $`\{4, 4\}`$ is just $`\{4\}`$.

With three parts, it's a **triple**, such as a date: (2027, 3, 14).

## Everything with everything

A café has two sizes, $`S = \{s, l\}`$, and three drinks, $`D = \{t, c, w\}`$. What can you order?

| | t | c | w |
|---|---|---|---|
| **s** | (s, t) | (s, c) | (s, w) |
| **l** | (l, t) | (l, c) | (l, w) |

The set of all pairs with the first part from $`S`$ and the second part from $`D`$ is called the **product** $`S \times D`$, or in full: the Cartesian product.

```math
A \times B = \{(a, b) \mid a \in A \text{ and } b \in B\}
```

> [!NOTE]
> The pairs fill a rectangle, so their number is a product, too:
>
> ```math
> |A \times B| = |A| \cdot |B|
> ```

That's where the name and the sign come from. With three sets, you multiply three sizes. A lock with four wheels from 0 to 9 has $`10^4 = 10000`$ settings.

## You know this already

The plane where you draw graphs is $`\mathbb{R} \times \mathbb{R}`$, written $`\mathbb{R}^2`$. Each point is a pair of real numbers. The dots in this picture are $`\{1, 2, 3\} \times \{1, 2\}`$:

```graph
alt: Six dots in a grid: three columns at 1, 2 and 3, and two rows at 1 and 2.
x: 0..4
y: 0..3
scatter (1, 1) (2, 1) (3, 1) (1, 2) (2, 2) (3, 2)
```

If you swap the sets, the picture is mirrored: $`\{1, 2\} \times \{1, 2, 3\}`$ has two columns and three rows. So $`A \times B`$ and $`B \times A`$ are usually different sets, but they have the same size.

A table in a database is a set of rows, and each row is a longer pair: name, date, price. Two `for` loops, one inside the other, walk through a product:

```python
sizes = ["small", "large"]
drinks = ["tea", "coffee", "water"]
for size in sizes:
    for drink in drinks:
        print(size, drink)
```

## Empty rows

What's $`A \times \varnothing`$? You'd need a second part from the empty set, and there isn't any. So it's empty. That fits the rule, because $`|A| \cdot 0 = 0`$.

> [!PITFALL]
> $`(A \times B) \cup (C \times D)`$ isn't $`(A \cup C) \times (B \cup D)`$. Two rectangles together rarely make one big rectangle. With $`A = B = \{1\}`$ and $`C = D = \{2\}`$, the left side has 2 pairs and the right side 4.

> [!TIP]
> `pairs({s, l}, {t, c, w})` ([try it](/math#pairs%28%7Bs%2C%20l%7D%2C%20%7Bt%2C%20c%2C%20w%7D%29)) writes down all the pairs.

## Practice

1. Is $`(2, 3) = (3, 2)`$? Is $`\{2, 3\} = \{3, 2\}`$?
2. $`(x + 1, 6) = (4, 2y)`$. What are $`x`$ and $`y`$?
3. Write down $`\{0, 1\} \times \{5, 6\}`$.
4. $`|A| = 7`$ and $`|B| = 6`$. What's $`|A \times B|`$?
5. $`|A \times B| = 24`$ and $`|A| = 3`$. What's $`|B|`$?
6. How many squares does a chessboard have, if a square is a pair of a letter from a to h and a number from 1 to 8?
7. A code has two letters out of 26, followed by three digits. How many codes are there?
8. $`A \times B = \varnothing`$. What do you know about $`A`$ and $`B`$?
9. How many pairs $`(a, b)`$ in $`\{1, 2, 3, 4\} \times \{1, 2, 3, 4\}`$ have $`a < b`$?

:::solution Answers
1. No for the pairs, and yes for the sets.
2. $`x = 3`$ and $`y = 3`$. Both parts have to fit.
3. $`\{(0, 5), (0, 6), (1, 5), (1, 6)\}`$
4. $`42`$
5. $`8`$
6. $`64`$, because $`8 \cdot 8 = 64`$.
7. $`676000`$, because $`26^2 \cdot 10^3 = 676 \cdot 1000`$.
8. At least one of them is empty.
9. $`6`$. Of the 16 pairs, 4 have equal parts, and the other 12 are split in half.
:::

## Self-check

> [!CHECK]
> - How does a pair differ from a set with two members?
> - Why do the sizes multiply?
> - Why is $`A \times \varnothing`$ empty?

## Checkpoint

Some sets of pairs are special: each first part comes up exactly once. You've known them for years. [DM22](/tracks/discrete-math/dm22-from-here-to-there) looks at them with new eyes.
