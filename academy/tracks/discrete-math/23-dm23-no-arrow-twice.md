---
title: "DM23: No arrow twice"
group: "Unit 2: Sets, functions and relations"
summary: Some functions never hit the same goal twice, some never miss one, and the best do both.
---
## What you'll learn

- the words injective, surjective and bijective
- how to prove or break them
- how to compare two sets without counting

## Two questions about the right side

The rule for a function is about where the arrows start. Now look at where they end. Ask two questions:

1. Do two arrows ever end at the same place? If **never**, the function is **injective**.
2. Is every place on the right reached? If **yes**, the function is **surjective**.

```graph
alt: Two dots 1, 2 on the left and three dots a, b, c on the right. Arrows go from 1 to b and from 2 to a. Nothing goes to c.
title: Injective
grid: none
x: -1.2..5.2
y: -1.7..1.7
vector (0.18, 0.48) (3.82, 0.02)
vector (0.17, -0.44) (3.83, 0.94)
point (0, 0.5) "1"
point (0, -0.5) "2"
point (4, 1.0) "a"
point (4, 0.0) "b"
point (4, -1.0) "c"
```

This one is injective: no goal is hit twice. It isn't surjective, because $`c`$ is missed.

```graph
alt: Three dots 1, 2, 3 on the left and two dots a, b on the right. Arrows go from 1 to a, from 2 to b and from 3 to a.
title: Surjective
grid: none
x: -1.2..5.2
y: -1.7..1.7
vector (0.18, 0.98) (3.82, 0.52)
vector (0.18, -0.02) (3.82, -0.48)
vector (0.17, -0.94) (3.83, 0.44)
point (0, 1.0) "1"
point (0, 0.0) "2"
point (0, -1.0) "3"
point (4, 0.5) "a"
point (4, -0.5) "b"
```

This one is surjective: each goal is hit. It isn't injective, because $`a`$ is hit twice.

A function that's both is called **bijective**. Then each goal is hit exactly once, and the arrows pair up the two sets perfectly:

```graph
alt: Three dots 1, 2, 3 on the left and three dots a, b, c on the right. Arrows go from 1 to b, from 2 to c and from 3 to a.
title: Bijective
grid: none
x: -1.2..5.2
y: -1.7..1.7
vector (0.17, 0.96) (3.83, 0.04)
vector (0.17, -0.04) (3.83, -0.96)
vector (0.16, -0.92) (3.84, 0.92)
point (0, 1.0) "1"
point (0, 0.0) "2"
point (0, -1.0) "3"
point (4, 1.0) "a"
point (4, 0.0) "b"
point (4, -1.0) "c"
```

| | Each goal is hit |
|---|---|
| injective | at most once |
| surjective | at least once |
| bijective | exactly once |

Coats and hooks are a good picture. Injective: no hook has two coats. Surjective: no hook is empty.

## Prove it

**Injective** means: if $`f(a) = f(b)`$, then $`a = b`$. So start with two equal results. Take $`f: \mathbb{R} \to \mathbb{R}`$ with $`f(x) = 3x + 2`$:

> Let $`f(a) = f(b)`$. Then $`3a + 2 = 3b + 2`$, so $`3a = 3b`$, and $`a = b`$. ∎

**Surjective** means: for each $`y`$ in the codomain, there's an $`x`$ with $`f(x) = y`$. So take any $`y`$ and solve:

> Let $`y`$ be any real number. Take $`x = \frac{y - 2}{3}`$. Then $`3x + 2 = y - 2 + 2 = y`$. ∎

So $`f`$ is bijective.

To **break** one of them, a single example is enough. $`g(x) = x^2`$ from $`\mathbb{R}`$ to $`\mathbb{R}`$ isn't injective, because $`g(2) = g(-2)`$. It isn't surjective, because nothing gives $`-1`$.

> [!PITFALL]
> The sets belong to the function. The same rule $`f(x) = 3x + 2`$ from $`\mathbb{Z}`$ to $`\mathbb{Z}`$ is **not** surjective: for $`y = 3`$, you'd need $`x = \frac{1}{3}`$, and that isn't a whole number.

## Counting without numbers

Imagine a dance hall. If everybody has exactly one partner and nobody is left over, there are as many leaders as followers. You know that without counting anyone.

> [!NOTE]
> For two finite sets:
>
> - $`A \to B`$ injective is only possible if $`|A| \le |B|`$.
> - $`A \to B`$ surjective is only possible if $`|A| \ge |B|`$.
> - $`A \to B`$ bijective is only possible if $`|A| = |B|`$.

The first line, read backward, says something useful. If you've got more coats than hooks, then some hook gets two coats. This is the **pigeonhole principle**, and it has a lesson of its own in the next unit.

There's a small gift in it: between two finite sets of the **same** size, injective and surjective come together. If no hook has two coats, and there are as many coats as hooks, then no hook can be empty.

> [!TIP]
> `mapping({(1, a), (2, b), (3, a)}, {1, 2, 3}, {a, b})` ([try it](/math#mapping%28%7B%281%2C%20a%29%2C%20%282%2C%20b%29%2C%20%283%2C%20a%29%7D%2C%20%7B1%2C%202%2C%203%7D%2C%20%7Ba%2C%20b%7D%29)) finds out which kind it is, and tells you why.

## Practice

Which words fit: injective, surjective, both or neither?

1. $`\{(1, a), (2, c), (3, b)\}`$ from $`\{1, 2, 3\}`$ to $`\{a, b, c\}`$
2. $`\{(1, a), (2, a), (3, b)\}`$ from $`\{1, 2, 3\}`$ to $`\{a, b, c\}`$
3. $`f: \mathbb{Z} \to \mathbb{Z}`$ with $`f(x) = x + 5`$
4. $`f: \mathbb{N} \to \mathbb{N}`$ with $`f(x) = x + 5`$
5. $`f: \mathbb{Z} \to \mathbb{N}`$ with $`f(x) = |x|`$
6. $`f: \mathbb{R} \to \mathbb{R}`$ with $`f(x) = x^3`$

Is it possible?

7. An injective function from a set with 6 members to one with 4.
8. A surjective function from a set with 6 members to one with 4.

And one more:

9. Each citizen gets an ID number. Which of the two properties does this function need?

:::solution Answers
1. Both. Each goal is hit exactly once, so it's bijective.
2. Neither. $`a`$ is hit twice, and $`c`$ is missed.
3. Both. $`y`$ comes from $`y - 5`$ and from nothing else.
4. Injective, but not surjective. 0 to 4 are missed.
5. Surjective, but not injective, because $`|2| = |-2|`$.
6. Both. Every real number has exactly one cube root.
7. No. Two arrows have to end at the same place.
8. Yes. For example, give the first four members different goals, and send the other two anywhere.
9. Injective. Two people must never share a number, but not every number has to be used.
:::

## Self-check

> [!CHECK]
> - What do you assume at the start of a proof for "injective"?
> - How do you show that a function isn't surjective?
> - Why can the same formula be surjective in one place and not in another?

## Checkpoint

If each goal is hit exactly once, you can turn all the arrows around. [DM24](/tracks/discrete-math/dm24-there-and-back) does that, and puts functions in a row.
