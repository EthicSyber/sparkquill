---
title: "DM24: There and back"
group: "Unit 2: Sets, functions and relations"
summary: Functions can run one after the other, and a bijective one can run backward.
---
## What you'll learn

- how to do two functions one after the other
- when a function has an inverse
- why you take off your shoes before your socks

## One after the other

If $`f`$ goes from $`A`$ to $`B`$ and $`g`$ goes on from $`B`$ to $`C`$, you can do both in a row. That's the **composition** $`g \circ f`$, read "$`g`$ after $`f`$":

```math
(g \circ f)(x) = g(f(x))
```

The one that's done **first** stands on the right, next to the $`x`$. You know this from [AT9](/tracks/algebra-2/at09-one-after-another).

With arrows, you just walk on. Let $`f = \{(1, a), (2, c), (3, b)\}`$ and $`g = \{(a, x), (b, x), (c, y)\}`$:

| Start | $`f`$ | $`g`$ | Pair of $`g \circ f`$ |
|---|---|---|---|
| 1 | a | x | (1, x) |
| 2 | c | y | (2, y) |
| 3 | b | x | (3, x) |

The order matters. Take $`f(x) = x + 1`$ and $`g(x) = 2x`$. Then $`(g \circ f)(x) = 2(x + 1) = 2x + 2`$, but $`(f \circ g)(x) = 2x + 1`$.

## Backward

The **inverse** $`f^{-1}`$ turns all the arrows around. For pairs, that's easy: $`(1, a)`$ becomes $`(a, 1)`$.

But is the result a function again? Each member of $`B`$ needs exactly one arrow, now going back.

- If $`f`$ hits a goal twice, there would be two arrows back. So $`f`$ has to be injective.
- If $`f`$ misses a goal, there would be no arrow back. So $`f`$ has to be surjective.

> [!NOTE]
> A function has an inverse exactly when it's **bijective**.

If you go there and back, you're where you started:

- $`f^{-1}(f(a)) = a`$ for each $`a`$ in $`A`$
- $`f(f^{-1}(b)) = b`$ for each $`b`$ in $`B`$

## Make it bijective

$`f(x) = x^2`$ from $`\mathbb{R}`$ to $`\mathbb{R}`$ has no inverse. It's neither injective nor surjective. But you may choose smaller sets. From $`[0, \infty)`$ to $`[0, \infty)`$, the same rule is bijective, and its inverse is $`\sqrt{x}`$.

That's why $`\sqrt{9}`$ is 3 and never $`-3`$. The negative numbers were cut off to make the way back clear.

## Secret writing

Number the letters from 0 for A to 25 for Z. A very old code moves each letter 3 places on, and starts again after Z:

```math
f(x) = (x + 3) \bmod 26
```

"mod 26" is the rest after dividing by 26. So A becomes D, and Y (24) becomes $`27 \bmod 26 = 1`$, which is B. The function goes from $`\{0, 1, \dots, 25\}`$ to itself, and it's bijective. It has to be. If two letters became the same one, nobody could read the message.

The way back is $`f^{-1}(x) = (x - 3) \bmod 26`$. A code is a bijective function, and whoever knows the key knows the inverse. In Unit 6, you'll meet functions whose inverse is **really** hard to find.

## Shoes and socks

You put on your socks, then your shoes. To undo it, you take off the shoes **first**. The order turns around:

```math
(g \circ f)^{-1} = f^{-1} \circ g^{-1}
```

> Start at $`x`$, do $`f`$, then $`g`$. Now $`g^{-1}`$ takes back the last step, and $`f^{-1}`$ takes back the first one. You're at $`x`$ again. ∎

Matrices got dressed in the same way in [LA20](/tracks/linear-algebra/la20-one-after-the-other). A matrix is a function, so the rule is the same: $`(AB)^{-1} = B^{-1}A^{-1}`$.

> [!PITFALL]
> $`f^{-1}(x)`$ isn't $`\frac{1}{f(x)}`$. The small −1 means "backward" here, not "one over".

> [!TIP]
> The tools take sets of pairs: `compose({(a, x), (b, x), (c, y)}, {(1, a), (2, c), (3, b)})` ([try it](/math#compose%28%7B%28a%2C%20x%29%2C%20%28b%2C%20x%29%2C%20%28c%2C%20y%29%7D%2C%20%7B%281%2C%20a%29%2C%20%282%2C%20c%29%2C%20%283%2C%20b%29%7D%29)) does the second one first. `inverse({(1, a), (2, c), (3, b)})` ([try it](/math#inverse%28%7B%281%2C%20a%29%2C%20%282%2C%20c%29%2C%20%283%2C%20b%29%7D%29)) turns the arrows around.

## Practice

Let $`f(x) = 3x`$ and $`g(x) = x - 4`$.

1. $`(g \circ f)(5)`$
2. $`(f \circ g)(5)`$
3. A formula for $`(f \circ g)(x)`$

Find the inverse:

4. $`f(x) = 5x - 2`$ on $`\mathbb{R}`$
5. $`\{(1, b), (2, c), (3, a)\}`$

Think:

6. $`h`$ goes from $`\{1, 2, 3\}`$ to $`\{a, b\}`$. Can it have an inverse?
7. The code moves each letter 3 places on. What does DOG become?
8. What does $`(x + 13) \bmod 26`$ do if you use it twice?
9. $`g \circ f`$ is injective. Does $`f`$ have to be injective?

:::solution Answers
1. $`11`$, because $`15 - 4 = 11`$.
2. $`3`$, because $`3 \cdot 1 = 3`$.
3. $`3x - 12`$
4. $`\frac{x + 2}{5}`$
5. $`\{(a, 3), (b, 1), (c, 2)\}`$
6. No. Two of the three members have to end at the same place.
7. GRJ.
8. Nothing. $`13 + 13 = 26`$, so each letter comes back. The function is its own inverse.
9. Yes. If $`f`$ sent two members to the same place, $`g`$ couldn't tell them apart any more.
:::

## Self-check

> [!CHECK]
> - Which function is done first in $`g \circ f`$?
> - Why does an inverse need both properties?
> - Why does the order turn around in $`(g \circ f)^{-1}`$?

## Checkpoint

A function allows one arrow from each member. If you drop this rule, any arrows will do. That's a relation, and [DM25](/tracks/discrete-math/dm25-whos-linked-to-whom) is about those.
