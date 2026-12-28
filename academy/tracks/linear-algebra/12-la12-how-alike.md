---
title: "LA12: How alike?"
group: "Unit 1: Vectors and their combinations"
summary: The angle between two lists tells you if they're about the same thing.
---
## What you'll learn

- what the dot product says in many dimensions
- how to measure if two vectors point the same way
- how a search engine compares texts

## The dot product, longer

Multiply what belongs together, and add everything. That's the dot product from [TR61](/tracks/trigonometry/tr61-the-dot-product), and it works for lists of any length:

```math
(1, 2, 0, 3) \cdot (4, 1, 5, 2) = 4 + 2 + 0 + 6 = 12
```

It's a bill, too: numbers of things times their prices, added up.

And the rule with the angle still holds, because two arrows always lie in one plane:

```math
\cos\theta = \frac{\vec{u} \cdot \vec{v}}{|\vec{u}| \cdot |\vec{v}|}
```

> **This number is the cosine similarity. 1 means the same direction, 0 means perpendicular, and -1 means the opposite direction.**

## Search a text

Somebody searches for "cat milk". Count how often each of the words *cat*, *milk*, *engine* and *wheel* comes in three texts:

| | cat | milk | engine | wheel |
|---|---|---|---|---|
| Search | 1 | 1 | 0 | 0 |
| Text A | 3 | 2 | 0 | 0 |
| Text B | 1 | 0 | 4 | 5 |
| Text C | 30 | 20 | 0 | 0 |

For text A, the dot product with the search is $`3 + 2 = 5`$. The lengths are $`\sqrt{2}`$ and $`\sqrt{13}`$:

```math
\frac{5}{\sqrt{2} \cdot \sqrt{13}} \approx 0.98
```

For text B, it's

```math
\frac{1}{\sqrt{2} \cdot \sqrt{42}} \approx 0.11
```

Text A is about cats and milk, and text B is about cars, although a cat is sitting on one of them.

And text C? It's ten times as long as text A, so its arrow is ten times as long. But it has the **same direction**, so its cosine is the same, 0.98. If you took the distance, text C would be far away from the search, even further than text B. That's why the angle is better here: it asks what a text is about, not how long it is.

Modern search engines and chatbots do the same. Only their vectors aren't word counts any more. A program has learned them, so that "kitten" and "cat" point in nearly the same direction.

## You know this number

Take two lists, and subtract from each one its mean. The cosine similarity of the results is exactly the **correlation** from [ST83](/tracks/statistics/st83-a-number-from-minus-one-to-one). So a correlation of 0 means that the two lists are perpendicular, in a room with as many dimensions as there are pairs.

> [!PITFALL]
> The cosine doesn't exist for $`\vec{0}`$. You'd divide by 0, and a list full of zeros has no direction.

> [!TIP]
> `cosine([1, 1, 0, 0], [3, 2, 0, 0])` ([try it](/math#cosine%28%5B1%2C%201%2C%200%2C%200%5D%2C%20%5B3%2C%202%2C%200%2C%200%5D%29)) works it out, and `angle(...)` gives you the angle itself.

## Practice

Work out the dot product.

1. $`(2, 0, 1, 5) \cdot (3, 7, -4, 1)`$
2. $`(1, 1, 1, 1, 1) \cdot (4, 8, 2, 0, 6)`$

Find the cosine similarity.

3. $`(1, 2, 2)`$ and $`(2, 1, 2)`$
4. $`(3, 4)`$ and $`(-6, -8)`$
5. $`(1, 0, 1, 0)`$ and $`(0, 5, 0, 2)`$
6. $`(1, 1, 1, 1)`$ and $`(1, 0, 0, 0)`$

Think it through.

7. You multiply one of the two vectors by 100. By which factor does the cosine change?
8. For which $`k`$ are $`(1, 2, 3, k)`$ and $`(4, 1, -4, 2)`$ perpendicular?
9. You buy (3, 2, 5) of three things that cost (4, 10, 1) dollars each. What do you pay?

:::solution Answers
1. $`7`$, because $`6 + 0 - 4 + 5 = 7`$.
2. $`20`$, simply the sum of the second list.
3. $`\frac{8}{9}`$
4. $`-1`$. They point in opposite directions.
5. $`0`$. Where one has something, the other one has nothing.
6. $`\frac{1}{2}`$, so the angle is 60°.
7. $`1`$. It stays the same.
8. $`3`$, because $`4 + 2 - 12 + 2k`$ has to be 0.
9. $`37`$ dollars
:::

## Self-check

> [!CHECK]
> - What do the values 1, 0 and -1 of the cosine similarity mean?
> - Why is the angle better than the distance for comparing texts?
> - What does the correlation have to do with an angle?

## Checkpoint

A cosine is never larger than 1. In the plane, you can see that. But why is it true for lists with a million numbers? [LA13](/tracks/linear-algebra/la13-never-more-than).
